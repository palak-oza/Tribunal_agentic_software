"""S2, S3, S4, S7: call order and count, prompt isolation, loud failure."""
import asyncio

import pytest

from app.workflow import run_tribunal
from tests.conftest import judge_json
from tests.fakes import FakeClient, timeout


def run(panel, client, sheet=None):
    return asyncio.run(run_tribunal(panel, sheet or panel.default_charge_sheet, client))


def first_line(text):
    return text.strip().splitlines()[0]


# ---- S2: 7 calls, advocates before judges

def test_complete_run_makes_7_calls_advocates_first(panel):
    client = FakeClient()
    result = run(panel, client)
    assert result.status == "complete"
    roles = [s["role"] for s in client.sent]
    assert roles == ["advocate"] * 4 + ["judge"] * 3
    assert len(result.arguments) == 4 and len(result.verdicts) == 3


def test_verdicts_are_kept_separate_and_not_combined(panel):
    result = run(panel, FakeClient())
    assert set(result.verdicts) == {"judge_a", "judge_b", "judge_c"}
    # the fake gives B a different verdict: both must survive untouched
    assert result.verdicts["judge_b"]["verdict"] == "NOT JUSTIFIED"
    assert result.verdicts["judge_a"]["verdict"] == "JUSTIFIED"
    d = result.to_dict()
    for forbidden in ("majority", "consensus", "combined", "score", "overall"):
        assert forbidden not in d


# ---- S3: advocate isolation

def test_each_advocate_sees_only_its_own_profile_and_the_charge_sheet(panel):
    client = FakeClient()
    run(panel, client)
    for sent in [s for s in client.sent if s["role"] == "advocate"]:
        prompt = sent["system"] + sent["user"]
        assert panel.default_charge_sheet.strip() in sent["user"]
        for adv in panel.advocates:
            heading = first_line(adv.profile)
            if adv.name == sent["name"]:
                assert adv.profile in prompt
            else:
                assert heading not in prompt
        for judge in panel.judges:
            assert first_line(judge.profile) not in prompt


# ---- S4: judge isolation

def test_each_judge_sees_all_arguments_and_no_other_judge(panel):
    client = FakeClient()
    run(panel, client)
    judge_sent = [s for s in client.sent if s["role"] == "judge"]
    assert len(judge_sent) == 3
    for sent in judge_sent:
        prompt = sent["system"] + sent["user"]
        assert panel.default_charge_sheet.strip() in sent["user"]
        assert panel.judge_format in sent["system"]
        for adv in panel.advocates:
            assert f"### {adv.name}" in sent["user"]
        for judge in panel.judges:
            if judge.name == sent["name"]:
                assert judge.profile in prompt
            else:
                assert first_line(judge.profile) not in prompt
                assert f'"judge": "{judge.name}"' not in prompt
                assert judge.lens not in prompt


def test_format_is_stated_at_head_and_foot_of_every_system_prompt(panel):
    client = FakeClient()
    run(panel, client)
    for sent in client.sent:
        lines = sent["system"].strip().splitlines()
        assert "ONE JSON object" in lines[0]
        assert "ONE JSON object" in lines[-1]


def test_every_prompt_carries_the_evidence_rules(panel):
    client = FakeClient()
    run(panel, client)
    assert all(panel.evidence_rules in s["system"] for s in client.sent)


# ---- S7: failure is shown as failure, never as a verdict

def test_malformed_judge_output_is_retried_once_then_accepted(panel):
    client = FakeClient({"Judge A": ["Verdict: JUSTIFIED", judge_json("Judge A")]})
    result = run(panel, client)
    assert result.status == "complete"
    call = next(c for c in result.calls if c.agent_name == "Judge A")
    assert len(call.attempts) == 2 and "rejected because" in call.attempts[1]["user"]
    assert len(client.sent) == 8


def test_judge_still_malformed_after_retry_fails_the_whole_run(panel):
    bad = judge_json("Judge C", verdict="PROBABLY JUSTIFIED")
    result = run(panel, FakeClient({"Judge C": [bad, bad]}))
    assert result.status == "failed"
    assert result.verdicts is None
    assert result.failure["stage"] == "judges" and result.failure["agent"] == "Judge C"
    assert "verdict" in result.failure["reason"]


def test_missing_verdict_is_never_defaulted(panel):
    import json
    obj = json.loads(judge_json("Judge B"))
    del obj["verdict"]
    raw = json.dumps(obj)
    result = run(panel, FakeClient({"Judge B": [raw, raw]}))
    assert result.status == "failed" and result.verdicts is None
    judge_b = next(c for c in result.calls if c.agent_name == "Judge B")
    assert judge_b.output is None


def test_advocate_timeout_fails_run_before_any_judge_is_called(panel):
    client = FakeClient({"Grey Worm": [timeout()]})
    result = run(panel, client)
    assert result.status == "failed" and result.verdicts is None
    assert result.failure == {"stage": "advocates", "agent": "Grey Worm",
                              "reason": "The model did not answer within 90 seconds"}
    assert all(s["role"] == "advocate" for s in client.sent)


def test_provider_error_is_not_retried_and_fails(panel):
    from app.llm import LLMError
    client = FakeClient({"Judge A": [LLMError("The model provider returned HTTP 502")]})
    result = run(panel, client)
    assert result.status == "failed"
    assert result.failure["reason"] == "The model provider returned HTTP 502"


