# Product A architecture

```mermaid
flowchart LR
  S[Student client] -->|bounded JSON or UTF-8 text| API[FastAPI routes]
  API --> V[Syntax, strict types, product rules]
  V -->|accepted job| Q[20-slot in-process BackgroundTasks]
  Q --> K[Local keyword frequency baseline]
  K --> M[100-record memory registry]
  M -->|poll by insight ID| S
```

The student owns request content, media metadata and filename claims. The service owns parsing, body limits, filename validation, task capacity and public response shape. A small route layer separates transport validation from `make_insight`. The registry is process-local; there is no database or external worker. Upload bytes are not persisted to disk.
