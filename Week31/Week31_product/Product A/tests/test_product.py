import pytest
from fastapi.testclient import TestClient

import app as product


client = TestClient(product.app)


@pytest.fixture(autouse=True)
def clear_state():
    with product.insight_records_lock:
        product.insight_records.clear()
        product.pending_insight_count = 0
    yield


def create(payload=None, raw=None, headers=None):
    if raw is not None:
        return client.post(
            "/api/v1/insights",
            content=raw,
            headers=headers or {"content-type": "application/json"},
        )
    return client.post(
        "/api/v1/insights",
        json=payload
        or {
            "subject": "biology",
            "notes": "Cells carry energy and cells store information",
        },
    )


def upload(body=b"Cells carry energy", filename="biology.txt", media="text/plain"):
    return client.post(
        "/api/v1/insights/upload",
        content=body,
        headers={"content-type": media, "x-filename": filename},
    )


def test_health_check():
    assert client.get("/health").json()["service"] == "study-insights"


def test_create_returns_202():
    assert create().status_code == 202


def test_create_has_an_id():
    assert create().json()["insight_id"]


def test_create_includes_polling_link():
    item = create().json()
    assert item["status_url"].endswith(item["insight_id"])


def test_job_finishes_with_keyword_hints():
    item = create().json()
    result = client.get(item["status_url"]).json()
    assert result["state"] == "completed"
    assert "cells" in result["result"]["suggested_keywords"]


def test_result_discloses_local_non_generative_method():
    item = create().json()
    result = client.get(item["status_url"]).json()
    assert "no generative model" in result["result"]["summary"]


def test_unknown_insight_returns_404():
    assert client.get("/api/v1/insights/nope").status_code == 404


def test_post_wrong_media_type_returns_415():
    response = create(
        raw=b"{}",
        headers={"content-type": "text/plain"},
    )
    assert response.status_code == 415


def test_json_substring_parameter_does_not_pass_media_type_check():
    response = create(
        raw=b"{}",
        headers={"content-type": "text/plain; x=application/json"},
    )
    assert response.status_code == 415


def test_invalid_json_media_type_suffix_is_rejected():
    response = create(
        raw=b"{}",
        headers={"content-type": "application/json-invalid"},
    )
    assert response.status_code == 415


def test_invalid_json_syntax_has_400_contract():
    result = create(raw=b"{oops")
    assert result.status_code == 400
    assert result.json()["error"]["code"] == "malformed_json"


def test_json_array_is_not_an_object():
    result = create(raw=b"[]")
    assert result.json()["error"]["code"] == "invalid_type"


def test_number_where_subject_text_is_expected_is_rejected():
    result = create(raw=b'{"subject":4,"notes":"ok"}')
    assert result.json()["error"]["code"] == "invalid_type"


def test_extra_properties_are_rejected():
    response = create(
        {"subject": "x", "notes": "valid notes", "role": "admin"}
    )
    assert response.status_code == 422


def test_missing_notes_are_rejected():
    assert create({"subject": "x"}).status_code == 422


def test_empty_subject_is_rejected():
    assert create({"subject": "", "notes": "valid"}).status_code == 422


def test_whitespace_notes_are_domain_invalid():
    result = create({"subject": "math", "notes": "  "})
    assert result.json()["error"]["code"] == "domain_invalid"


def test_json_body_has_size_limit():
    response = create(
        raw=b'{"subject":"s","notes":"' + b"x" * 25000 + b"}"
    )
    assert response.status_code == 413


def test_text_upload_is_accepted():
    assert upload().status_code == 202


def test_empty_file_is_rejected():
    assert upload(b"").status_code == 422


def test_ascii_3999_characters_are_accepted():
    assert upload(b"x" * 3999).status_code == 202


def test_ascii_4000_characters_are_accepted():
    assert upload(b"x" * 4000).status_code == 202


