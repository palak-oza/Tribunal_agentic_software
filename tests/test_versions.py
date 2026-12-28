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


def test_check_models_shows_the_price_of_a_paid_model(monkeypatch):
    """Since turn 14 a paid model is allowed: it is shown with its price, and only a missing model fails."""
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    ok, lines = check(config(), transport(["m/one", *[f"m/{p}" for p in IDS]], paid={"m/judge_c"}))
    assert ok
    line = next(l for l in lines if "m/judge_c" in l)
    assert "FOUND" in line and "$0.20 in / $0.40 out per 1M" in line


def test_repository_models_follow_both_versions_rules(panel, monkeypatch):
    """Version 1: one model for all 7. Version 2: 7 different models, here from 7 different companies."""
    monkeypatch.delenv("TRIBUNAL_MODEL", raising=False)
    repo = load_models()
    assert len(set(assignment(panel, 1, repo).values())) == 1
    v2 = assignment(panel, 2, repo).values()
    assert len(set(v2)) == 7
    assert len({m.split("/")[0] for m in v2}) == 7


def test_free_list_marks_thinking_models():
    from app.check_models import free_models
    data = {"data": [
        {"id": "a/normal:free", "pricing": {"prompt": "0", "completion": "0"}, "supported_parameters": ["temperature"]},
        {"id": "b/thinker:free", "pricing": {"prompt": "0", "completion": "0"}, "supported_parameters": ["reasoning"]},
        {"id": "c/paid", "pricing": {"prompt": "0.1", "completion": "0.2"}, "supported_parameters": []},
        {"id": "d/image:free", "pricing": {"prompt": "0", "completion": "0"},
         "architecture": {"output_modalities": ["image"]}},
    ]}
    rows = free_models(httpx.MockTransport(lambda r: httpx.Response(200, json=data)))
    assert rows == [("a/normal:free", False), ("b/thinker:free", True)]


def test_settings_check_flags_a_stale_env():
    from app.check_models import check_settings
    ok, lines = check_settings({"OPENROUTER_API_KEY": "k", "TRIBUNAL_MAX_TOKENS": "1500", "TRIBUNAL_TIMEOUT": "90",
                                "TRIBUNAL_MODEL": "openai/gpt-4o-mini"})
    assert not ok
    problems = [l for l in lines if "PROBLEM" in l]
    assert len(problems) == 3
    assert any("TRIBUNAL_MAX_TOKENS=1500" in l for l in problems)
    assert any("TRIBUNAL_MODEL" in l for l in problems)


def test_settings_check_passes_good_and_default_values():
    from app.check_models import check_settings
    assert check_settings({"OPENROUTER_API_KEY": "k"})[0]
    assert check_settings({"OPENROUTER_API_KEY": "k", "TRIBUNAL_MAX_TOKENS": "16000", "TRIBUNAL_TIMEOUT": "180",
                           "TRIBUNAL_REASONING": "default"})[0]
    assert not check_settings({"OPENROUTER_API_KEY": "k", "TRIBUNAL_REASONING": "low"})[0]
    assert not check_settings({})[0]  # no key
