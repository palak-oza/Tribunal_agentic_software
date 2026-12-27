"""S12: the two versions' model set-up (models.json)."""
import httpx
import pytest

from app.check_models import MODELS_URL, check
from app.versions import VersionError, assignment, load_models

IDS = ["jon_snow", "tyrion_lannister", "daenerys_targaryen", "grey_worm", "judge_a", "judge_b", "judge_c"]


def config(**v2_changes):
    v2 = {pid: f"m/{pid}" for pid in IDS}
    v2.update(v2_changes)
    return {"version_1": {"model": "m/one"}, "version_2": v2}


def test_repository_models_json_meets_both_rules(panel, monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    repo = load_models()
    v1 = assignment(panel, 1, repo)
    v2 = assignment(panel, 2, repo)
    assert len(v1) == 7 and len(set(v1.values())) == 1
    assert len(v2) == 7 and len(set(v2.values())) == 7


def test_version_1_uses_one_model_and_env_can_replace_it(panel, monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    assert set(assignment(panel, 1, config()).values()) == {"m/one"}
    monkeypatch.setenv("TRIBUNAL_MODEL", "m/env")
    assert set(assignment(panel, 1, config()).values()) == {"m/env"}


def test_env_does_not_change_version_2(panel, monkeypatch):
    monkeypatch.setenv("TRIBUNAL_MODEL", "m/env")
    assert assignment(panel, 2, config()) == {pid: f"m/{pid}" for pid in IDS}


def test_version_2_refuses_a_repeated_model(panel):
    with pytest.raises(VersionError, match="7 different models"):
        assignment(panel, 2, config(judge_c="m/judge_a"))


def test_version_2_refuses_a_missing_participant(panel):
    cfg = config()
    del cfg["version_2"]["grey_worm"]
    cfg["version_2"]["judge_b"] = " "
    with pytest.raises(VersionError, match="grey_worm, judge_b"):
        assignment(panel, 2, cfg)


def test_version_1_needs_a_model(panel, monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    with pytest.raises(VersionError, match="Version 1 has no model"):
        assignment(panel, 1, {"version_1": {}, "version_2": config()["version_2"]})


@pytest.mark.parametrize("version", [0, 3, "2"])
def test_unknown_version_is_refused(panel, version):
    with pytest.raises(VersionError, match="versions 1 and 2"):
        assignment(panel, version, config())


# ---- python -m app.check_models, against a mock of OpenRouter's public model list

def transport(ids, status=200, paid=()):
    def handler(request):
        assert str(request.url) == MODELS_URL
        data = [{"id": i, "pricing": {"prompt": "0.0000002" if i in paid else "0",
                                       "completion": "0.0000004" if i in paid else "0"}} for i in ids]
        return httpx.Response(status, json={"data": data})
    return httpx.MockTransport(handler)


def test_check_models_all_found(monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    cfg = config()
    ok, lines = check(cfg, transport(["m/one", *[f"m/{p}" for p in IDS]]))
    assert ok and sum("FOUND" in l and l.rstrip().endswith("FREE") for l in lines) == 14


def test_check_models_reports_a_missing_id(monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    ok, lines = check(config(), transport(["m/one", *[f"m/{p}" for p in IDS if p != "judge_b"]]))
    assert not ok
    assert [l for l in lines if "MISSING" in l] == [next(l for l in lines if "m/judge_b" in l)]


def test_check_models_reports_a_broken_version_and_a_failed_list(monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    ok, lines = check(config(judge_c="m/judge_a"), transport(["m/one"]))
    assert not ok and any("BROKEN" in l for l in lines)
    ok, lines = check(config(), transport([], status=503))
    assert not ok and "Could not read" in lines[0]


def test_check_models_fails_on_a_paid_model(monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    ok, lines = check(config(), transport(["m/one", *[f"m/{p}" for p in IDS]], paid={"m/judge_c"}))
    assert not ok
    assert [l for l in lines if l.rstrip().endswith("PAID")] == [next(l for l in lines if "m/judge_c" in l)]


def test_repository_models_are_all_marked_free(panel, monkeypatch):
    """The committed models.json uses only OpenRouter :free ids (Palak: no cost)."""
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    repo = load_models()
    for version in (1, 2):
        assert all(m.endswith(":free") for m in assignment(panel, version, repo).values())
