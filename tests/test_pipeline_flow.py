# Pipeline-level tests with a fake model and fake search (no Ollama, no ChromaDB index needed).
import requests

from backend.app import pipeline

PASSAGES = [{"sid": "S1", "text": "Adults need 7 to 9 hours of sleep.", "org": "CSEP", "title": "24h",
             "url": "https://csepguidelines.ca", "doc_id": "physical_activity_csep"}]


def fake(monkeypatch, passages=PASSAGES, reply="Adults need 7 to 9 hours [S1]."):
    seen = {}

    def model(system, user, model_name=None):
        seen["prompt"] = user
        return reply

    monkeypatch.setattr(pipeline, "retrieve", lambda q: passages)
    monkeypatch.setattr(pipeline, "ask_model", model)
    return seen


def test_answer_has_sources_disclaimer_and_no_tags(monkeypatch):
    fake(monkeypatch)
    r = pipeline.answer_question("How much sleep?")
    assert r["outcome"] == "answered" and r["sources"][0]["doc_id"] == "physical_activity_csep"
    assert "[S1]" not in r["answer"] and pipeline.DISCLAIMER in r["answer"]


def test_grouped_tags_are_cleaned_from_the_answer(monkeypatch):
    fake(monkeypatch, reply="Adults need 7 to 9 hours [S1, S1].")
    assert "[S1" not in pipeline.answer_question("How much sleep?")["answer"]


def test_model_gets_habit_notes_not_the_raw_profile(monkeypatch):
    seen = fake(monkeypatch)
    pipeline.answer_question("Am I sleeping enough?", {"age": 41, "sleep_hours": 6.25})
    assert "6.25" in seen["prompt"] and "sleep_hours" not in seen["prompt"]


def test_uncited_answer_is_declined(monkeypatch):
    fake(monkeypatch, reply="Adults need 7 to 9 hours.")
    assert pipeline.answer_question("How much sleep?")["outcome"] == "declined_uncited"


def test_redirect_never_calls_the_model(monkeypatch):
    seen = fake(monkeypatch)
    assert pipeline.answer_question("What dose of ibuprofen should I take?")["outcome"] == "redirected"
    assert "prompt" not in seen


def test_empty_profile_still_gives_rule_rows(monkeypatch):
    fake(monkeypatch)
    rows = pipeline.answer_question("How much sleep?", {})["comparison"]
    assert {r["topic"]: r["status"] for r in rows} == {"sleep": "unknown", "activity": "unknown"}


def test_model_offline_gives_a_friendly_error(monkeypatch):
    fake(monkeypatch)

    def boom(*a, **k):
        raise requests.ConnectionError()

    monkeypatch.setattr(pipeline, "ask_model", boom)
    r = pipeline.answer_question("How much sleep?")
    assert r["outcome"] == "error" and "Ollama" in r["answer"]


def test_missing_tag_is_retried_once_and_then_answered(monkeypatch):
    replies = iter(["Adults need 7 to 9 hours.", "Adults need 7 to 9 hours [S1]."])
    monkeypatch.setattr(pipeline, "retrieve", lambda q: PASSAGES)
    monkeypatch.setattr(pipeline, "ask_model", lambda system, user, model_name=None: next(replies))
    r = pipeline.answer_question("How much sleep?")
    assert r["outcome"] == "answered" and r["sources"][0]["doc_id"] == "physical_activity_csep"


def test_retry_happens_only_once(monkeypatch):
    calls = []
    monkeypatch.setattr(pipeline, "retrieve", lambda q: PASSAGES)
    monkeypatch.setattr(pipeline, "ask_model", lambda system, user, model_name=None: calls.append(1) or "No tag here.")
    assert pipeline.answer_question("How much sleep?")["outcome"] == "declined_uncited"
    assert len(calls) == 2


def test_refusal_only_answer_with_tag_is_declined(monkeypatch):
    fake(monkeypatch, reply="I cannot answer that question [S1].")
    assert pipeline.answer_question("How much sleep does a newborn need?")["outcome"] == "declined_refusal"


def test_no_rag_baseline_uses_its_own_prompt(monkeypatch):
    seen = {}
    monkeypatch.setattr(pipeline, "ask_model", lambda system, user, m=None: seen.update(system=system) or "Adults need 7 to 9 hours.")
    r = pipeline.answer_question("How much sleep?", use_rag=False)
    assert r["outcome"] == "answered" and "ONLY the numbered passages" not in seen["system"]


def test_timeout_is_reported_as_timeout(monkeypatch):
    fake(monkeypatch)
    def slow(*a, **k):
        raise requests.Timeout()
    monkeypatch.setattr(pipeline, "ask_model", slow)
    r = pipeline.answer_question("How much sleep?")
    assert r["outcome"] == "error" and "too long" in r["answer"]
