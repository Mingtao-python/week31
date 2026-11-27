# Example contract trace

These are expected examples from the documented contract, not captured HTTP output. The current authoring host cannot finish an asyncio HTTP request, so no response bytes are represented as observed evidence.

Valid request:

```http
POST /api/v1/requests HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json

{"label":"biology","text":"Cells store energy."}
```

Expected first response: `202 Accepted`, a generated `job_id`, `state: accepted`, a request correlation ID and a `status_url`. A later GET to that URL is expected to return either `completed` plus a local summary or `failed` plus a safe error code.

Malformed body:

```http
POST /api/v1/requests HTTP/1.1
Content-Type: application/json

{not-json
```

Expected response: `400` with `error.code` equal to `malformed_json`. The route rejects the body before creating a job.