def test_calls_run_concurrently_but_never_more_than_the_limit(panel, monkeypatch):
    monkeypatch.delenv("TRIBUNAL_MAX_PARALLEL", raising=False)
    client = FakeClient(delay=0.05)
    run(panel, client)
    assert client.max_active == 2  # default limit (SPEC v1.6): parallel, but gentle on free models
    client = FakeClient(delay=0.05)
    asyncio.run(run_tribunal(panel, panel.default_charge_sheet, client, max_parallel=4))
    assert client.max_active == 4  # 4 advocates at once
    monkeypatch.setenv("TRIBUNAL_MAX_PARALLEL", "1")
    client = FakeClient(delay=0.01)
    result = run(panel, client)
    assert client.max_active == 1 and result.status == "complete"
    assert [s["role"] for s in client.sent] == ["advocate"] * 4 + ["judge"] * 3


# ---- S9: cost recorded

def test_run_records_token_usage_per_attempt_and_in_total(panel):
    client = FakeClient({"Judge A": ["Verdict: JUSTIFIED", judge_json("Judge A")]})
    result = run(panel, client)
    assert result.usage["total_tokens"] == 8 * 150  # 7 calls + 1 retry
    assert all("usage" in a for c in result.calls for a in c.attempts)


# ---- S11: copy check as part of the judge gate (turn 6)

def _copying_judge(name, panel):
    import json
    from tests.conftest import advocate_json
    copied = json.loads(advocate_json("Jon Snow"))["closing"]  # 40 words of the fake advocate's closing
    obj = json.loads(judge_json(name))
    obj["main_principle"] = "As the defence says, " + copied
    return json.dumps(obj)


def test_copying_judge_is_retried_with_the_reason(panel):
    client = FakeClient({"Judge B": [_copying_judge("Judge B", panel), judge_json("Judge B")]})
    result = run(panel, client)
    assert result.status == "complete"
    call = next(c for c in result.calls if c.agent_name == "Judge B")
    assert len(call.attempts) == 2
    assert "repeats the wording of Jon Snow" in call.attempts[0]["error"]
    assert "own words" in call.attempts[1]["user"]


def test_judge_copying_twice_is_kept_with_a_visible_warning(panel):
    """S11 since v1.8: the run completes; the ruling carries a warning naming the advocate."""
    bad = _copying_judge("Judge C", panel)
    result = run(panel, FakeClient({"Judge C": [bad, bad]}))
    assert result.status == "complete"
    warning = result.verdicts["judge_c"]["copy_warning"]
    assert warning.startswith("This ruling repeats the wording of Jon Snow")
    assert "copy_warning" not in result.verdicts["judge_a"] and "copy_warning" not in result.verdicts["judge_b"]
    call = next(c for c in result.calls if c.agent_name == "Judge C")
    assert len(call.attempts) == 2 and "own words" in call.attempts[1]["user"]


def test_a_judge_that_rewrites_carries_no_warning(panel):
    result = run(panel, FakeClient({"Judge B": [_copying_judge("Judge B", panel), judge_json("Judge B")]}))
    assert result.status == "complete" and "copy_warning" not in result.verdicts["judge_b"]


def test_a_malformed_judge_still_fails_the_run(panel):
    """Only the copy check became a warning; format faults still fail loudly (S6, S7)."""
    bad = judge_json("Judge C", verdict="UNSURE")
    result = run(panel, FakeClient({"Judge C": [bad, bad]}))
    assert result.status == "failed" and result.verdicts is None


def test_version_2_each_participant_is_called_on_its_own_client(panel):
    ids = [p.id for p in (*panel.advocates, *panel.judges)]
    clients = {}
    for pid in ids:
        clients[pid] = FakeClient()
        clients[pid].model = f"fake/{pid}"
    result = asyncio.run(run_tribunal(panel, panel.default_charge_sheet, clients[ids[0]], clients=clients, version=2))
    assert result.status == "complete" and result.version == 2
    assert result.models == {pid: f"fake/{pid}" for pid in ids}
    assert result.model == "7 models"
    names = {p.id: p.name for p in (*panel.advocates, *panel.judges)}
    for pid in ids:
        assert [s["name"] for s in clients[pid].sent] == [names[pid]]
    assert all(c.model == f"fake/{c.agent_id}" for c in result.calls)


def test_version_1_one_client_plays_all_7(panel):
    client = FakeClient()
    result = run(panel, client)
    assert result.version == 1 and result.model == "fake/scripted"
    assert set(result.models.values()) == {"fake/scripted"} and len(result.models) == 7
    assert len(client.sent) == 7


def test_prompts_are_identical_in_both_versions(panel):
    """Everything but the model stays the same (asset pack, "Two versions")."""
    one = FakeClient()
    asyncio.run(run_tribunal(panel, panel.default_charge_sheet, one, version=1))
    clients = {p.id: FakeClient() for p in (*panel.advocates, *panel.judges)}
    asyncio.run(run_tribunal(panel, panel.default_charge_sheet, FakeClient(), clients=clients, version=2))
    v1 = {s["name"]: (s["system"], s["user"]) for s in one.sent}
    v2 = {s["name"]: (s["system"], s["user"]) for c in clients.values() for s in c.sent}
    assert v1 == v2



# ---- turn 15: schemas sent per role; why a malformed answer broke off

def test_each_call_sends_its_roles_schema(panel):
    from app.formats import ADVOCATE_SCHEMA, JUDGE_SCHEMA
    client = FakeClient()
    run(panel, client)
    assert all(s["schema"] is ADVOCATE_SCHEMA for s in client.sent if s["role"] == "advocate")
    assert all(s["schema"] is JUDGE_SCHEMA for s in client.sent if s["role"] == "judge")


def test_a_cut_off_answer_says_why(panel):
    from app.llm import Completion
    cut = Completion('{"judge": "Judge A", "verdict": "JUSTIFIED", "main_principle": "One person should nev', {}, "length")
    result = run(panel, FakeClient({"Judge A": [cut, cut]}))
    assert result.status == "failed"
    assert "Unterminated string" in result.failure["reason"] and "(the model stopped with 'length')" in result.failure["reason"]
