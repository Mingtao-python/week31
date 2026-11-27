# Week31 Engineering — Snippet Lab

This is a small local FastAPI service for checking synthetic text snippets. It demonstrates JSON contracts, a bounded UTF-8 text upload and observable in-process work. The word counts and term hints are simple local rules; there is no model API, database, Redis, authentication, or claim of durable processing.

## Run locally

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs`. To run all tests, stop the server and use `python -m pytest -q`. A job accepted at 202 is only held in this process; poll the returned `status_url`. Restarting the process clears the job list.

## Endpoints

| Method and path | Purpose | Success | Main errors |
|---|---|---|---|
| `GET /health` | Check local process | 200 | — |
| `POST /api/v1/requests` | Submit JSON snippet | 202 | 400 malformed JSON; 413 body limit; 415 media type; 422 type/domain; 429 capacity |
| `GET /api/v1/requests/{job_id}` | Read job state/result | 200 | 404 unknown ID |
| `POST /api/v1/uploads` | Submit UTF-8 text body | 202 | 400 filename; 413 size; 415 media; 422 empty/encoding/domain; 429 capacity |

Upload with `curl.exe -i -H "Content-Type: text/plain" -H "X-Filename: notes.txt" --data-binary "FastAPI keeps request work bounded." http://127.0.0.1:8000/api/v1/uploads`. Do not send personal or confidential files. See the five Implementation folders, Testing Report, Security Report, architecture diagram and issue note for evidence and tradeoffs.

## Versions used for authoring

Python 3.12.14, FastAPI 0.141.1, Starlette 1.6.0, Pydantic 2.13.5, Uvicorn 0.54.0, pytest 9.1.1, HTTPX 0.28.1. The requirements file pins these versions. Run the suite in the documented isolated environment before relying on the results.