def test_ascii_4001_characters_are_rejected():
    assert upload(b"x" * 4001).status_code == 422


def test_file_above_16k_is_rejected():
    assert upload(b"x" * 16385).status_code == 413


def test_character_limit_accepts_4000_characters():
    response = upload(("中" * 4000).encode("utf-8"))
    assert response.status_code == 202


def test_character_limit_rejects_4001_characters():
    response = upload(("中" * 4001).encode("utf-8"))
    assert response.status_code == 422


def test_misleading_content_type_is_rejected():
    assert upload(media="image/png").status_code == 415


def test_non_utf8_file_is_rejected():
    assert upload(b"\xff").status_code == 422


def test_traversal_filename_is_rejected():
    assert upload(filename="..\\outside.txt").status_code == 400


def test_absolute_filename_is_rejected():
    assert upload(filename="C:\\temp\\notes.txt").status_code == 400


def test_non_txt_filename_is_rejected():
    assert upload(filename="notes.exe").status_code == 400


def test_long_filename_is_rejected():
    assert upload(filename="x" * 100 + ".txt").status_code == 400


def test_file_content_is_not_echoed_back():
    assert "Cells carry energy" not in upload().text


def test_controlled_failure_becomes_failed_state():
    item = create(
        {
            "subject": "demo",
            "notes": "[[WEEK31_CONTROLLED_FAILURE]]",
        }
    ).json()
    state = client.get(item["status_url"]).json()
    assert state["state"] == "failed"


def test_background_error_is_not_leaked_to_client():
    item = create(
        {
            "subject": "demo",
            "notes": "[[WEEK31_CONTROLLED_FAILURE]]",
        }
    ).json()
    text = client.get(item["status_url"]).text
    assert "RuntimeError" not in text


def test_job_does_not_retain_raw_notes_in_public_status():
    item = create(
        {
            "subject": "demo",
            "notes": "my private synthetic note",
        }
    ).json()
    status = client.get(item["status_url"]).json()
    assert "notes" not in status


def test_keywords_are_ranked_by_count():
    item = create(
        {
            "subject": "demo",
            "notes": "memory memory memory CPU",
        }
    ).json()
    result = client.get(item["status_url"]).json()
    assert result["result"]["suggested_keywords"][0] == "memory"


def test_job_completes_with_nonempty_result():
    item = create().json()
    state = client.get(item["status_url"]).json()
    assert state["state"] == "completed"
    assert state["result"]["character_count"] > 0


def test_worker_busy_limit_rejects_extra_job_without_creating_record():
    with product.insight_records_lock:
        product.pending_insight_count = product.MAX_PENDING_JOBS
        before = len(product.insight_records)

    response = create(
        {"subject": "capacity", "notes": "one synthetic note"}
    )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "worker_busy"
    assert len(product.insight_records) == before


def test_pending_capacity_is_released_after_failure():
    item = create(
        {
            "subject": "demo",
            "notes": "[[WEEK31_CONTROLLED_FAILURE]]",
        }
    ).json()
    state = client.get(item["status_url"]).json()

    assert state["state"] == "failed"
    assert product.pending_insight_count == 0


def test_rejected_upload_creates_no_job():
    before = len(product.insight_records)
    response = upload(b"")

    assert response.status_code == 422
    assert len(product.insight_records) == before


def test_unknown_insight_error_includes_request_id():
    response = client.get("/api/v1/insights/missing")

    assert response.status_code == 404
    assert response.json()["request_id"]


def test_nul_file_is_rejected():
    assert upload(b"ok\x00text").status_code == 422


def test_structured_logs_correlate_jobs_without_note_content(caplog):
    caplog.set_level("INFO")
    item = create(
        {
            "subject": "log demo",
            "notes": "private synthetic note phrase",
        }
    ).json()

    client.get(item["status_url"])
    combined = caplog.text

    assert item["insight_id"] in combined
    assert "private synthetic note phrase" not in combined
