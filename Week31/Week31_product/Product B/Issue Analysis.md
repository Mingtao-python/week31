# Maintainer-style issue analysis

## Source and status

Checked 2026-11-27: [FastAPI issue #10857](https://github.com/fastapi/fastapi/issues/10857) is closed. Its reporter described a StreamingResponse that reads an UploadFile; the reported file was open on 0.105.0 and closed on 0.106.0. [PR #14099](https://github.com/fastapi/fastapi/pull/14099) was merged on 2025-09-29 to defer yielded dependency cleanup until the response finishes. That source history supports a cleanup-timing explanation.

## What this package tests

The app creates its own small SpooledTemporaryFile and wraps it as UploadFile in a `yield` dependency. The response generator consumes that object after the endpoint returns. This isolates dependency teardown timing without network uploads or user files. It is a lifecycle model of the reported failure, not an exact copy of the original multipart route.

## Expected versus observed

Expected on fixed releases: the generator reads all bytes before dependency cleanup and returns the full body. Observed in isolated Python 3.12.14 environments: 0.105.0 passed with the full body, 0.106.0 failed on `I/O operation on closed file`, and 0.141.1 passed with HTTP 200. This matches the reported version boundary in the narrow yielded-dependency fixture, but it does not cover multipart upload parsing.

## Hypotheses and next check

1. FastAPI runs the `yield` cleanup before response streaming begins; a pre-fix run should fail on the first read.
2. The response iteration or Starlette's file wrapper closes the object; record its `closed` state immediately before and after each chunk read.
3. The original failure depends on FastAPI's UploadFile parser cleanup, which the synthetic dependency fixture deliberately excludes. Add a multipart `File(...)` route and compare separately.

For independent verification, repeat each pinned environment at least three times and add a separate multipart `File(...)` case. Record Python, FastAPI, Starlette, test output and exact commands. The single runs here establish a first version comparison, not a broad compatibility guarantee.

This closed issue is still a useful engineering case because it provides a version-specific symptom and a regression question. It is not an open paid order.

Official source verification on 2026-12-08: PR #16467 is open and titled “Add a section on handling errors inside background tasks.” It proposes documentation showing that a raised task exception cannot change an already-sent response and requires logging or a task queue. This PR is separate from issue #10857 and does not replace or fix the upload lifetime behavior.
