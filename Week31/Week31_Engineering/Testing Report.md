# Testing Report

The suite defines 29 API cases in `tests/test_api.py`, 6 synchronous unit checks, and 1 issue-lifecycle regression test (36 total). Run `python -m pytest -q` from this folder after installing `requirements.txt`.

## Execution record

Authoring environment: bundled Python 3.12.14 with FastAPI 0.141.1, Starlette 1.6.0, Pydantic 2.13.5, HTTPX 0.28.1 and pytest 9.1.1. Result: **36 passed**. The run used the local TestClient; the separate timing script used loopback Uvicorn. All project Python files parsed, and OpenAPI generation exposed the four expected routes.

## Measurement

`Implementation 5/measure.py` starts Uvicorn and measures POST response time separately from elapsed time until a GET first reports `completed`. One synthetic local sample returned 202 in 2.341 ms and reached `completed` at 44.958 ms. This is a single sample, not a performance benchmark. Timing from an in-process TestClient includes background task execution and is not used as the response measurement.

Passing tests would show only the listed local contracts under the tested versions and inputs. They cannot establish durability, production security, multi-process consistency or deployment readiness.
