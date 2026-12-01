import pytest
import app as service

def test_summary_counts_plain_text():
    assert service.summarize_snippet('one api, two api') == {'character_count': 16, 'word_count': 4, 'top_terms': ['api', 'one', 'two']}

def test_summary_skips_stop_words():
    assert service.summarize_snippet('the API and the')['top_terms'] == ['api']

def test_schema_accepts_basic_item():
    assert service.SnippetRequest(label='biology', text='cells').label == 'biology'

def test_schema_rejects_extra_fields():
    with pytest.raises(Exception): service.SnippetRequest.model_validate({'label':'x','text':'y','extra':1})

def test_worker_marks_success():
    with service.job_records_lock:
        service.job_records['unit']={'state':'accepted'}; service.pending_job_count=1
    service.process_snippet_job('unit','api notes')
    assert service.job_records['unit']['state']=='completed' and service.pending_job_count==0

def test_worker_marks_controlled_failure():
    with service.job_records_lock:
        service.job_records['unit']={'state':'accepted'}; service.pending_job_count=1
    service.process_snippet_job('unit',service.CONTROLLED_FAILURE_MARKER)
    assert service.job_records['unit']['state']=='failed' and service.job_records['unit']['error_code']=='analysis_failed'
