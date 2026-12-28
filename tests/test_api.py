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


TEST_MODELS = {
    "version_1": {"model": "fake/one"},
    "version_2": {pid: f"fake/{pid}" for pid in
                  ("jon_snow", "tyrion_lannister", "daenerys_targaryen", "grey_worm", "judge_a", "judge_b", "judge_c")},
}


def make(script=None, config=None):
    """App with scripted fake models: one fake client per model id, as the real app makes."""
    fakes: dict[str, FakeClient] = {}

    def factory(model):
        if model not in fakes:
            fakes[model] = FakeClient(script)
            fakes[model].model = model
        return fakes[model]

    app = create_app(client_factory=factory, db_path=":memory:", models_config=config or TEST_MODELS)
    return TestClient(app), fakes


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
    assert fake == {}  # no model client was even created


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
    assert rec["model"] == "fake/one"


def test_unknown_run_is_404():
    c, _ = make()
    assert c.get("/api/runs/nope").status_code == 404


def test_missing_key_fails_the_run_visibly(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    from app.llm import OpenRouterClient
    app = create_app(client_factory=lambda m: OpenRouterClient(api_key="", model=m), db_path=":memory:",
                     models_config=TEST_MODELS)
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


# ---- S12: two versions in the same app (turn 7)

def run_version(c, version):
    sheet = c.get("/api/case").json()["charge_sheet"]
    res = c.post("/api/runs", json={"charge_sheet": sheet, "version": version})
    assert res.status_code == 202 and res.json()["version"] == version
    return c.get(f"/api/runs/{res.json()['id']}").json()


def test_version_1_is_the_default_and_uses_one_model_for_all_7():
    c, fakes = make()
    sheet = c.get("/api/case").json()["charge_sheet"]
    run = c.get(f"/api/runs/{submit(c, sheet).json()['id']}").json()
    assert run["status"] == "complete" and run["version"] == 1
    assert set(run["models"].values()) == {"fake/one"} and len(run["models"]) == 7
    assert list(fakes) == ["fake/one"] and len(fakes["fake/one"].sent) == 7


def test_version_2_gives_each_participant_its_own_model():
    c, fakes = make()
    run = run_version(c, 2)
    assert run["status"] == "complete" and run["version"] == 2
    assert run["models"] == TEST_MODELS["version_2"]
    assert run["model"] == "7 models"
    assert len(fakes) == 7
    for pid, model in TEST_MODELS["version_2"].items():
        sent = fakes[model].sent
        assert len(sent) == 1  # this model played exactly one participant
    assert set(run["verdicts"]) == {"judge_a", "judge_b", "judge_c"}


def test_both_versions_return_the_same_shape():
    c, _ = make()
    one, two = run_version(c, 1), run_version(c, 2)
    assert set(one) == set(two)
    assert set(one["verdicts"]) == set(two["verdicts"]) and set(one["arguments"]) == set(two["arguments"])
    for jid in one["verdicts"]:
        assert set(one["verdicts"][jid]) == set(two["verdicts"][jid])


def test_unknown_version_is_refused_before_any_model_call():
    c, fakes = make()
    sheet = c.get("/api/case").json()["charge_sheet"]
    res = c.post("/api/runs", json={"charge_sheet": sheet, "version": 3})
    assert res.status_code == 422 and "versions 1 and 2" in res.json()["errors"][0]
    assert fakes == {}


def test_version_2_with_a_repeated_model_is_refused():
    bad = {"version_1": {"model": "fake/one"}, "version_2": dict(TEST_MODELS["version_2"], judge_c="fake/judge_a")}
    c, fakes = make(config=bad)
    case = c.get("/api/case").json()
    v2 = next(v for v in case["versions"] if v["version"] == 2)
    assert v2["models"] is None and "7 different models" in v2["error"]
    sheet = case["charge_sheet"]
    res = c.post("/api/runs", json={"charge_sheet": sheet, "version": 2})
    assert res.status_code == 422 and fakes == {}
    assert run_version(c, 1)["status"] == "complete"  # version 1 still works


def test_case_lists_both_versions_and_their_models():
    c, _ = make()
    versions = c.get("/api/case").json()["versions"]
    assert [v["version"] for v in versions] == [1, 2]
    assert set(versions[0]["models"].values()) == {"fake/one"}
    assert len(set(versions[1]["models"].values())) == 7


def test_run_list_shows_version_and_each_judges_own_verdict():
    c, _ = make()
    run_version(c, 1)
    run_version(c, 2)
    runs = c.get("/api/runs").json()
    assert [r["version"] for r in runs] == [2, 1]
    assert set(runs[0]["verdicts"]) == {"Judge A", "Judge B", "Judge C"}
    text = json.dumps(runs).lower()
    for forbidden in ("majority", "consensus", "combined", "overall", "tally"):
        assert forbidden not in text


def test_old_database_without_version_column_is_upgraded(tmp_path):
    import sqlite3
    from app.storage import Store
    db = tmp_path / "old.sqlite3"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE runs (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, status TEXT NOT NULL, "
                "stage TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0, "
                "charge_sheet TEXT NOT NULL, model TEXT, result_json TEXT)")
    con.execute("INSERT INTO runs (id, created_at, status, stage, charge_sheet) VALUES ('old1', '2026-12-23', 'complete', 'done', 'x')")
    con.commit()
    con.close()
    store = Store(db)
    assert store.get("old1")["version"] == 1
    new_id = store.create("y", 2)
    assert store.get(new_id)["version"] == 2


def test_interface_offers_both_versions_and_shows_who_played_whom():
    c, _ = make()
    page = c.get("/").text + c.get("/static/app.js").text
    assert 'name = "version"' in page or "name=\"version\"" in page or 'input.name = "version"' in page
    assert "played by" in page and "version: chosenVersion()" in page


def test_copy_warning_reaches_the_page():
    c, _ = make()
    js = c.get("/static/app.js").text
    assert "v.copy_warning" in js and "copy-warning" in js


def test_courtroom_scene_is_served():
    c, _ = make()
    html = c.get("/").text
    assert 'id="court"' in html and "/static/court.js" in html and 'id="record"' in html and 'id="past-runs"' in html
    court = c.get("/static/court.js").text
    assert "window.Court" in court and "speak" in court and "gavel" in court
    js = c.get("/static/app.js").text
    assert "Court.build" in js and "Court.speak" in js and "/record" in js
    for forbidden in ("majority", "consensus", "tally", "2 of 3"):
        assert forbidden not in (html + court + js).lower()


def test_hosting_files_are_present_and_keep_the_key_out():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    docker = (root / "Dockerfile").read_text(encoding="utf-8")
    assert "${PORT}" in docker and "OPENROUTER_API_KEY=" not in docker and "TRIBUNAL_DB=/tmp" in docker
    assert ".env" in (root / ".dockerignore").read_text(encoding="utf-8").split()
    assert "--port $PORT" in (root / "Procfile").read_text(encoding="utf-8")
    assert "sdk: docker" in (root / "deploy" / "huggingface-space-README.md").read_text(encoding="utf-8")


def test_page_and_scripts_are_never_served_stale():
    c, _ = make()
    for path in ("/", "/static/app.js", "/static/court.js", "/static/style.css"):
        assert c.get(path).headers.get("cache-control") == "no-cache", path
