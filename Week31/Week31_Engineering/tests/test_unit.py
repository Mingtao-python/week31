import pytest
import app as service

def test_summary_counts_plain_text():
    assert service.summarize('one api, two api') == {'character_count': 16, 'word_count': 4, 'top_terms': ['api', 'one', 'two']}

def test_summary_skips_stop_words():
    assert service.summarize('the API and the') ['top_terms'] == ['api']

def test_schema_accepts_basic_item():
    assert service.SnippetInput(label='biology', text='cells').label == 'biology'

def test_schema_rejects_extra_fields():
    with pytest.raises(Exception): service.SnippetInput.model_validate({'label':'x','text':'y','extra':1})

def test_worker_marks_success():
    with service.lock:
        service.jobs['unit']={'state':'accepted'}; service.pending=1
    service.run_job('unit','api notes')
    assert service.jobs['unit']['state']=='completed' and service.pending==0

def test_worker_marks_controlled_failure():
    with service.lock:
        service.jobs['unit']={'state':'accepted'}; service.pending=1
    service.run_job('unit',service.FAILURE_MARKER)
    assert service.jobs['unit']['state']=='failed' and service.jobs['unit']['error_code']=='analysis_failed'
