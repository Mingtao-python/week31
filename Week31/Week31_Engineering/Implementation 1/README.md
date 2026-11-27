# Implementation 1 — HTTP and JSON contract

The runnable API is in `../app.py`. It has a health check, a JSON request endpoint, a status endpoint and a text upload endpoint. A new request returns 202 with a generated ID and polling URL. A known ID returns the state/result; an unknown ID returns 404.

JSON syntax, field types and application rules are checked in separate steps. Malformed JSON gets 400 `malformed_json`; wrong JSON types get 422 `invalid_type`; whitespace-only values get 422 `domain_invalid`. Error bodies use a small `{error: {code, message}}` shape and never include a stack trace.

Example:

```powershell
curl.exe -i -H "Content-Type: application/json" -d "{"label":"biology","text":"Cells store energy."}" http://127.0.0.1:8000/api/v1/requests
```

The response includes `job_id`, `state`, `request_id`, and `status_url`. The test suite checks these observable parts rather than assuming the worker has durable storage.
