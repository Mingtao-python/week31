"""A small FastAPI service for checking short, synthetic text snippets."""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from collections import Counter
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

app = FastAPI(title="Week 31 Snippet Lab", version="1.0.0")
logger = logging.getLogger("week31.engineering")

MAX_JSON_BYTES = 24 * 1024
MAX_UPLOAD_BYTES = 16 * 1024
MAX_TEXT_CHARS = 4_000
MAX_JOBS = 100
MAX_PENDING_JOBS = 20
CONTROLLED_FAILURE_MARKER = "[[WEEK31_CONTROLLED_FAILURE]]"
COMMON_WORDS_TO_SKIP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to",
    "was", "were", "with",
}


class SnippetRequest(BaseModel):
    """The small JSON payload accepted by the snippet endpoint."""

    model_config = ConfigDict(strict=True, extra="forbid")
    label: str = Field(min_length=1, max_length=60)
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)


# This registry is intentionally small and process-local for the Week31 demo.
job_records: dict[str, dict] = {}
job_records_lock = threading.RLock()
pending_job_count = 0


def log_event(event: str, request_id: str, **fields: object) -> None:
    """Emit structured operational events without request or file contents."""
    record = {"event": event, "request_id": request_id}
    record.update(fields)
    logger.info(json.dumps(record, separators=(",", ":")))


def error_response(
    status: int,
    code: str,
    message: str,
    request_id: str | None = None,
) -> JSONResponse:
    """Return the same simple error shape from each route."""
    body = {"error": {"code": code, "message": message}}
    if request_id:
        body["request_id"] = request_id
    if request_id:
        log_event("request_error", request_id, error_code=code)
    return JSONResponse(body, status_code=status)


async def read_body_up_to(request: Request, max_bytes: int) -> bytes:
    """Read a request a chunk at a time and stop once it crosses its limit."""
    total_bytes = 0
    chunks = []

    async for chunk in request.stream():
        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            raise ValueError("body_too_large")
        chunks.append(chunk)

    return b"".join(chunks)


async def parse_snippet_request(
    request: Request,
    request_id: str,
) -> SnippetRequest | JSONResponse:
    """Check media type, JSON syntax, field types, then snippet rules."""
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        return error_response(
            415, "unsupported_media_type", "Send a JSON request body.", request_id
        )

    try:
        raw_body = await read_body_up_to(request, MAX_JSON_BYTES)
    except ValueError:
        return error_response(
            413, "request_too_large", "The JSON body is over the 24 KiB limit.", request_id
        )

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return error_response(
            400, "malformed_json", "The request body is not valid JSON.", request_id
        )

    if not isinstance(payload, dict):
        return error_response(
            422, "invalid_type", "The JSON body must be an object.", request_id
        )

    try:
        snippet = SnippetRequest.model_validate(payload)
    except ValidationError as exc:
        has_wrong_type = any(error["type"].endswith("_type") for error in exc.errors())
        code = "invalid_type" if has_wrong_type else "invalid_fields"
        return error_response(
            422, code, "Check the required fields and their types or lengths.", request_id
        )

    if not snippet.label.strip() or not snippet.text.strip() or "\x00" in snippet.text:
        return error_response(
            422,
            "domain_invalid",
            "Label and text must contain usable plain text.",
            request_id,
        )

    return snippet


def summarize_snippet(text: str) -> dict:
    """Return simple counts and common terms; no external model is used."""
    words = re.findall(r"[A-Za-z0-9']+", text.lower())
    useful_words = [
        word for word in words
        if word not in COMMON_WORDS_TO_SKIP and len(word) > 1
    ]
    common_terms = Counter(useful_words)

    return {
        "character_count": len(text),
        "word_count": len(words),
        "top_terms": [word for word, _ in common_terms.most_common(5)],
    }


def process_snippet_job(job_id: str, text: str) -> None:
    """Move one job to completed or failed, without storing its raw text."""
    global pending_job_count

    try:
        # The short pause lets a local client observe the accepted state first.
        time.sleep(0.04)
        if CONTROLLED_FAILURE_MARKER in text:
            raise RuntimeError("controlled synthetic failure")

        summary = summarize_snippet(text)
        with job_records_lock:
            job_records[job_id].update(state="completed", result=summary)
        logger.info(json.dumps({"event": "job_completed", "request_id": job_records[job_id].get("request_id", "unknown"), "job_id": job_id}, separators=(",", ":")))
    except Exception:
        with job_records_lock:
            if job_id in job_records:
                job_records[job_id].update(
                    state="failed",
                    error_code="analysis_failed",
                )
                log_event(
                    "job_failed",
                    job_records[job_id].get("request_id", "unknown"),
                    job_id=job_id,
                    error_code="analysis_failed",
                )
    finally:
        with job_records_lock:
            pending_job_count = max(0, pending_job_count - 1)


