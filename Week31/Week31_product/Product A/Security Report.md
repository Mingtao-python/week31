# Security Report

The supported input is synthetic plain text. The API limits JSON to 24 KiB, upload bodies to 16 KiB, analysis notes to 4,000 characters, in-flight work to 20 jobs and retained job records to 100. The app validates media type, UTF-8 decoding, filename extension and path separators. It never joins user metadata to a path, stores the uploaded file, or returns note contents in status responses. Expected failures use structured codes without internal exception text.

The service does not return the full raw note body or persist the full raw note. It does return extracted keyword fragments in `suggested_keywords`, because those terms are a required product feature. Synthetic, non-confidential input is therefore required.

The test suite includes malformed syntax, wrong JSON types, domain-invalid whitespace, request size, empty/large/binary/mislabelled upload, traversal labels, unknown IDs and controlled background failure. These tests check this implementation only. The application does not enforce network-level request limits before bytes reach the process, authenticate users, isolate tenants, encrypt persistent data, survive process termination or defend a public service from resource exhaustion. It should bind to loopback and not receive private notes. Remove the synthetic failure marker and add appropriate deployment controls before any real use.
