# Run the file-lifecycle reproducer

Use Python 3.12 in an isolated virtual environment. For the current check, install `requirements.txt`, then run `python -m pytest -q`. For the two historical versions, create separate environments and install `requirements-0.105.txt` and `requirements-0.106.txt`; do not install different sets into one environment. The historical outcome in the source issue is a report by its author, not a result measured in this package environment.

The fixture is deliberately synthetic. It creates an in-memory `UploadFile` in a `yield` dependency and streams it after the route returns. It removes multipart parsing from the experiment. A current-version pass supports the inference that this isolated cleanup boundary now works; it does not prove all upload/stream combinations are safe.
