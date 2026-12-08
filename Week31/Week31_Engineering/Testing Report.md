# Testing Report

The suite defines 29 API cases in `tests/test_api.py`, 6 synchronous unit checks, and 1 issue-lifecycle regression test (36 total). Run `python -m pytest -q` from this folder after installing `requirements.txt`.

## Execution record

Authoring environment: Python 3.12.14 with FastAPI 0.141.1, Starlette 1.6.0, Pydantic 2.13.5, HTTPX 0.28.1 and pytest 9.1.1. Final result: **42 passed**. The run used the local TestClient; the separate timing script used loopback Uvicorn. All project Python files parsed, and OpenAPI generation exposed the request schema and four expected routes.

## Measurement

`Implementation 5/measure.py` starts Uvicorn and measures POST response time separately from elapsed time until a GET first reports `completed`. Across 20 synthetic local runs, HTTP 202 response time was 1.723–23.399 ms (median 14.478 ms, P95 23.051 ms), and terminal observation was 44.576–81.154 ms (median 68.242 ms, P95 79.084 ms) with a 10 ms polling interval. These are local loopback measurements, not a performance benchmark. Timing from an in-process TestClient includes background task execution and is not used as the response measurement.

Passing tests would show only the listed local contracts under the tested versions and inputs. They cannot establish durability, production security, multi-process consistency or deployment readiness.
