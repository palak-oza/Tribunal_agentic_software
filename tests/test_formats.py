"""S5 and S6: required advocate and judge output formats (SPEC §4.2, §4.3)."""
import json

import pytest

from app.formats import FormatError, validate_advocate, validate_judge
from tests.conftest import advocate_json, judge_json


# ---- advocate (S5)

def test_valid_advocate_passes():
    out = validate_advocate(advocate_json("Jon Snow"), "Jon Snow")
    assert len(out["points"]) == 3


def test_json_fence_is_accepted():
    raw = "```json\n" + advocate_json("Jon Snow") + "\n```"
    assert validate_advocate(raw, "Jon Snow")["advocate"] == "Jon Snow"


def test_prose_around_json_is_refused():
    with pytest.raises(FormatError):
        validate_advocate("Here is my argument:\n" + advocate_json("Jon Snow"), "Jon Snow")


@pytest.mark.parametrize("n", [2, 4])
def test_advocate_needs_exactly_3_points(n):
    with pytest.raises(FormatError, match="exactly 3"):
        validate_advocate(advocate_json("Jon Snow", points=n), "Jon Snow")


def test_closing_of_120_words_passes_and_121_fails():
    validate_advocate(advocate_json("Grey Worm", closing_words=120), "Grey Worm")
    with pytest.raises(FormatError, match="121 words"):
        validate_advocate(advocate_json("Grey Worm", closing_words=121), "Grey Worm")


@pytest.mark.parametrize("key", ["position", "doubt", "closing", "strongest_point_against"])
def test_advocate_missing_part_fails(key):
    obj = json.loads(advocate_json("Jon Snow"))
    del obj[key]
    with pytest.raises(FormatError):
        validate_advocate(json.dumps(obj), "Jon Snow")


def test_strongest_point_needs_an_answer():
    obj = json.loads(advocate_json("Jon Snow"))
    obj["strongest_point_against"] = {"point": "a point", "answer": ""}
    with pytest.raises(FormatError):
        validate_advocate(json.dumps(obj), "Jon Snow")


def test_advocate_name_must_match():
    with pytest.raises(FormatError, match="expected"):
        validate_advocate(advocate_json("Tyrion Lannister"), "Jon Snow")


# ---- judge (S6)

@pytest.mark.parametrize("verdict", ["JUSTIFIED", "NOT JUSTIFIED"])
def test_both_allowed_verdicts_pass(verdict):
    assert validate_judge(judge_json("Judge A", verdict), "Judge A")["verdict"] == verdict


@pytest.mark.parametrize("verdict", ["justified", "Justified", "NOT_JUSTIFIED", "PARTLY JUSTIFIED", "", None, "JUSTIFIED."])
def test_any_other_verdict_fails(verdict):
    with pytest.raises(FormatError, match="verdict"):
        validate_judge(judge_json("Judge A", verdict), "Judge A")


def test_missing_verdict_fails_and_is_never_defaulted():
    obj = json.loads(judge_json("Judge B"))
    del obj["verdict"]
    with pytest.raises(FormatError, match="verdict"):
        validate_judge(json.dumps(obj), "Judge B")


def test_judge_needs_at_least_2_reasons():
    with pytest.raises(FormatError, match="at least 2"):
        validate_judge(judge_json("Judge C", reasons=1), "Judge C")
    assert len(validate_judge(judge_json("Judge C", reasons=3), "Judge C")["reasons"]) == 3


@pytest.mark.parametrize("key", ["main_principle", "strongest_objection", "doubt"])
def test_judge_missing_part_fails(key):
    obj = json.loads(judge_json("Judge A"))
    del obj[key]
    with pytest.raises(FormatError):
        validate_judge(json.dumps(obj), "Judge A")


def test_non_json_fails():
    with pytest.raises(FormatError, match="JSON"):
        validate_judge("Verdict: JUSTIFIED", "Judge A")



def test_schemas_describe_exactly_what_the_validators_accept():
    from app.formats import ADVOCATE_SCHEMA, JUDGE_SCHEMA
    adv = validate_advocate(advocate_json("Jon Snow"), "Jon Snow")
    judge = validate_judge(judge_json("Judge A"), "Judge A")
    assert set(ADVOCATE_SCHEMA["required"]) == set(adv) and set(JUDGE_SCHEMA["required"]) == set(judge)
    assert ADVOCATE_SCHEMA["additionalProperties"] is False and JUDGE_SCHEMA["additionalProperties"] is False
    assert set(JUDGE_SCHEMA["properties"]["reasons"]["items"]["required"]) == set(judge["reasons"][0])
