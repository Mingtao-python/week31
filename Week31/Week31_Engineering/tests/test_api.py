import json
import pytest
from fastapi.testclient import TestClient
import app as service

client = TestClient(service.app)

@pytest.fixture(autouse=True)
def clean_jobs():
    with service.job_records_lock:
        service.job_records.clear()
        service.pending_job_count = 0
    yield

def create(payload=None, raw=None, headers=None):
    if raw is not None:
        return client.post('/api/v1/requests', content=raw, headers=headers or {'content-type':'application/json'})
    return client.post('/api/v1/requests', json=payload or {'label':'week31','text':'FastAPI request tests and file lifecycle'})

def upload(body=b'FastAPI upload notes', filename='notes.txt', content_type='text/plain'):
    return client.post('/api/v1/uploads', content=body, headers={'content-type':content_type,'x-filename':filename})

def test_health_is_available():
    response=client.get('/health'); assert response.status_code==200 and response.json()['state']=='ok'
def test_create_returns_accepted_contract():
    response=create(); assert response.status_code==202 and response.json()['state']=='accepted'
def test_create_includes_correlation_id():
    assert create().json()['request_id']
def test_create_includes_status_url():
    data=create().json(); assert data['status_url'].endswith(data['job_id'])
def test_job_completes_and_counts_words():
    data=create().json(); job=client.get(data['status_url']).json(); assert job['state']=='completed' and job['result']['word_count']==6
def test_unknown_job_is_404():
    assert client.get('/api/v1/requests/missing').status_code==404
def test_post_wrong_content_type_is_415():
    assert create(raw=b'{}',headers={'content-type':'text/plain'}).status_code==415
def test_malformed_json_is_400():
    response=create(raw=b'{bad'); assert response.status_code==400 and response.json()['error']['code']=='malformed_json'
def test_json_array_is_rejected_as_wrong_top_level_type():
    response=create(raw=b'[]'); assert response.status_code==422 and response.json()['error']['code']=='invalid_type'
def test_numeric_text_is_rejected_as_invalid_type():
    response=create(raw=b'{"label":7,"text":"hello"}'); assert response.json()['error']['code']=='invalid_type'
def test_unknown_field_is_rejected():
    assert create({'label':'x','text':'hello','admin':True}).status_code==422
def test_missing_required_field_is_rejected():
    assert create({'label':'x'}).status_code==422
def test_empty_label_is_rejected_by_schema():
    assert create({'label':'','text':'hello'}).status_code==422
def test_whitespace_text_is_domain_invalid():
    response=create({'label':'x','text':'   '}); assert response.json()['error']['code']=='domain_invalid'
def test_json_body_size_is_bounded():
    response=create(raw=b'{"label":"x","text":"'+b'a'*25000+b'"}'); assert response.status_code==413
def test_valid_utf8_upload_is_accepted():
    assert upload().status_code==202
def test_empty_upload_is_rejected():
    assert upload(b'').status_code==422
def test_oversized_upload_is_rejected():
    assert upload(b'a'*16385).status_code==413
def test_wrong_upload_media_type_is_rejected():
    assert upload(content_type='application/octet-stream').status_code==415
def test_invalid_utf8_is_rejected():
    assert upload(b'\xff\xfe').status_code==422
def test_path_traversal_filename_is_rejected():
    assert upload(filename='../escape.txt').status_code==400
def test_backslash_filename_is_rejected():
    assert upload(filename='..\\escape.txt').status_code==400
def test_long_filename_is_rejected():
    assert upload(filename='a'*97+'.txt').status_code==400
def test_upload_job_does_not_echo_supplied_path():
    response=upload(filename='chapter 1.txt')
    assert response.status_code == 202
    assert 'chapter 1' not in response.text
def test_controlled_background_failure_is_observable():
    data=create({'label':'demo','text':'[[WEEK31_CONTROLLED_FAILURE]]'}).json(); job=client.get(data['status_url']).json(); assert job['state']=='failed' and job['error_code']=='analysis_failed'
def test_failed_job_does_not_return_exception_details():
    data=create({'label':'demo','text':'[[WEEK31_CONTROLLED_FAILURE]]'}).json(); body=client.get(data['status_url']).text; assert 'RuntimeError' not in body
def test_result_skips_common_stop_words():
    data=create({'label':'demo','text':'the the the api'}).json(); assert client.get(data['status_url']).json()['result']['top_terms']==['api']
def test_result_has_no_raw_text_field():
    data=create({'label':'demo','text':'private synthetic phrase'}).json(); assert 'text' not in client.get(data['status_url']).json()
def test_job_count_is_bounded_by_eviction():
    for i in range(service.MAX_JOBS+1): create({'label':f'n{i}','text':'small text'})
    assert len(service.job_records) <= service.MAX_JOBS

def test_worker_busy_limit_rejects_extra_job_without_creating_record():
    with service.job_records_lock:
        service.pending_job_count = service.MAX_PENDING_JOBS
        before = len(service.job_records)
    response = create({'label':'capacity','text':'one synthetic text'})
    assert response.status_code == 429
    assert response.json()['error']['code'] == 'worker_busy'
    assert len(service.job_records) == before

def test_pending_capacity_is_released_after_failure():
    data = create({'label':'demo','text':'[[WEEK31_CONTROLLED_FAILURE]]'}).json()
    assert client.get(data['status_url']).json()['state'] == 'failed'
    assert service.pending_job_count == 0

def test_unknown_job_error_includes_request_id():
    response = client.get('/api/v1/requests/missing')
    assert response.status_code == 404
    assert response.json()['request_id']

def test_misleading_json_content_type_is_rejected():
    response = create(raw=b'{}', headers={'content-type':'text/plain; x=application/json'})
    assert response.status_code == 415

def test_content_type_with_accepted_charset_is_accepted():
    response = create(raw=b'{"label":"x","text":"hello"}', headers={'content-type':'application/json; charset=utf-8'})
    assert response.status_code == 202

def test_structured_logs_correlate_requests_without_raw_sensitive_text(caplog):
    caplog.set_level("INFO")
    data = create({'label':'log demo','text':'private synthetic log phrase'}).json()
    client.get(data['status_url'])
    combined = caplog.text
    assert data['request_id'] in combined
    assert 'private synthetic log phrase' not in combined

