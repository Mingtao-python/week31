import pytest
import app as product

def test_keyword_result_counts_terms():
    result=product.make_insight('memory memory CPU')
    assert result['suggested_keywords'][0]=='memory' and result['word_count']==3

def test_result_is_honest_about_model_use():
    assert 'no generative model' in product.make_insight('study text')['summary']

def test_schema_accepts_subject_and_notes():
    assert product.InsightRequest(subject='math',notes='numbers').subject=='math'

def test_schema_rejects_unknown_field():
    with pytest.raises(Exception): product.InsightRequest.model_validate({'subject':'x','notes':'y','admin':True})

def test_worker_completes_job():
    with product.lock:
        product.insights['unit']={'state':'accepted'}; product.pending=1
    product.analyze('unit','cells store energy')
    assert product.insights['unit']['state']=='completed' and product.pending==0

def test_worker_hides_failure_details():
    with product.lock:
        product.insights['unit']={'state':'accepted'}; product.pending=1
    product.analyze('unit',product.FAILURE_MARKER)
    assert product.insights['unit']=={'state':'failed','error_code':'analysis_failed'}
