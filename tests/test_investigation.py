"""
The founder interview, answer-driven scoring, history/compare, uploads and chat.
"""
import io

import pytest

from app import app
from database import get_investigation, save_company, update_company, get_company
from engine.investigation import (
    MAX_QUESTIONS, answer_severity, apply_answers, dimension_for, next_step,
)


@pytest.fixture
def client(tmp_path):
    app.config.update(TESTING=True, UPLOAD_FOLDER=str(tmp_path))
    with app.test_client() as c:
        yield c


def context(client):
    return client.get("/api/business_context").get_json()["context"]


def company_id(client):
    with client.session_transaction() as s:
        return s["current_company_id"]


def upload(client, csv_text, name="data.csv"):
    client.post("/workspace/save", data={"company_name": "Test Co", "industry": "Retail"})
    return client.post(
        "/intake",
        data={"business_name": "Test Co", "company_file": (io.BytesIO(csv_text.encode()), name)},
        content_type="multipart/form-data",
    )


GROWING = "Month,Revenue,Operating Costs,Customers\nJan,100,60,10\nFeb,120,62,12\nMar,150,63,15\nApr,180,65,18\n"
DECLINING = "Month,Revenue,Operating Costs,Customers\nJan,180,60,18\nFeb,150,62,15\nMar,120,63,12\nApr,100,65,10\n"


# ── question selection ──────────────────────────────────────────────────────

def test_interview_asks_three_distinct_questions_then_finishes(client):
    upload(client, DECLINING)
    seen = set()
    for n in range(MAX_QUESTIONS):
        step = client.get("/investigate")  # first question is created on page load
        q = get_investigation(company_id(client))["questions"][-1]["next_question"]
        assert q["qid"] not in seen
        seen.add(q["qid"])
        assert q["question"] and q["dimension"]
        resp = client.post("/api/investigate/answer", json={"answer": "Some answer"})
        assert resp.status_code == 200
    assert resp.get_json()["phase"] == "root_cause"
    assert len(seen) == MAX_QUESTIONS


def test_questions_do_not_assume_a_problem_that_isnt_there(client):
    """Growing revenue must never be asked 'how long has revenue been declining?'."""
    upload(client, GROWING)
    ctx = context(client)
    asked = []
    answers = []
    for _ in range(MAX_QUESTIONS):
        step = next_step(ctx, answers)
        q = step["next_question"]
        asked.append(q["qid"])
        answers.append({"q": q["question"], "a": "ok", "qid": q["qid"], "dimension": q["dimension"]})
    assert "q_rev_duration" not in asked and "q_rev_segments" not in asked


def test_answering_when_complete_is_rejected(client):
    client.get("/demo")
    resp = client.post("/api/investigate/answer", json={"answer": "late"})
    assert resp.status_code == 409


def test_empty_answer_is_rejected(client):
    upload(client, DECLINING)
    client.get("/investigate")
    assert client.post("/api/investigate/answer", json={"answer": "   "}).status_code == 400
    assert client.post("/api/investigate/answer", data="x").status_code == 400


def test_answer_with_apostrophe_is_stored_verbatim(client):
    """Regression: option text with quotes used to break the inline onclick handler."""
    upload(client, DECLINING)
    client.get("/investigate")
    text = "No - we couldn't raise prices"
    client.post("/api/investigate/answer", json={"answer": text})
    assert get_investigation(company_id(client))["answers"][0]["a"] == text


# ── answers change the diagnosis ────────────────────────────────────────────

def scores(client):
    return {a: d["priority_score"] for a, d in context(client)["rctmd_diagnosis"]["scores"].items()}


def test_worrying_answer_raises_and_reassuring_answer_lowers_the_dimension(client):
    upload(client, DECLINING)
    client.get("/investigate")
    q = get_investigation(company_id(client))["questions"][0]["next_question"]
    dim = q["dimension"]
    base = scores(client)[dim]

    client.post("/api/investigate/answer", json={"answer": "Customers are cancelling and we are losing our biggest accounts"})
    worse = scores(client)[dim]
    assert worse >= base  # may already sit at the PRICE ceiling

    client.post("/api/investigate/restart")
    client.get("/investigate")
    q2 = get_investigation(company_id(client))["questions"][0]["next_question"]
    assert q2["dimension"] == dim
    client.post("/api/investigate/answer", json={"answer": "Everything is stable and healthy, no issue"})
    better = scores(client)[dim]
    assert better < worse


def test_scores_always_follow_the_price_formula(client):
    client.get("/demo")
    for dim, s in context(client)["rctmd_diagnosis"]["scores"].items():
        assert s["priority_score"] == s["P"] + s["R"] + s["I"] + s["C"] - s["E"], dim
        assert all(1 <= s[k] <= 5 for k in "PRICE"), dim


def test_unknown_answer_lowers_confidence_not_urgency():
    rctmd = {"scores": {"Cost": {"P": 3, "R": 3, "I": 3, "C": 3, "E": 2, "priority_score": 10, "confidence": 60, "evidence": []}}}
    out = apply_answers(rctmd, [{"a": "I don't know", "dimension": "Cost", "qid": "q_cashflow"}])
    s = out["scores"]["Cost"]
    assert (s["R"], s["I"], s["C"]) == (3, 3, 2)


