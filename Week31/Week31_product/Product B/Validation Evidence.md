# Validation evidence — 2026-11-27

```text
FastAPI issue #10857: closed (source checked 2026-11-27)
Fix PR #14099: merged 2025-09-29 (source checked 2026-11-27)
Separate PR #16467: open (source checked 2026-11-27)
Python syntax parse: passed
OpenAPI schema: /stream
FastAPI 0.105.0: 1 passed; FastAPI 0.106.0: 1 failed with closed-file ValueError
FastAPI 0.141.1: 1 passed; synthetic fixture only, no multipart parser
```

The isolated tests reproduced the same pass/fail boundary as the issue report for this synthetic yielded-dependency fixture. The fixture does not send a multipart upload, so it narrows the lifecycle cause without proving the original parser path. The historical issue outcomes remain separately attributed to the reporter.
