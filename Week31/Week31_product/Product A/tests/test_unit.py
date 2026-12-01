import pytest

import app as product


def test_keyword_result_counts_terms():
    result = product.make_study_insight("memory memory CPU")
    assert result["suggested_keywords"][0] == "memory"
    assert result["word_count"] == 3


def test_keyword_result_skips_common_words():
    result = product.make_study_insight("the cell and the")
    assert result["suggested_keywords"] == ["cell"]


def test_request_schema_accepts_a_basic_item():
    item = product.InsightRequest(subject="biology", notes="cells")
    assert item.subject == "biology"


def test_request_schema_rejects_extra_fields():
    with pytest.raises(Exception):
        product.InsightRequest.model_validate(
            {"subject": "x", "notes": "y", "extra": 1}
        )


def test_worker_marks_success():
    with product.insight_records_lock:
        product.insight_records["unit"] = {"state": "accepted"}
        product.pending_insight_count = 1

    product.analyze_study_notes("unit", "cell notes")

    assert product.insight_records["unit"]["state"] == "completed"
    assert product.pending_insight_count == 0


def test_worker_marks_controlled_failure():
    with product.insight_records_lock:
        product.insight_records["unit"] = {"state": "accepted"}
        product.pending_insight_count = 1

    product.analyze_study_notes("unit", product.CONTROLLED_FAILURE_MARKER)

    assert product.insight_records["unit"]["state"] == "failed"
    assert product.insight_records["unit"]["error_code"] == "analysis_failed"
