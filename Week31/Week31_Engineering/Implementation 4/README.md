# Implementation 4 — Public issue reproduction

The minimal reproducer is in `reproducer/`. It isolates the file-lifetime seam in FastAPI issue [#10857](https://github.com/fastapi/fastapi/issues/10857): a `yield` dependency owns an `UploadFile`, and a `StreamingResponse` reads it after returning the response object. It creates synthetic bytes locally instead of involving multipart parsing, so the test narrows the question to cleanup timing; it does not prove every upload-parser path.

The issue reporter recorded FastAPI 0.105.0 working and 0.106.0 failing. The same synthetic lifecycle test was run in isolated dependency folders on Python 3.12.14: 0.105.0 passed (1 test), 0.106.0 failed on a closed-file read (1 test), and 0.141.1 passed (1 test). The issue is closed, and PR [#14099](https://github.com/fastapi/fastapi/pull/14099) was merged on Sep 29, 2025. This fixture models yielded-dependency cleanup but does not include the original multipart parser path.

Competing explanations to test: (1) dependency teardown closes the file before streaming begins; (2) Starlette's response iteration or the file wrapper closes it early; (3) the issue is specific to the request parser's UploadFile cleanup rather than a yielded resource. Compare the cleanup timestamp, stream read and framework versions to separate them.
