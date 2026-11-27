# Implementation 5 — Repeatable checks and timing

From this folder, `python -m pytest -q` runs the automated tests. The suite covers the API contract, malformed and typed JSON, domain validation, request and upload limits, misleading media metadata, traversal names, cleanup-by-no-persistence, job status and a controlled worker failure.

`Implementation 5/measure.py` starts Uvicorn and measures POST response time separately from elapsed time until a GET first reports `completed`. One synthetic local sample returned 202 in 2.341 ms and reached `completed` at 44.958 ms. This is a single sample, not a performance benchmark. TestClient waits for a Starlette background task as part of its in-process request cycle, so it is not used to claim client-visible response latency.
