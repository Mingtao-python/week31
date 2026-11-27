"""AI Backend Server V1: a local, deterministic study-note insight service."""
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

app = FastAPI(title="AI Backend Server V1 — Study Insights", version="1.0.0")
MAX_JSON_BYTES = 24 * 1024
MAX_UPLOAD_BYTES = 16 * 1024
MAX_NOTES_CHARS = 4_000
MAX_JOBS = 100
MAX_PENDING = 20
FAILURE_MARKER = "[[WEEK31_CONTROLLED_FAILURE]]"
STOP_WORDS = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of", "on", "or", "that", "the", "this", "to", "was", "were", "with"}


class InsightRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    subject: str = Field(min_length=1, max_length=60)
    notes: str = Field(min_length=1, max_length=MAX_NOTES_CHARS)


insights: dict[str, dict] = {}
lock = threading.RLock()
pending = 0


def error(status: int, code: str, message: str, request_id: str | None = None):
    body: dict[str, object] = {"error": {"code": code, "message": message}}
    #body = {"error": {"code": code, "message": message}} I wrote this but vs code said it was wrong so I changed to the line above
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(body, status_code=status)


async def read_body(request: Request, limit: int) -> bytes:
    size, parts = 0, []
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise ValueError("body_too_large")
        parts.append(chunk)
    return b"".join(parts)


async def parse_insight(request: Request, request_id: str):
    if "application/json" not in request.headers.get("content-type", "").lower():
        return error(415, "unsupported_media_type", "Send a JSON request body.", request_id)
    try:
        raw = await read_body(request, MAX_JSON_BYTES)
    except ValueError:
        return error(413, "request_too_large", "The JSON body is over the 24 KiB limit.", request_id)
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return error(400, "malformed_json", "The request body is not valid JSON.", request_id)
    if not isinstance(data, dict):
        return error(422, "invalid_type", "The JSON body must be an object.", request_id)
    try:
        item = InsightRequest.model_validate(data)
    except ValidationError as exc:
        code = "invalid_type" if any(e["type"].endswith("_type") for e in exc.errors()) else "invalid_fields"
        return error(422, code, "Check the required fields and their types or lengths.", request_id)
    if not item.subject.strip() or not item.notes.strip() or "\x00" in item.notes:
        return error(422, "domain_invalid", "Subject and notes must contain usable plain text.", request_id)
    return item


def make_insight(notes: str) -> dict:
    words = re.findall(r"[A-Za-z0-9']+", notes.lower())
    counts = Counter(word for word in words if word not in STOP_WORDS and len(word) > 1)
    return {
        "character_count": len(notes),
        "word_count": len(words),
        "suggested_keywords": [word for word, _ in counts.most_common(5)],
        "summary": "Local keyword hints only; no generative model was called.",
    }


def analyze(insight_id: str, notes: str):
    global pending
    try:
        time.sleep(0.04)
        if FAILURE_MARKER in notes:
            raise RuntimeError("controlled synthetic analysis failure")
        result = make_insight(notes)
        with lock:
            insights[insight_id].update(state="completed", result=result)
    except Exception:
        with lock:
            if insight_id in insights:
                insights[insight_id].update(state="failed", error_code="analysis_failed")
    finally:
        with lock:
            pending = max(0, pending - 1)


def start_insight(subject: str, notes: str, request_id: str, tasks: BackgroundTasks):
    global pending
    with lock:
        if pending >= MAX_PENDING:
            return error(429, "worker_busy", "The local worker is at its 20-job limit.", request_id)
        if len(insights) >= MAX_JOBS:
            old = next((key for key, item in insights.items() if item["state"] != "accepted"), None)
            if old:
                insights.pop(old)
            else:
                return error(429, "job_store_full", "The in-memory insight list is full.", request_id)
        insight_id = uuid4().hex
        insights[insight_id] = {"insight_id": insight_id, "subject": subject, "state": "accepted", "request_id": request_id, "result": None}
        pending += 1
    tasks.add_task(analyze, insight_id, notes)
    return JSONResponse({"insight_id": insight_id, "state": "accepted", "request_id": request_id, "status_url": f"/api/v1/insights/{insight_id}"}, status_code=202)


@app.get("/health")
def health():
    return {"state": "ok", "service": "study-insights"}


@app.post("/api/v1/insights", status_code=202)
async def create_insight(request: Request, tasks: BackgroundTasks):
    request_id = uuid4().hex
    item = await parse_insight(request, request_id)
    if isinstance(item, JSONResponse):
        return item
    return start_insight(item.subject, item.notes, request_id, tasks)


@app.get("/api/v1/insights/{insight_id}")
def get_insight(insight_id: str):
    with lock:
        record = insights.get(insight_id)
        if record is None:
            return error(404, "insight_not_found", "No local insight has that ID.")
        return dict(record)


@app.post("/api/v1/insights/upload", status_code=202)
async def upload_notes(request: Request, tasks: BackgroundTasks):
    request_id = uuid4().hex
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "text/plain":
        return error(415, "unsupported_media_type", "Upload UTF-8 plain text as text/plain.", request_id)
    filename = request.headers.get("x-filename", "study-notes.txt")
    if (len(filename) > 100 or not filename.lower().endswith(".txt") or
            any(char in filename for char in ("/", "\\", "\x00", "\r", "\n"))):
        return error(400, "invalid_filename", "Use a simple .txt name without path separators.", request_id)
    try:
        raw = await read_body(request, MAX_UPLOAD_BYTES)
    except ValueError:
        return error(413, "upload_too_large", "The text upload is over the 16 KiB limit.", request_id)
    if not raw:
        return error(422, "empty_upload", "The text upload cannot be empty.", request_id)
    try:
        notes = raw.decode("utf-8")
    except UnicodeDecodeError:
        return error(422, "invalid_encoding", "The upload must be UTF-8 text.", request_id)
    if len(notes) > MAX_NOTES_CHARS or not notes.strip() or "\x00" in notes:
        return error(422, "domain_invalid", "Upload readable notes under 4,000 characters.", request_id)
    return start_insight(filename[:-4], notes, request_id, tasks)
