"""
End-to-end route checks through the Flask test client.

Covers the three ways a user arrives with data (fresh workspace, built-in demo,
uploaded file) and guards the cross-page consistency the product depends on:
every screen must show the same diagnosis for the same company.
"""
import glob
import html
import io
import os
import re

import pytest

from app import app, SCENARIOS
from database import get_investigation
from demo_data import DEMO_PARSED_FILE

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SAMPLES = sorted(
    p for p in glob.glob(os.path.join(ROOT, "sample_datasets", "*"))
    if p.endswith((".csv", ".xlsx"))
)

PAGES = [
    "/", "/workspace", "/dashboard", "/intake", "/investigate", "/diagnosis",
    "/priority", "/monday", "/report", "/settings", "/predict", "/competitor",
    "/bi", "/simulate", "/decision", "/risk", "/history", "/followup",
]

# Text that means a template rendered a missing value instead of real content.
LEAKS = re.compile(r"\bNone\b(?! \(I will)|\bnan\b|\bundefined\b|N/A/period|\{\{|\{%")


def visible_text(body: str) -> str:
    body = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", body)
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


@pytest.fixture
def client(tmp_path):
    app.config.update(TESTING=True, UPLOAD_FOLDER=str(tmp_path))
    with app.test_client() as c:
        yield c


def assert_pages_render(client):
    for url in PAGES:
        resp = client.get(url, follow_redirects=True)
        assert resp.status_code == 200, f"{url} returned {resp.status_code}"
        leak = LEAKS.search(visible_text(resp.get_data(as_text=True)))
        assert leak is None, f"{url} renders placeholder text {leak.group(0)!r}"


def company_id(client):
    with client.session_transaction() as s:
        return s["current_company_id"]


def test_fresh_workspace_pages_render(client):
    assert_pages_render(client)


def test_demo_pages_render(client):
    assert client.get("/demo").status_code == 302
    assert_pages_render(client)


@pytest.mark.parametrize("path", SAMPLES, ids=os.path.basename)
def test_uploaded_dataset_pages_render(client, path):
    client.post("/workspace/save", data={"company_name": "Upload Co", "industry": "Retail"})
    with open(path, "rb") as f:
        resp = client.post(
            "/intake",
            data={"business_name": "Upload Co", "company_file": (io.BytesIO(f.read()), os.path.basename(path))},
            content_type="multipart/form-data",
        )
    assert resp.status_code == 302
    assert_pages_render(client)


def test_demo_summary_matches_its_monthly_series():
    m, s = DEMO_PARSED_FILE["metrics"], DEMO_PARSED_FILE["summary"]
    rev = s["sales"]["Revenue (₹)"]
    assert rev["total"] == sum(m["revenue"])
    assert rev["max"] == max(m["revenue"])
    assert s["expenses"]["Total Expenses (₹)"]["max"] == max(m["expenses"])


def test_investigation_and_diagnosis_agree(client):
    """The investigate page, diagnosis page and markdown export share one score set."""
    client.get("/demo")
    client.get("/investigate")
    inv_scores = {
        area: data["priority_score"]
        for area, data in get_investigation(company_id(client))["diagnosis"]["scores"].items()
    }
    ctx = client.get("/api/business_context").get_json()["context"]
    canon_scores = {
        area: data["priority_score"] for area, data in ctx["rctmd_diagnosis"]["scores"].items()
    }
    assert inv_scores == canon_scores

    md = client.get("/export/markdown").get_data(as_text=True)
    top = ctx["rctmd_diagnosis"]["top_area"]
    assert f"**Primary Bottleneck:** {top}" in md
    assert f"{canon_scores[top]}/20" in md


def test_action_plan_items_are_specific(client):
    """Each action carries its own reason instead of one shared placeholder."""
    client.get("/demo")
    plan = client.get("/api/business_context").get_json()["context"]["action_plans"]
    items = plan["monday_plan"] + plan["weekly_plan"] + plan["quarterly_plan"]
    reasons = [i["reason"] for i in items]
    assert len(set(reasons)) == len(reasons)


def test_decision_has_impact_risk_and_evidence(client):
    client.get("/demo")
    decision = client.get("/api/business_context").get_json()["context"]["decisions"]
    assert decision["expected_impact"]
    assert decision["main_risk"]
    assert decision["evidence"]


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_every_simulation_scenario_runs(client, scenario):
    client.get("/demo")
    assert client.post("/simulate", data={"scenario_key": scenario}).status_code == 200
    resp = client.post("/api/investigate/simulate", json={"scenario": scenario})
    assert resp.status_code == 200
    assert not resp.get_json().get("error")
