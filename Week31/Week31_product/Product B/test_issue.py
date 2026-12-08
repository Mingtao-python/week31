import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient


REPRODUCER_PATH = Path(__file__).with_name("issue_reproducer.py")
MODULE_SPEC = importlib.util.spec_from_file_location(
    "week31_issue_reproducer", REPRODUCER_PATH
)
issue_module = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(issue_module)


def test_streamed_upload_stays_open_until_the_response_finishes():
    response = TestClient(issue_module.app).get("/stream")

    assert response.status_code == 200
    assert response.content == b"synthetic upload for lifecycle test"


def test_actual_multipart_upload_streams_file():
    response = TestClient(issue_module.app).post('/multipart', files={'upload': ('sample.txt', b'actual multipart upload')})
    assert response.status_code == 200
    assert response.content == b'actual multipart upload'

