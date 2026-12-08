# Product A Testing Report

`tests/test_product.py` contains API cases for the acceptance stories, response contract, job outcomes, malformed/type/domain inputs, upload boundaries, filename handling, capacity, safe failure behavior and correlation logging. Run them with `python -m pytest -q` after installing `requirements.txt`.

## Execution status

The code was authored against Python 3.12.14, FastAPI 0.141.1, Starlette 1.6.0, Pydantic 2.13.5, HTTPX 0.28.1 and pytest 9.1.1. The final Product A suite passed: **50 passed**. All project Python files parsed, and the OpenAPI schema exposed four routes and the JSON request model. A 20-run loopback timing measurement was recorded in `Validation Evidence.md`.

## Timing and limits

The project keeps HTTP response time conceptually separate from task completion time: clients time the POST, then poll the status URL until terminal state. Across 20 synthetic runs, HTTP 202 response time was 1.704–21.568 ms (median 2.420 ms, P95 21.070 ms), and terminal observation was 46.683–93.568 ms (median 59.145 ms, P95 87.587 ms) with a 10 ms polling interval. The 40 ms simulated work delay makes the transition easier to observe and is not a throughput benchmark. Tests do not prove production readiness, durability, concurrency safety across multiple worker processes, or a real AI model's accuracy.
