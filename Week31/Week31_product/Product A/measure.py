"""Repeat local timing samples and report HTTP and terminal-observation statistics."""

import json
import statistics
import time
import urllib.request


HOST = "127.0.0.1"
PORT = 8001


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
    raise SystemExit("Start the app on 127.0.0.1:8001 before measuring.")


def main():
    wait_until_healthy()
    http_samples = []
    terminal_samples = []

    for _ in range(20):
        sample_body = json.dumps({
            "subject": "timing-sample",
            "notes": "synthetic cells and study timing sample",
        }).encode()
        job_started_at = time.perf_counter()
        response_status, accepted_job = send_request(
            "POST",
            "/api/v1/insights",
            sample_body,
            {"Content-Type": "application/json"},
        )
        http_samples.append((time.perf_counter() - job_started_at) * 1000)

        while time.perf_counter() - job_started_at < 4:
            _, job_record = send_request("GET", accepted_job["status_url"])
            if job_record["state"] in ("completed", "failed"):
                terminal_samples.append((time.perf_counter() - job_started_at) * 1000)
                break
            time.sleep(0.01)

    def stats(values):
        ordered = sorted(values)
        p95 = ordered[max(0, (95 * len(ordered) + 99) // 100 - 1)]
        return {
            "minimum_ms": round(min(values), 3),
            "median_ms": round(statistics.median(values), 3),
            "p95_ms": round(p95, 3),
            "maximum_ms": round(max(values), 3),
        }

    print(json.dumps({
        "runs": 20,
        "poll_interval_ms": 10,
        "http_status": response_status,
        "http_response": stats(http_samples),
        "terminal_observation": stats(terminal_samples),
        "note": "Local loopback measurements only; polling interval affects terminal-observation time.",
    }, indent=2))


if __name__ == "__main__":
    main()
