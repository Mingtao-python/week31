# Security Report

## Scope and controls

This is a loopback-only teaching service for synthetic text. JSON bodies are capped at 24 KiB; upload bodies at 16 KiB; text at 4,000 characters; file labels at 100 characters; and queued work at 20 tasks. The service accepts only UTF-8 `text/plain` uploads with a `.txt` label. It rejects empty bytes, invalid encoding, NUL characters and path separators. Names never reach a path operation, and raw bodies are not included in responses or logs.

The app validates JSON syntax, strict field types, field lengths and domain rules separately. Error responses use a short code and safe message; controlled task exceptions become `analysis_failed`. A synthetic marker exists only to exercise the failure path and should be removed from a public deployment.

## Evidence and remaining risks

Negative cases are in `tests/test_api.py`: malformed JSON, wrong types, oversized bodies, empty and invalid UTF-8 uploads, incorrect media type, traversal names, and task failure. These cases demonstrate behavior for this in-process app; they do not prove resistance to slow clients, proxy buffering, denial of service, every Unicode edge case, or vulnerabilities in its runtime dependencies. A request body is bounded as the application reads it; network/proxy-level limits are outside this app. The in-memory job registry is local and loses state on restart. There is no authentication or tenant isolation, so do not expose the service to an untrusted network.
