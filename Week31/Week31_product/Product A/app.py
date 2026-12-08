"""A local study-note service with simple, repeatable keyword hints."""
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

app = FastAPI(title="AI Backend Server V1 — Study Insights", version="1.0.0")
logger = logging.getLogger("week31.product_a")

MAX_JSON_BYTES = 24 * 1024
MAX_UPLOAD_BYTES = 16 * 1024
MAX_NOTES_CHARS = 4_000
MAX_JOBS = 100
MAX_PENDING_JOBS = 20
CONTROLLED_FAILURE_MARKER = "[[WEEK31_CONTROLLED_FAILURE]]"
COMMON_WORDS_TO_SKIP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to",
    "was", "were", "with",
}


class InsightRequest(BaseModel):
    """The subject and notes a student wants to analyze."""

    model_config = ConfigDict(strict=True, extra="forbid")
    subject: str = Field(min_length=1, max_length=60)
    notes: str = Field(min_length=1, max_length=MAX_NOTES_CHARS)


# The demo keeps job state in this process; a restart clears these records.
insight_records: dict[str, dict] = {}
insight_records_lock = threading.RLock()
pending_insight_count = 0


def log_event(event: str, request_id: str, **fields: object) -> None:
    """Emit structured operational events without note or credential contents."""
    record = {"event": event, "request_id": request_id}
    record.update(fields)
    logger.info(json.dumps(record, separators=(",", ":")))


def error_response(
    status: int,
    code: str, 
    message: str,
    request_id: str | None = None,
) -> JSONResponse:
    """Use one predictable response shape for expected errors."""
    body: dict[str, object] = {"error": {"code": code, "message": message}}
    #body = {"error": {"code": code, "message": message}} I wrote this but vs code said it was wrong so I changed to the line above with the fix function. I don't know why it was wrong but it was:(
    if request_id:
        body["request_id"] = request_id
    if request_id:
        log_event("request_error", request_id, error_code=code)
    return JSONResponse(body, status_code=status)


async def read_body_up_to(request: Request, max_bytes: int) -> bytes:
    """Read in chunks so this route never buffers an unbounded request."""
    total_bytes = 0
    chunks = []

    async for chunk in request.stream():
        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            raise ValueError("body_too_large")
        chunks.append(chunk)

    return b"".join(chunks)


async def parse_insight_request(
    request: Request,
    request_id: str,
) -> InsightRequest | JSONResponse:
    """Check the JSON format first, then types, then study-note rules."""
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
        insight_request = InsightRequest.model_validate(payload)
    except ValidationError as exc:
        has_wrong_type = any(error["type"].endswith("_type") for error in exc.errors())
        code = "invalid_type" if has_wrong_type else "invalid_fields"
        return error_response(
            422, code, "Check the required fields and their types or lengths.", request_id
        )

    if (
        not insight_request.subject.strip()
        or not insight_request.notes.strip()
        or "\x00" in insight_request.notes
    ):
        return error_response(
            422,
            "domain_invalid",
            "Subject and notes must contain usable plain text.",
            request_id,
        )

    return insight_request


def make_study_insight(notes: str) -> dict:
    """Count common terms locally; this is not a generative AI result."""
    words = re.findall(r"[A-Za-z0-9']+", notes.lower())
    useful_words = [
        word for word in words
        if word not in COMMON_WORDS_TO_SKIP and len(word) > 1
    ]
    keyword_counts = Counter(useful_words)

    return {
        "character_count": len(notes),
        "word_count": len(words),
        "suggested_keywords": [word for word, _ in keyword_counts.most_common(5)],
        "summary": "Local keyword hints only; no generative model was called.",
    }


