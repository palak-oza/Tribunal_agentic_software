"""Flag a judge answer that copies an advocate's wording (SPEC S11).

In run 7c75673540be, judges B and C repeated Jon Snow's argument almost word for
word. A judge that copies an advocate is not weighing the arguments. This check is
mechanical and cheap: it looks for any run of RUN_LENGTH words that a judge's text
shares with one advocate's text, ignoring runs that also appear in the charge sheet,
since both may fairly quote the agreed facts.

Calibrated on run 7c75673540be: Judge B's longest run shared with Jon Snow was 19
words (a copy); Judge A's longest with any advocate was 8 words (restating one short
claim, judged acceptable in the manual review). 12 catches the first with margin
and allows the second.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

RUN_LENGTH = 12

_WORD = re.compile(r"[a-z0-9']+")


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower().replace("\u2019", "'"))


def _runs(text: str, n: int = RUN_LENGTH) -> set[tuple[str, ...]]:
    w = _words(text)
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def _strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def copied_from(
    judge_output: dict[str, Any],
    arguments: dict[str, dict[str, Any]],
    names: dict[str, str],
    charge_sheet: str,
) -> list[str]:
    """Return a description of each advocate the judge copied from, with one example run. Empty if none."""
    allowed = _runs(charge_sheet)
    judge_text = " ".join(s for k, v in judge_output.items() if k not in ("judge", "verdict") for s in _strings(v))
    judge_runs = _runs(judge_text) - allowed
    found = []
    for adv_id, argument in arguments.items():
        shared = judge_runs & (_runs(" ".join(_strings(argument))) - allowed)
        if shared:
            example = " ".join(sorted(shared)[0])
            found.append(f'{names.get(adv_id, adv_id)} ("{example} ...")')
    return found
