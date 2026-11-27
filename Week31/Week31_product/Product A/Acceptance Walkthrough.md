# Clean local acceptance walkthrough

1. Create a fresh Python 3.12 virtual environment and install `requirements.txt`.
2. Start `python -m uvicorn app:app --host 127.0.0.1 --port 8000`; open `/docs` and confirm the four routes.
3. POST a valid subject and note to `/api/v1/insights`; check the response is 202 with an ID and status URL.
4. GET the status URL until it reports `completed`; check keyword hints and the message that no generative model was called.
5. POST a small `text/plain` upload with `X-Filename: biology.txt`; check it also returns a job ID.
6. Try an empty file and an `image/png` media type; each should return a 4xx error. Try `../outside.txt`; the route should reject it and never create a path.
7. Submit the controlled marker `[[WEEK31_CONTROLLED_FAILURE]]` in synthetic notes; check that the later state is `failed` without exception details.
8. Stop the server, run `python -m pytest -q`, and preserve the actual output. Restarting the service clears old IDs; that is expected for this in-memory version.

This walkthrough was exercised by the HTTP suite and a local timing sample. Repeat it after a clean install to confirm the same behavior on your machine.
