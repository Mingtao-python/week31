"""Take one local timing sample of request acceptance and job completion."""

import json
import time
import urllib.request


HOST = "127.0.0.1"
PORT = 8000


def send_request(method, path, body=None, headers=None):
    """Send a request to the local service and decode its JSON response."""
    request = urllib.request.Request(
        f"http://{HOST}:{PORT}{path}",
        data=body,
        headers=headers or {},
        method=method,
    )
    with urllib.request.urlopen(request, timeout=3) as response:
        payload = json.loads(response.read().decode("utf-8"))
        return response.status, payload


def wait_until_healthy():
    """Wait briefly for the locally running app to accept requests."""
    for _ in range(20):
        try:
            send_request("GET", "/health")
            return
        except Exception:
            time.sleep(0.1)
    raise SystemExit("Start the app on 127.0.0.1:8000 before measuring.")


def main():
    wait_until_healthy()
    sample_body = json.dumps(
        {
            "label": "timing-sample",
            "text": "synthetic response and task timing sample",
        }
    ).encode()

    job_started_at = time.perf_counter()
    response_status, accepted_job = send_request(
        "POST",
        "/api/v1/requests",
        sample_body,
        {"Content-Type": "application/json"},
    )
    response_ms = (time.perf_counter() - job_started_at) * 1000
    terminal_ms = None

    while time.perf_counter() - job_started_at < 4:
        _, job_state = send_request("GET", accepted_job["status_url"])
        if job_state["state"] in ("completed", "failed"):
            terminal_ms = (time.perf_counter() - job_started_at) * 1000
            break
        time.sleep(0.01)

    print(
        json.dumps(
            {
                "http_status": response_status,
                "http_response_ms": round(response_ms, 3),
                "task_terminal_ms": round(terminal_ms, 3) if terminal_ms else None,
                "state": job_state["state"],
                "note": "one local sample; not a performance guarantee",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
