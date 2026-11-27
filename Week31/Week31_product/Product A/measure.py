"""Measure acknowledgement time and polling-to-completion separately."""
import json
import threading
import time
import urllib.error
import urllib.request

import uvicorn
from app import app

HOST, PORT = "127.0.0.1", 8766

def request(method, path, body=None, headers=None):
    req = urllib.request.Request(f"http://{HOST}:{PORT}{path}", data=body, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=3) as response:
        return response.status, json.loads(response.read().decode("utf-8"))

def main():
    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=PORT, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.perf_counter() + 5
    while time.perf_counter() < deadline:
        try:
            request("GET", "/health"); break
        except (OSError, urllib.error.URLError):
            time.sleep(0.05)
    body = json.dumps({"subject":"timing-sample","notes":"synthetic cells and study timing sample"}).encode()
    started = time.perf_counter()
    status, accepted = request("POST", "/api/v1/insights", body, {"Content-Type":"application/json"})
    response_ms = (time.perf_counter()-started)*1000
    state, terminal_ms = "unknown", None
    while time.perf_counter()-started < 4:
        _, record = request("GET", accepted["status_url"])
        state = record["state"]
        if state in ("completed", "failed"):
            terminal_ms = (time.perf_counter()-started)*1000; break
        time.sleep(0.01)
    server.should_exit = True; thread.join(timeout=2)
    print(json.dumps({"http_status":status,"http_response_ms":round(response_ms,3),"task_terminal_ms":round(terminal_ms,3) if terminal_ms else None,"state":state,"note":"one local sample; not a performance claim"},indent=2))

if __name__ == "__main__": main()