def queue_snippet_job(
    label: str,
    text: str,
    request_id: str,
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    """Record a job, then let FastAPI run the small task after the response."""
    global pending_job_count

    with job_records_lock:
        if pending_job_count >= MAX_PENDING_JOBS:
            return error_response(
                429, "worker_busy", "The local worker is at its 20-job limit.", request_id
            )

        if len(job_records) >= MAX_JOBS:
            finished_job = next(
                (
                    job_id
                    for job_id, record in job_records.items()
                    if record["state"] != "accepted"
                ),
                None,
            )
            if finished_job:
                job_records.pop(finished_job)
            else:
                return error_response(
                    429,
                    "job_store_full",
                    "The in-memory job list is full.",
                    request_id,
                )

        job_id = uuid4().hex
        job_records[job_id] = {
            "job_id": job_id,
            "label": label,
            "state": "accepted",
            "request_id": request_id,
            "result": None,
        }
        pending_job_count += 1
        log_event("job_accepted", request_id, job_id=job_id)

    background_tasks.add_task(process_snippet_job, job_id, text)
    return JSONResponse(
        {
            "job_id": job_id,
            "state": "accepted",
            "request_id": request_id,
            "status_url": f"/api/v1/requests/{job_id}",
        },
        status_code=202,
    )


@app.get("/health")
def health():
    """Give a local client a quick way to check that the app is running."""
    return {"state": "ok", "service": "snippet-lab"}


@app.post(
    "/api/v1/requests",
    status_code=202,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": SnippetRequest.model_json_schema(),
                    "example": {
                        "label": "biology",
                        "text": "Cells store energy.",
                    },
                }
            },
        }
    },
)
async def create_request(request: Request, background_tasks: BackgroundTasks):
    request_id = uuid4().hex
    log_event("request_received", request_id, method="POST", path="/api/v1/requests")
    snippet = await parse_snippet_request(request, request_id)
    if isinstance(snippet, JSONResponse):
        return snippet

    return queue_snippet_job(
        snippet.label,
        snippet.text,
        request_id,
        background_tasks,
    )


@app.get("/api/v1/requests/{job_id}")
def get_request(job_id: str):
    request_id = uuid4().hex
    with job_records_lock:
        record = job_records.get(job_id)
        if record is None:
            return error_response(
                404,
                "job_not_found",
                "No local job has that ID.",
                request_id,
            )
        return dict(record)


@app.post("/api/v1/uploads", status_code=202)
async def upload_request(request: Request, background_tasks: BackgroundTasks):
    request_id = uuid4().hex
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "text/plain":
        return error_response(
            415,
            "unsupported_media_type",
            "Upload UTF-8 plain text as text/plain.",
            request_id,
        )

    filename = request.headers.get("x-filename", "notes.txt")
    has_path_separator = any(char in filename for char in ("/", "\\", "\x00", "\r", "\n"))
    if len(filename) > 100 or not filename.lower().endswith(".txt") or has_path_separator:
        return error_response(
            400,
            "invalid_filename",
            "Use a simple .txt name without path separators.",
            request_id,
        )

    try:
        raw_body = await read_body_up_to(request, MAX_UPLOAD_BYTES)
    except ValueError:
        return error_response(
            413,
            "upload_too_large",
            "The text upload is over the 16 KiB limit.",
            request_id,
        )

    if not raw_body:
        return error_response(422, "empty_upload", "The text upload cannot be empty.", request_id)

    try:
        text = raw_body.decode("utf-8")
    except UnicodeDecodeError:
        return error_response(
            422,
            "invalid_encoding",
            "The upload must be UTF-8 text.",
            request_id,
        )

    if len(text) > MAX_TEXT_CHARS or not text.strip() or "\x00" in text:
        return error_response(
            422,
            "domain_invalid",
            "Upload readable text under 4,000 characters.",
            request_id,
        )

    return queue_snippet_job(
        filename[:-4],
        text,
        request_id,
        background_tasks,
    )





