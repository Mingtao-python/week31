# AI Backend Server V1 — Study Insights

## Who it is for

A student who wants quick, local keyword hints from a short set of study notes. The service uses a transparent frequency-based baseline; it does not call a generative AI model. This keeps the Week31 example free of paid APIs and makes each result repeatable.

## Four small user stories

1. As a student, I can submit a subject and notes; acceptance means the API returns 202, a unique ID and a status URL.
2. As a student, I can poll that ID; acceptance means I can observe `accepted`, `completed` or `failed`, with a result only on success.
3. As a student, I can upload a small UTF-8 `.txt` note; acceptance means a valid upload creates the same job and a rejected upload creates none.
4. As a reviewer, I can send bad JSON, wrong types, oversized or misleading uploads; acceptance means each gets a safe 4xx error code and no raw text is echoed.

## Setup and run

```powershell
cd "Week31\Week31_product\Product A"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Use `/docs` or the examples in `User Manual.md`. Run tests with `python -m pytest -q`. The service holds up to 20 pending jobs and 100 recent records in memory. A restart removes them. It is designed for a local walkthrough, not a public deployment.

## Contract summary

| Method and path | Input | Result |
| --- | --- | --- |
| `GET /health` | none | 200 local health |
| `POST /api/v1/insights` | JSON `{subject, notes}` | 202 with `insight_id`, `request_id`, `status_url` |
| `GET /api/v1/insights/{insight_id}` | ID | 200 state/result or 404 |
| `POST /api/v1/insights/upload` | UTF-8 `text/plain`, `X-Filename: notes.txt` | 202 job or 4xx validation error |

JSON body limit is 24 KiB; upload is 16 KiB and note text is 4,000 characters. Error bodies have an `error.code` and safe message. See Testing Report, Security Report, Traceability, Project Reflection and Architecture.
