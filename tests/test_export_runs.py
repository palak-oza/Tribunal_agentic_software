"""S9, S10: every run is written into the audit trail, and no key ever is."""
import json

import pytest

from app.export_runs import export
from app.storage import Store


def finished(store, version, status, result):
    rid = store.create("sheet", version)
    store.finish(rid, status, result.get("model", "m"), result)
    return rid


def test_every_run_gets_a_log_row_and_a_json_file(tmp_path):
    store = Store(":memory:")
    ok = finished(store, 1, "complete", {
        "models": {p: "m/one" for p in ("jon_snow", "judge_a")}, "seconds": 12.7, "usage": {"total_tokens": 19230},
        "verdicts": {"judge_a": {"verdict": "NOT JUSTIFIED"}, "judge_b": {"verdict": "JUSTIFIED", "copy_warning": "x"}}})
    bad = finished(store, 2, "failed", {
        "seconds": 100.9, "verdicts": None,
        "failure": {"stage": "advocates", "agent": "Jon Snow", "reason": "The model returned an empty answer"}})
    running = store.create("sheet", 1)  # still running: not exported
    assert export(store, tmp_path) == 2
    log = (tmp_path / "runs-log.md").read_text(encoding="utf-8")
    assert "2 runs: 1 complete, 1 failed." in log
    ok_row = next(l for l in log.splitlines() if l.startswith(f"| [{ok}]"))
    assert "Judge A: NOT JUSTIFIED; Judge B: JUSTIFIED" in ok_row and "copy warning: Judge B" in ok_row
    assert "| m/one |" in ok_row and "19230" in ok_row
    bad_row = next(l for l in log.splitlines() if l.startswith(f"| [{bad}]"))
    assert "advocates · Jon Snow: The model returned an empty answer" in bad_row and "| 2 | failed |" in bad_row
    assert json.loads((tmp_path / f"run-{bad}.json").read_text(encoding="utf-8"))["id"] == bad
    assert not (tmp_path / f"run-{running}.json").exists()
    for word in ("majority", "consensus", "combined verdict", "tally"):
        assert word not in log.lower()


def test_export_refuses_when_a_record_holds_a_key(tmp_path):
    store = Store(":memory:")
    finished(store, 1, "failed", {"failure": {"stage": "setup", "agent": "-", "reason": "sk-or-v1-abcdef1234567890"}})
    with pytest.raises(SystemExit, match="looks like an API key"):
        export(store, tmp_path)
    assert list(tmp_path.iterdir()) == []
