# Architecture and trust boundary

```mermaid
flowchart LR
  C[Local client: untrusted JSON or text bytes] --> R[FastAPI route and bounded body reader]
  R --> V[JSON parse, Pydantic types, domain checks]
  R -->|valid request| J[Bounded in-memory job registry]
  J --> B[BackgroundTasks worker]
  B --> A[Deterministic term counter]
  A --> J
  J -->|poll by ID| C
```

The route owns transport limits and validation, the worker owns the small analysis step, and the registry owns only process-local state. Upload names are validated as labels and never become filesystem paths. The worker receives bounded text directly; the application stores no upload file. The client controls body bytes, media type, filename and request timing. The service controls size checks, parsing, task count, response fields and whether data is retained.