def test_option_severity_maps_known_options():
    assert answer_severity("q_cashflow", "Negative \u2014 burning cash") == 1
    assert answer_severity("q_cashflow", "Positive cash flow, 6+ months runway") == -1
    assert answer_severity("q_cashflow", "not sure") is None


def test_restart_clears_answers_but_keeps_history(client):
    client.get("/demo")
    before = len(client.get("/history").get_data(as_text=True).split("<tr>"))
    assert client.post("/api/investigate/restart").status_code == 200
    assert get_investigation(company_id(client))["answers"] == []
    assert len(client.get("/history").get_data(as_text=True).split("<tr>")) == before


# ── history & compare ───────────────────────────────────────────────────────

def test_compare_works_with_two_versions_and_redirects_with_one(client):
    client.get("/demo")
    resp = client.get("/compare")
    assert resp.status_code == 302 and resp.headers["Location"].endswith("/history")

    client.post("/api/investigate/restart")
    client.get("/investigate")
    client.post("/api/investigate/answer", json={"answer": "Losing customers fast"})
    client.post("/api/investigate/answer", json={"answer": "Cash is negative and burning"})
    client.post("/api/investigate/answer", json={"answer": "We keep delaying the pricing decision"})
    page = client.get("/compare")
    assert page.status_code == 200
    text = page.get_data(as_text=True)
    assert "Version 1" in text and "Version 2" in text


def test_history_numbers_versions(client):
    client.get("/demo")
    text = client.get("/history").get_data(as_text=True)
    assert "v1" in text and "Latest" in text


# ── uploads ─────────────────────────────────────────────────────────────────

def test_unsupported_file_type_is_rejected_with_a_message(client):
    client.post("/workspace/save", data={"company_name": "Test Co"})
    resp = client.post("/intake", data={"company_file": (io.BytesIO(b"hello"), "notes.txt")},
                       content_type="multipart/form-data", follow_redirects=True)
    assert resp.status_code == 200
    assert "not supported" in resp.get_data(as_text=True)


def test_unreadable_spreadsheet_is_rejected(client):
    client.post("/workspace/save", data={"company_name": "Test Co"})
    resp = client.post("/intake", data={"company_file": (io.BytesIO(b"\x00\x01\x02"), "broken.xlsx")},
                       content_type="multipart/form-data", follow_redirects=True)
    assert "couldn" in resp.get_data(as_text=True)


def test_file_without_recognised_columns_warns(client):
    resp = upload(client, "a,b\nfoo,bar\n", "junk.csv")
    page = client.get(resp.headers["Location"], follow_redirects=True).get_data(as_text=True)
    assert "no revenue, cost or customer columns" in page


def test_oversized_upload_returns_friendly_error(client):
    app.config["MAX_CONTENT_LENGTH"] = 1024
    try:
        resp = client.post("/intake", data={"company_file": (io.BytesIO(b"x" * 5000), "big.csv")},
                           content_type="multipart/form-data", follow_redirects=True)
        assert "too large" in resp.get_data(as_text=True)
    finally:
        app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


# ── persistence ─────────────────────────────────────────────────────────────

def test_update_company_only_changes_the_fields_given(client):
    client.get("/demo")
    cid = company_id(client)
    before = get_company(cid)
    update_company(cid, {"biggest_problem": "Pricing"})
    after = get_company(cid)
    assert after["biggest_problem"] == "Pricing"
    assert after["company_name"] == before["company_name"]
    assert after["industry"] == before["industry"]
    update_company(cid, {"company_name": "   "})
    assert get_company(cid)["company_name"] == before["company_name"]


# ── chat ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("question", [
    "What is my biggest problem?", "What should I do on Monday?", "What is my biggest risk?",
])
def test_chat_answers_are_prose_never_raw_json(client, question):
    client.get("/demo")
    answer = client.post("/api/chat", json={"question": question}).get_json()["answer"]
    assert not answer.lstrip().startswith(("{", "["))
    assert len(answer) > 40


def test_chat_off_topic_gets_scoped_reply(client):
    client.get("/demo")
    answer = client.post("/api/chat", json={"question": "what is the weather"}).get_json()["answer"]
    assert "can only answer questions about" in answer


def test_monday_answer_lists_the_whole_plan(client):
    client.get("/demo")
    answer = client.post("/api/chat", json={"question": "What should I do on Monday?"}).get_json()["answer"]
    assert "1." in answer and "2." in answer


# ── pages ───────────────────────────────────────────────────────────────────

def test_flash_messages_are_rendered(client):
    client.get("/demo")
    assert "Demo workspace loaded" in client.get("/dashboard").get_data(as_text=True)


def test_unknown_page_shows_branded_404(client):
    resp = client.get("/nope")
    assert resp.status_code == 404 and "Page not found" in resp.get_data(as_text=True)
    assert client.get("/api/nope").get_json() == {"error": "Not found"}


def test_report_has_a_real_executive_summary(client):
    client.get("/demo")
    summary = context(client)["rctmd_diagnosis"]["executive_summary"]
    assert "primary bottleneck" in summary and "Verma" in summary


def test_markdown_export_is_complete(client):
    client.get("/demo")
    md = client.get("/export/markdown").get_data(as_text=True)
    for heading in ("## Executive summary", "## RCTMD diagnosis", "## Risks", "## Recommended decision", "## Action plan"):
        assert heading in md
    assert "No summary available" not in md
