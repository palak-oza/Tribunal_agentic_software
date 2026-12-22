"""S1, S7, S8, S9, S10 through the HTTP API, with the scripted fake client."""
import json
import os
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import judge_json
from tests.fakes import FakeClient, timeout

FAKE_KEY = "sk-or-v1-THIS-IS-A-TEST-KEY-0000"


def make(script=None, tmp_path=None):
    fake = FakeClient(script)
    app = create_app(client_factory=lambda: fake, db_path=":memory:")
    return TestClient(app), fake


def submit(client, sheet):
    return client.post("/api/runs", json={"charge_sheet": sheet})


def test_case_endpoint_gives_default_sheet_and_panel():
    c, _ = make()
    body = c.get("/api/case").json()
    assert body["case_id"] == "TRB-JS-001"
    assert "## Agreed factual record" in body["charge_sheet"]
    assert len(body["advocates"]) == 4 and len(body["judges"]) == 3


def test_invalid_charge_sheet_is_refused_before_any_model_call():
    c, fake = make()
    res = submit(c, "## Case ID\nTRB-JS-001\n")
    assert res.status_code == 422
    errors = res.json()["errors"]
    assert "Missing or empty field: Defendant" in errors
    assert "Missing or empty field: Agreed factual record" in errors
    assert fake.sent == []


def test_complete_run_returns_3_separate_verdicts_and_4_arguments():
    c, _ = make()
    sheet = c.get("/api/case").json()["charge_sheet"]
    res = submit(c, sheet)
    assert res.status_code == 202
    run = c.get(f"/api/runs/{res.json()['id']}").json()
    assert run["status"] == "complete"
    assert set(run["verdicts"]) == {"judge_a", "judge_b", "judge_c"}
    assert len(run["arguments"]) == 4
    text = json.dumps(run).lower()
    for forbidden in ("majority", "consensus", "combined", "overall", "score", "tally"):
        assert forbidden not in text


def test_failed_run_shows_failure_and_no_verdicts():
    bad = judge_json("Judge A", verdict="UNSURE")
    c, _ = make({"Judge A": [bad, bad]})
    sheet = c.get("/api/case").json()["charge_sheet"]
    run = c.get(f"/api/runs/{submit(c, sheet).json()['id']}").json()
    assert run["status"] == "failed"
    assert run["verdicts"] is None and run["arguments"] is None
    assert run["failure"]["agent"] == "Judge A" and run["failure"]["stage"] == "judges"


def test_advocate_timeout_is_reported_in_plain_words():
    c, _ = make({"Tyrion Lannister": [timeout()]})
    sheet = c.get("/api/case").json()["charge_sheet"]
    run = c.get(f"/api/runs/{submit(c, sheet).json()['id']}").json()
    assert run["status"] == "failed"
    assert run["failure"]["reason"] == "The model did not answer within 90 seconds"


def test_full_record_keeps_every_prompt_and_raw_response():
    c, fake = make()
    sheet = c.get("/api/case").json()["charge_sheet"]
    run_id = submit(c, sheet).json()["id"]
    rec = c.get(f"/api/runs/{run_id}/record").json()
    assert rec["charge_sheet"] == sheet
    calls = rec["result"]["calls"]
    assert len(calls) == 7
    for call in calls:
        assert call["system"] and call["user"] and call["attempts"][0]["raw"]
    assert rec["model"] == "fake/scripted"


def test_unknown_run_is_404():
    c, _ = make()
    assert c.get("/api/runs/nope").status_code == 404


def test_missing_key_fails_the_run_visibly(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    from app.llm import OpenRouterClient
    app = create_app(client_factory=lambda: OpenRouterClient(api_key="", model="x"), db_path=":memory:")
    c = TestClient(app)
    sheet = c.get("/api/case").json()["charge_sheet"]
    run = c.get(f"/api/runs/{submit(c, sheet).json()['id']}").json()
    assert run["status"] == "failed" and run["verdicts"] is None
    assert "OPENROUTER_API_KEY" in run["failure"]["reason"]


def test_key_never_appears_in_responses_or_records(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", FAKE_KEY)
    c, _ = make()
    sheet = c.get("/api/case").json()["charge_sheet"]
    run_id = submit(c, sheet).json()["id"]
    for path in (f"/api/runs/{run_id}", f"/api/runs/{run_id}/record", "/api/case"):
        assert FAKE_KEY not in c.get(path).text


def test_no_key_is_committed_to_the_repository():
    root = Path(__file__).resolve().parent.parent
    out = subprocess.run(["git", "grep", "-nE", r"sk-or-v1-[A-Za-z0-9]{20,}"], cwd=root,
                         capture_output=True, text=True)
    hits = [l for l in out.stdout.splitlines() if "TEST-KEY" not in l]
    assert hits == []


def test_interface_page_is_served_and_has_no_combined_verdict():
    c, _ = make()
    html = c.get("/").text + c.get("/static/app.js").text
    assert "Convene the tribunal" in html
    assert "The judgment is yours" in html
    for forbidden in ("majority", "consensus", "tally", "2 of 3"):
        assert forbidden not in html.lower()


def test_health_check_and_usage_in_protocol():
    c, _ = make()
    assert c.get("/healthz").json() == {"status": "ok"}
    sheet = c.get("/api/case").json()["charge_sheet"]
    run = c.get(f"/api/runs/{submit(c, sheet).json()['id']}").json()
    assert run["usage"]["total_tokens"] == 7 * 150
