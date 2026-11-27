import importlib.util
from pathlib import Path
from fastapi.testclient import TestClient

module_path = Path(__file__).with_name('issue_reproducer.py')
spec = importlib.util.spec_from_file_location('week31_issue_reproducer', module_path)
issue_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(issue_module)

def test_yield_dependency_file_stays_open_until_stream_finishes():
    response = TestClient(issue_module.app).get('/stream')
    assert response.status_code == 200
    assert response.content == b'synthetic upload for lifecycle test'
