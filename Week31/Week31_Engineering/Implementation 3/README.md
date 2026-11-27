# Implementation 3 — Background work

Accepted jobs begin in `accepted`, then become `completed` or `failed`. The deterministic marker `[[WEEK31_CONTROLLED_FAILURE]]` creates one controlled failure for local testing. The request response remains 202; clients poll the status URL to see the later state. The public state contains an error code, not an exception or stack trace.

The task uses FastAPI `BackgroundTasks`, a process-local dictionary, a lock and a maximum of 20 pending jobs. This is a small demonstration, not a queue. A restart loses status, forced termination may interrupt work, and multiple server workers would have separate dictionaries. The request ID is returned with the job and is not accompanied by raw note contents in logs.
