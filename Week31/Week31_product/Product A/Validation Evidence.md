# Validation evidence — 2026-12-08

```text
AST parse passed: all 20 Python files in the Week31 project
Product A OpenAPI paths: /health, /api/v1/insights, /api/v1/insights/{insight_id}, /api/v1/insights/upload
Product A test definitions: 50 total (44 API + 6 unit)
Product A pytest result: 50 passed
20-run HTTP response: minimum 1.704 ms; median 2.420 ms; P95 21.070 ms; maximum 21.568 ms
20-run terminal observation: minimum 46.683 ms; median 59.145 ms; P95 87.587 ms; maximum 93.568 ms
Polling interval: 10 ms
```

The direct checks covered the deterministic analyzer, request model, worker success/failure state, OpenAPI request schema and structured logging. The full HTTP suite and the loopback timing script ran successfully. The timing values are 20 local synthetic measurements and should not be treated as a production benchmark.
