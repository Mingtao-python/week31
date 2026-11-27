# Validation evidence — 2026-11-27

```text
AST parse passed: 20 Python files
Engineering routes: /health, /api/v1/requests, /api/v1/requests/{job_id}, /api/v1/uploads
Engineering test definitions: 36 total (29 API + 6 unit + 1 issue reproduction)
Engineering pytest result: 36 passed
Loopback timing sample: HTTP 202 in 2.341 ms; terminal state completed at 44.958 ms
```

I also checked Product A and Product B OpenAPI schemas. Product A exposed four routes; Product B exposed `/stream`. All listed test runs used the pinned dependencies in the bundled Python 3.12.14 environment. Timing values are one local synthetic sample, not a benchmark.
