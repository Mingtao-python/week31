# Product A traceability

| User story | Endpoint | Automated evidence |
|---|---|---|
| Submit a study request and get an ID | `POST /api/v1/insights` | `test_create_returns_202`, `test_create_has_an_id`, `test_create_includes_polling_link` |
| Poll to see result or failure | `GET /api/v1/insights/{id}` | finish, keyword, unknown-ID, and controlled-failure tests |
| Upload a small note | `POST /api/v1/insights/upload` | accepted, empty, >16 KiB, MIME, encoding, filename, traversal tests |
| See clear errors for bad input | Both POST routes | malformed JSON, wrong type, missing/extra fields, whitespace and size tests |
| Reviewer can repeat a local run | README and requirements | `python -m pytest -q`; timing method in Testing Report |
