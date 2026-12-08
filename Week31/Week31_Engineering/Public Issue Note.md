# Public issue note — FastAPI #10857

Checked: **2026-11-27**.

- Source: [Issue #10857](https://github.com/fastapi/fastapi/issues/10857), opened 2023-12-29, currently closed.
- Report: the author observed a streamed `UploadFile` open under FastAPI 0.105.0 and closed while the response generator read it under 0.106.0.
- Related fix: [PR #14099](https://github.com/fastapi/fastapi/pull/14099), merged 2025-09-29; its scope says yielded dependency cleanup is deferred until after the response completes.
- Separate context: [Discussion #10936](https://github.com/fastapi/fastapi/discussions/10936) concerns passing an `UploadFile` to `BackgroundTasks`; it is not evidence that every background file use behaves the same way.
- Another separate source: [PR #16467](https://github.com/fastapi/fastapi/pull/16467), checked on 2026-12-08 and currently open. Its official title is “Add a section on handling errors inside background tasks”; it documents task-exception behavior and is separate from the upload lifetime fix for #10857.

## Version / observation matrix

| Environment | Source or test | Observation |
|---|---|---|
| FastAPI 0.105.0, Python 3.12.14 | Local isolated run plus issue author's report | 1 test passed; the streaming response returned the full synthetic payload. |
| FastAPI 0.106.0, Python 3.12.14 | Local isolated run plus issue author's report | 1 test failed with `ValueError: I/O operation on closed file` during streaming. |
| FastAPI 0.141.1, Python 3.12.14 | Local isolated run | 1 test passed; the response was HTTP 200 with the full synthetic payload. |

## Competing explanations

1. A yielded dependency's cleanup ran before a streaming response consumed its body.
2. The response iterator or Starlette file wrapper closed the stream independently.
3. The issue depends on FastAPI's parsed upload lifetime, while a manually created `UploadFile` only models the dependency cleanup boundary.

The version comparison supports explanation 1 for a yielded dependency: the fixture passes on 0.105.0, fails on 0.106.0, and passes on 0.141.1. A separate multipart `File(...)` case with `python-multipart` installed is still needed to match the issue's original upload route. This fixture does not prove every upload path.
