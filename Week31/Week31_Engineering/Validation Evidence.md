# Validation evidence — 2026-12-08

```text
AST parse passed: 20 Python files
Engineering routes: /health, /api/v1/requests, /api/v1/requests/{job_id}, /api/v1/uploads
Engineering test definitions: 42 total (35 API + 6 unit + 1 issue reproduction)
Engineering pytest result: 42 passed
20-run HTTP response: minimum 1.723 ms; median 14.478 ms; P95 23.051 ms; maximum 23.399 ms
20-run terminal observation: minimum 44.576 ms; median 68.242 ms; P95 79.084 ms; maximum 81.154 ms
Polling interval: 10 ms
```

I also checked Product A and Product B OpenAPI schemas. Product A exposed four routes; Product B exposed `/stream`. All listed test runs used the pinned dependencies in the bundled Python 3.12.14 environment. Timing values are one local synthetic sample, not a benchmark.
