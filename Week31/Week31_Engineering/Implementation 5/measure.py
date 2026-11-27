"""Measure HTTP acknowledgement separately from observed local completion."""
import json
import threading
import time
import urllib.error
import urllib.request

import uvicorn

from app import app

HOST = "127.0.0.1"
PORT = 8765

def request(method, path, body=None, headers=None):
    req = urllib.request.Request(f"http://{HOST}:{PORT}{path}", data=body, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=3) as response:
        return response.status, json.loads(response.read().decode("utf-8"))

def main():
    config = uvicorn.Config(app, host=HOST, port=PORT, log_level="warning", lifespan="off")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.perf_counter() + 5
    while time.perf_counter() < deadline:
        try:
            request("GET", "/health")
            break
        except (OSError, urllib.error.URLError):
            time.sleep(0.05)
    body = json.dumps({"label":"timing-sample","text":"synthetic response and task timing sample"}).encode()
    started = time.perf_counter()
    status, accepted = request("POST", "/api/v1/requests", body, {"Content-Type":"application/json"})
    response_ms = (time.perf_counter() - started) * 1000
    done_ms = None
    while time.perf_counter() - started < 4:
        _, state = request("GET", accepted["status_url"])
        if state["state"] in ("completed", "failed"):
            done_ms = (time.perf_counter() - started) * 1000
            break
        time.sleep(0.01)
    server.should_exit = True
    thread.join(timeout=2)
    print(json.dumps({"http_status": status, "http_response_ms": round(response_ms, 3), "task_terminal_ms": round(done_ms, 3) if done_ms else None, "state": state["state"], "note":"one local sample; not a performance guarantee"}, indent=2))

if __name__ == "__main__":
    main()
