# Independent verification plan

1. Create a clean virtual environment for each version; use `requirements-0.105.txt`, `requirements-0.106.txt` and `requirements.txt` respectively; do not share installed packages.
2. Record `python --version`, `pip show fastapi starlette`, OS and the exact command.
3. Run `python -m pytest -q`; preserve full output.
4. For historical runs, record the response exception and whether the fixture file is open at the first generator read.
5. For the current version, expect HTTP 200 and the complete synthetic body.
6. Add a second, separate multipart-upload experiment only after the lifecycle fixture is understood; record that it tests another layer.
7. Repeat each environment three times to rule out a one-off timing result. Do not infer durable background behavior from this streaming test.
