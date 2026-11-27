# Product B — FastAPI #10857 lifecycle reproduction

This folder is a separate reproduction package for the closed public issue [fastapi/fastapi#10857](https://github.com/fastapi/fastapi/issues/10857). The tiny app yields a synthetic in-memory UploadFile from a dependency, then reads it through a StreamingResponse. It keeps multipart parser behavior out of the first experiment. That makes this a narrow lifecycle reproducer, not a claim that every real upload path is covered.

## Run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn issue_reproducer:app --host 127.0.0.1 --port 8014
```

Open `http://127.0.0.1:8014/stream`; expected body is `synthetic upload for lifecycle test` on fixed versions. The source issue reports 0.105.0 open and 0.106.0 closed while streaming. My isolated run matched that boundary: 0.105.0 passed, 0.106.0 raised `ValueError` on a closed file, and 0.141.1 passed. This is a synthetic yielded-dependency fixture; it does not include multipart parsing.
