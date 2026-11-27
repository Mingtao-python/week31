# Implementation 2 — Upload boundary

`POST /api/v1/uploads` accepts a raw UTF-8 text body with `Content-Type: text/plain` and an `X-Filename` ending in `.txt`. The body limit is 16 KiB and the decoded text limit is 4,000 characters. Empty bytes, invalid UTF-8, non-text media types, NUL characters, long names, and slash/backslash paths are rejected.

The supplied name is never joined to a directory or used to open a file. The request bytes are read in chunks and kept only long enough to queue the bounded in-process task; no upload is written to disk. On parse errors, the route returns before queuing work. A processing failure drops the worker argument when the task ends. A forced process termination can still discard queued work and in-memory state.

The media type and filename remain client claims. UTF-8 validity only proves the bytes can be decoded; it does not prove the text is safe or truthful. This toy service is limited to synthetic class notes.
