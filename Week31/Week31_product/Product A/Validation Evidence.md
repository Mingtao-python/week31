# Validation evidence — 2026-11-27

```text
AST parse passed: all 20 Python files in the Week31 project
Product A OpenAPI paths: /health, /api/v1/insights, /api/v1/insights/{insight_id}, /api/v1/insights/upload
Product A test definitions: 37 total (31 API + 6 unit)
Product A pytest result: 37 passed
Loopback timing sample: HTTP 202 in 27.333 ms; terminal state completed at 76.504 ms
```

The direct checks covered the deterministic analyzer, request model and worker success/failure state. The full HTTP suite and the loopback timing script ran successfully. The timing value is one synthetic sample and should not be treated as a performance claim.
