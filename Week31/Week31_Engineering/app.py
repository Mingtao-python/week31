"""A small, local text-analysis API built for the Week 31 engineering lab."""
from __future__ import annotations

import json
import re
import threading
import time
from collections import Counter
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

app = FastAPI(title="Week 31 Snippet Lab", version="1.0.0")
MAX_JSON_BYTES = 24 * 1024
MAX_UPLOAD_BYTES = 16 * 1024
MAX_TEXT_CHARS = 4_000
MAX_JOBS = 100
MAX_PENDING = 20
FAILURE_MARKER = "[[WEEK31_CONTROLLED_FAILURE]]"
STOP_WORDS = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of", "on", "or", "that", "the", "this", "to", "was", "were", "with"}


class SnippetInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    label: str = Field(min_length=1, max_length=60)
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)


jobs: dict[str, dict] = {}
lock = threading.RLock()
pending = 0


def json_error(status: int, code: str, message: str, request_id: str | None = None):
    body = {"error": {"code": code, "message": message}}
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(body, status_code=status)


async def read_limited(request: Request, limit: int) -> bytes:
    size = 0
    parts = []
    async for part in request.stream():
        size += len(part)
        if size > limit:
            raise ValueError("body_too_large")
        parts.append(part)
    return b"".join(parts)


async def parse_snippet(request: Request, request_id: str) -> SnippetInput | JSONResponse:
    if "application/json" not in request.headers.get("content-type", "").lower():
        return json_error(415, "unsupported_media_type", "Send a JSON request body.", request_id)
    try:
        raw = await read_limited(request, MAX_JSON_BYTES)
    except ValueError:
        return json_error(413, "request_too_large", "The JSON body is over the 24 KiB limit.", request_id)
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return json_error(400, "malformed_json", "The request body is not valid JSON.", request_id)
    if not isinstance(data, dict):
        return json_error(422, "invalid_type", "The JSON body must be an object.", request_id)
    try:
        item = SnippetInput.model_validate(data)
    except ValidationError as exc:
        errors = exc.errors()
        code = "invalid_type" if any(e["type"].endswith("_type") for e in errors) else "invalid_fields"
        return json_error(422, code, "Check the required fields and their types or lengths.", request_id)
    if not item.label.strip() or not item.text.strip() or "\x00" in item.text:
        return json_error(422, "domain_invalid", "Label and text must contain usable plain text.", request_id)
    return item


def summarize(text: str) -> dict:
    words = re.findall(r"[A-Za-z0-9']+", text.lower())
    common = Counter(word for word in words if word not in STOP_WORDS and len(word) > 1)
    return {
        "character_count": len(text),
        "word_count": len(words),
        "top_terms": [word for word, _ in common.most_common(5)],
    }


def run_job(job_id: str, text: str):
    global pending
    try:
        time.sleep(0.04)  # A short, bounded local task makes the state change observable.
        if FAILURE_MARKER in text:
            raise RuntimeError("controlled synthetic failure")
        result = summarize(text)
        with lock:
            jobs[job_id].update(state="completed", result=result)
    except Exception:
        with lock:
            if job_id in jobs:
                jobs[job_id].update(state="failed", error_code="analysis_failed")
    finally:
        with lock:
            pending = max(0, pending - 1)


def accept_job(label: str, text: str, request_id: str, tasks: BackgroundTasks):
    global pending
    with lock:
        if pending >= MAX_PENDING:
            return json_error(429, "worker_busy", "The local worker is at its 20-job limit.", request_id)
        if len(jobs) >= MAX_JOBS:
            finished = next((key for key, value in jobs.items() if value["state"] != "accepted"), None)
            if finished:
                jobs.pop(finished)
            else:
                return json_error(429, "job_store_full", "The in-memory job list is full.", request_id)
        job_id = uuid4().hex
        jobs[job_id] = {"job_id": job_id, "label": label, "state": "accepted", "request_id": request_id, "result": None}
        pending += 1
    tasks.add_task(run_job, job_id, text)
    return JSONResponse({"job_id": job_id, "state": "accepted", "request_id": request_id, "status_url": f"/api/v1/requests/{job_id}"}, status_code=202)


@app.get("/health")
def health():
    return {"state": "ok", "service": "snippet-lab"}


@app.post("/api/v1/requests", status_code=202)
async def create_request(request: Request, tasks: BackgroundTasks):
    request_id = uuid4().hex
    item = await parse_snippet(request, request_id)
    if isinstance(item, JSONResponse):
        return item
    return accept_job(item.label, item.text, request_id, tasks)


@app.get("/api/v1/requests/{job_id}")
def get_request(job_id: str):
    with lock:
        record = jobs.get(job_id)
        if record is None:
            return json_error(404, "job_not_found", "No local job has that ID.")
        return dict(record)


@app.post("/api/v1/uploads", status_code=202)
async def upload_request(request: Request, tasks: BackgroundTasks):
    request_id = uuid4().hex
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "text/plain":
        return json_error(415, "unsupported_media_type", "Upload UTF-8 plain text as text/plain.", request_id)
    filename = request.headers.get("x-filename", "notes.txt")
    if (len(filename) > 100 or not filename.lower().endswith(".txt") or
            any(char in filename for char in ("/", "\\", "\x00", "\r", "\n"))):
        return json_error(400, "invalid_filename", "Use a simple .txt name without path separators.", request_id)
    try:
        raw = await read_limited(request, MAX_UPLOAD_BYTES)
    except ValueError:
        return json_error(413, "upload_too_large", "The text upload is over the 16 KiB limit.", request_id)
    if not raw:
        return json_error(422, "empty_upload", "The text upload cannot be empty.", request_id)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return json_error(422, "invalid_encoding", "The upload must be UTF-8 text.", request_id)
    if len(text) > MAX_TEXT_CHARS or not text.strip() or "\x00" in text:
        return json_error(422, "domain_invalid", "Upload readable text under 4,000 characters.", request_id)
    return accept_job(filename[:-4], text, request_id, tasks)