def analyze_study_notes(insight_id: str, notes: str) -> None:
    """Finish one in-memory job and keep error details out of its public state."""
    global pending_insight_count

    try:
        # A short delay makes the accepted-to-completed transition observable.
        time.sleep(0.04)
        if CONTROLLED_FAILURE_MARKER in notes:
            raise RuntimeError("controlled synthetic analysis failure")

        result = make_study_insight(notes)
        with insight_records_lock:
            insight_records[insight_id].update(state="completed", result=result)
        logger.info(json.dumps({"event": "job_completed", "request_id": insight_records[insight_id].get("request_id", "unknown"), "job_id": insight_id}, separators=(",", ":")))
    except Exception:
        with insight_records_lock:
            if insight_id in insight_records:
                insight_records[insight_id].update(
                    state="failed",
                    error_code="analysis_failed",
                )
                log_event(
                    "job_failed",
                    insight_records[insight_id].get("request_id", "unknown"),
                    job_id=insight_id,
                    error_code="analysis_failed",
                )
    finally:
        with insight_records_lock:
            pending_insight_count = max(0, pending_insight_count - 1)


def start_insight_job(
    subject: str,
    notes: str,
    request_id: str,
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    """Save the job state before asking FastAPI to run the analysis."""
    global pending_insight_count

    with insight_records_lock:
        if pending_insight_count >= MAX_PENDING_JOBS:
            return error_response(
                429, "worker_busy", "The local worker is at its 20-job limit.", request_id
            )

        if len(insight_records) >= MAX_JOBS:
            finished_job = next(
                (
                    insight_id
                    for insight_id, record in insight_records.items()
                    if record["state"] != "accepted"
                ),
                None,
            )
            if finished_job:
                insight_records.pop(finished_job)
            else:
                return error_response(
                    429,
                    "job_store_full",
                    "The in-memory insight list is full.",
                    request_id,
                )

        insight_id = uuid4().hex
        insight_records[insight_id] = {
            "insight_id": insight_id,
            "subject": subject,
            "state": "accepted",
            "request_id": request_id,
            "result": None,
        }
        pending_insight_count += 1
        log_event("job_accepted", request_id, job_id=insight_id)

    background_tasks.add_task(analyze_study_notes, insight_id, notes)
    return JSONResponse(
        {
            "insight_id": insight_id,
            "state": "accepted",
            "request_id": request_id,
            "status_url": f"/api/v1/insights/{insight_id}",
        },
        status_code=202,
    )


@app.get("/health")
def health():
    """Let a local user check that the service is responding."""
    return {"state": "ok", "service": "study-insights"}


@app.post(
    "/api/v1/insights",
    status_code=202,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": InsightRequest.model_json_schema(),
                    "example": {
                        "subject": "biology",
                        "notes": "Cells store energy.",
                    },
                }
            },
        }
    },
)
async def create_insight(request: Request, background_tasks: BackgroundTasks):
    request_id = uuid4().hex
    log_event("request_received", request_id, method="POST", path="/api/v1/insights")
    insight_request = await parse_insight_request(request, request_id)
    if isinstance(insight_request, JSONResponse):
        return insight_request

    return start_insight_job(
        insight_request.subject,
        insight_request.notes,
        request_id,
        background_tasks,
    )


@app.get("/api/v1/insights/{insight_id}")
def get_insight(insight_id: str):
    request_id = uuid4().hex
    with insight_records_lock:
        record = insight_records.get(insight_id)
        if record is None:
            return error_response(
                404,
                "insight_not_found",
                "No local insight has that ID.",
                request_id,
            )
        return dict(record)


@app.post("/api/v1/insights/upload", status_code=202)
async def upload_notes(request: Request, background_tasks: BackgroundTasks):
    request_id = uuid4().hex
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "text/plain":
        return error_response(
            415,
            "unsupported_media_type",
            "Upload UTF-8 plain text as text/plain.",
            request_id,
        )

    filename = request.headers.get("x-filename", "study-notes.txt")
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
        notes = raw_body.decode("utf-8")
    except UnicodeDecodeError:
        return error_response(
            422,
            "invalid_encoding",
            "The upload must be UTF-8 text.",
            request_id,
        )

    if len(notes) > MAX_NOTES_CHARS or not notes.strip() or "\x00" in notes:
        return error_response(
            422,
            "domain_invalid",
            "Upload readable notes under 4,000 characters.",
            request_id,
        )

    return start_insight_job(
        filename[:-4],
        notes,
        request_id,
        background_tasks,
    )





