import pytest
from fastapi.testclient import TestClient
import app as product

client=TestClient(product.app)

@pytest.fixture(autouse=True)
def clear_state():
    with product.insight_records_lock:
        product.insight_records.clear()
        product.pending_insight_count = 0
    yield

def create(payload=None, raw=None, headers=None):
    if raw is not None: return client.post('/api/v1/insights',content=raw,headers=headers or {'content-type':'application/json'})
    return client.post('/api/v1/insights',json=payload or {'subject':'biology','notes':'Cells carry energy and cells store information'})

def upload(body=b'Cells carry energy', filename='biology.txt', media='text/plain'):
    return client.post('/api/v1/insights/upload',content=body,headers={'content-type':media,'x-filename':filename})

def test_health_check(): assert client.get('/health').json()['service']=='study-insights'
def test_create_returns_202(): assert create().status_code==202
def test_create_has_an_id(): assert create().json()['insight_id']
def test_create_includes_polling_link():
    item=create().json(); assert item['status_url'].endswith(item['insight_id'])
def test_job_finishes_with_keyword_hints():
    item=create().json(); result=client.get(item['status_url']).json(); assert result['state']=='completed' and 'cells' in result['result']['suggested_keywords']
def test_result_discloses_local_non_generative_method():
    item=create().json(); assert 'no generative model' in client.get(item['status_url']).json()['result']['summary']
def test_unknown_insight_returns_404(): assert client.get('/api/v1/insights/nope').status_code==404
def test_post_wrong_media_type_returns_415(): assert create(raw=b'{}',headers={'content-type':'text/plain'}).status_code==415
def test_json_substring_parameter_does_not_pass_media_type_check():
    assert create(raw=b'{}',headers={'content-type':'text/plain; x=application/json'}).status_code==415
def test_invalid_json_media_type_suffix_is_rejected():
    assert create(raw=b'{}',headers={'content-type':'application/json-invalid'}).status_code==415
def test_invalid_json_syntax_has_400_contract():
    result=create(raw=b'{oops'); assert result.status_code==400 and result.json()['error']['code']=='malformed_json'
def test_json_array_is_not_an_object(): assert create(raw=b'[]').json()['error']['code']=='invalid_type'
def test_number_where_subject_text_is_expected_is_rejected(): assert create(raw=b'{"subject":4,"notes":"ok"}').json()['error']['code']=='invalid_type'
def test_extra_properties_are_rejected(): assert create({'subject':'x','notes':'valid notes','role':'admin'}).status_code==422
def test_missing_notes_are_rejected(): assert create({'subject':'x'}).status_code==422
def test_empty_subject_is_rejected(): assert create({'subject':'','notes':'valid'}).status_code==422
def test_whitespace_notes_are_domain_invalid(): assert create({'subject':'math','notes':'  '}).json()['error']['code']=='domain_invalid'
def test_json_body_has_size_limit(): assert create(raw=b'{"subject":"s","notes":"'+b'x'*25000+b'"}').status_code==413
def test_text_upload_is_accepted(): assert upload().status_code==202
def test_empty_file_is_rejected(): assert upload(b'').status_code==422
def test_upload_byte_limit_accepts_exact_limit(): assert upload(b'x'*16384).status_code==202
def test_file_above_16k_is_rejected(): assert upload(b'x'*16385).status_code==413
def test_character_limit_accepts_4000_characters(): assert upload('中'*4000 .encode('utf-8')).status_code==202
def test_character_limit_rejects_4001_characters(): assert upload('中'*4001 .encode('utf-8')).status_code==422
def test_misleading_content_type_is_rejected(): assert upload(media='image/png').status_code==415
def test_non_utf8_file_is_rejected(): assert upload(b'\xff').status_code==422
def test_traversal_filename_is_rejected(): assert upload(filename='..\\outside.txt').status_code==400
def test_absolute_filename_is_rejected(): assert upload(filename='C:\\temp\\notes.txt').status_code==400
def test_non_txt_filename_is_rejected(): assert upload(filename='notes.exe').status_code==400
def test_long_filename_is_rejected(): assert upload(filename='x'*100+'.txt').status_code==400
def test_file_content_is_not_echoed_back(): assert 'Cells carry energy' not in upload().text
def test_controlled_failure_becomes_failed_state():
    item=create({'subject':'demo','notes':'[[WEEK31_CONTROLLED_FAILURE]]'}).json(); assert client.get(item['status_url']).json()['state']=='failed'
def test_background_error_is_not_leaked_to_client():
    item=create({'subject':'demo','notes':'[[WEEK31_CONTROLLED_FAILURE]]'}).json(); text=client.get(item['status_url']).text; assert 'RuntimeError' not in text
def test_job_does_not_retain_raw_notes_in_public_status():
    item=create({'subject':'demo','notes':'my private synthetic note'}).json(); assert 'notes' not in client.get(item['status_url']).json()
def test_keywords_are_ranked_by_count():
    item=create({'subject':'demo','notes':'memory memory memory CPU'}).json(); assert client.get(item['status_url']).json()['result']['suggested_keywords'][0]=='memory'
def test_completion_time_is_recordable_separately_from_http_timing():
    item=create().json(); state=client.get(item['status_url']).json(); assert state['state']=='completed' and state['result']['character_count']>0

