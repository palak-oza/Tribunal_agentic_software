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


def test_advocates_run_concurrently(panel):
    import time
    client = FakeClient(delay=0.2)
    t = time.perf_counter()
    run(panel, client)
    # 2 stages of 0.2s each when concurrent; 7 * 0.2 = 1.4s if sequential
    assert time.perf_counter() - t < 0.9


# ---- S9: cost recorded

def test_run_records_token_usage_per_attempt_and_in_total(panel):
    client = FakeClient({"Judge A": ["Verdict: JUSTIFIED", judge_json("Judge A")]})
    result = run(panel, client)
    assert result.usage["total_tokens"] == 8 * 150  # 7 calls + 1 retry
    assert all("usage" in a for c in result.calls for a in c.attempts)
