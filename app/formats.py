"""Parse and validate agent outputs (SPEC §4.2, §4.3).

A validator only accepts or rejects. It never repairs an output and never
supplies a value, least of all a verdict (SPEC §7, pitfall 1).
"""
from __future__ import annotations

import json
import re
from typing import Any

VERDICTS = ("JUSTIFIED", "NOT JUSTIFIED")
CLOSING_MAX_WORDS = 120

_FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.DOTALL)


class FormatError(ValueError):
    """The output does not follow the required format."""


def extract_json(raw: str) -> dict[str, Any]:
    text = (raw or "").strip()
    fenced = _FENCE.match(text)
    if fenced:
        text = fenced.group(1).strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise FormatError(f"Output is not a single JSON object: {exc.msg}") from None
    if not isinstance(value, dict):
        raise FormatError("Output is not a single JSON object")
    return value


def _text(obj: dict[str, Any], key: str, where: str = "") -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise FormatError(f"Missing or empty text field: {where}{key}")
    return value.strip()


def _pair(obj: dict[str, Any], key: str, a: str, b: str) -> dict[str, str]:
    value = obj.get(key)
    if not isinstance(value, dict):
        raise FormatError(f"Missing object field: {key}")
    return {a: _text(value, a, f"{key}."), b: _text(value, b, f"{key}.")}


def _items(obj: dict[str, Any], key: str, a: str, b: str) -> list[dict[str, str]]:
    value = obj.get(key)
    if not isinstance(value, list):
        raise FormatError(f"Missing list field: {key}")
    out = []
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            raise FormatError(f"{key}[{i}] is not an object")
        out.append({a: _text(item, a, f"{key}[{i}]."), b: _text(item, b, f"{key}[{i}].")})
    return out


def word_count(text: str) -> int:
    return len(text.split())


def validate_advocate(raw: str, expected_name: str) -> dict[str, Any]:
    obj = extract_json(raw)
    name = _text(obj, "advocate")
    if name != expected_name:
        raise FormatError(f"advocate is '{name}', expected '{expected_name}'")
    points = _items(obj, "points", "claim", "facts")
    if len(points) != 3:
        raise FormatError(f"points must have exactly 3 items, got {len(points)}")
    closing = _text(obj, "closing")
    if word_count(closing) > CLOSING_MAX_WORDS:
        raise FormatError(f"closing has {word_count(closing)} words, limit is {CLOSING_MAX_WORDS}")
    return {
        "advocate": name,
        "position": _text(obj, "position"),
        "points": points,
        "strongest_point_against": _pair(obj, "strongest_point_against", "point", "answer"),
        "doubt": _text(obj, "doubt"),
        "closing": closing,
    }


def validate_judge(raw: str, expected_name: str) -> dict[str, Any]:
    obj = extract_json(raw)
    name = _text(obj, "judge")
    if name != expected_name:
        raise FormatError(f"judge is '{name}', expected '{expected_name}'")
    verdict = obj.get("verdict")
    if verdict not in VERDICTS:
        raise FormatError(f"verdict must be exactly JUSTIFIED or NOT JUSTIFIED, got {verdict!r}")
    reasons = _items(obj, "reasons", "reason", "facts")
    if len(reasons) < 2:
        raise FormatError(f"reasons must have at least 2 items, got {len(reasons)}")
    return {
        "judge": name,
        "verdict": verdict,
        "main_principle": _text(obj, "main_principle"),
        "reasons": reasons,
        "strongest_objection": _pair(obj, "strongest_objection", "objection", "answer"),
        "doubt": _text(obj, "doubt"),
    }


def _obj(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


_TEXT = {"type": "string"}

# The shapes the validators above check, as JSON schemas for providers that support structured output (SPEC v1.12).
# Counts (exactly 3 points, at least 2 reasons, closing <= 120 words) stay with the validators.
ADVOCATE_SCHEMA = dict(_obj({
    "advocate": _TEXT,
    "position": _TEXT,
    "points": {"type": "array", "items": _obj({"claim": _TEXT, "facts": _TEXT})},
    "strongest_point_against": _obj({"point": _TEXT, "answer": _TEXT}),
    "doubt": _TEXT,
    "closing": _TEXT,
}), title="advocate_answer")

JUDGE_SCHEMA = dict(_obj({
    "judge": _TEXT,
    "verdict": {"type": "string", "enum": list(VERDICTS)},
    "main_principle": _TEXT,
    "reasons": {"type": "array", "items": _obj({"reason": _TEXT, "facts": _TEXT})},
    "strongest_objection": _obj({"objection": _TEXT, "answer": _TEXT}),
    "doubt": _TEXT,
}), title="judge_answer")
