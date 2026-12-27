"""Build every agent's prompt. The only place prompts are assembled (SPEC §3).

Isolation (S3, S4): each prompt is built fresh from the panel. An advocate's
prompt holds only its own profile; a judge's prompt holds only its own profile
and the 4 advocate arguments, never another judge's profile or ruling.

Binding rules (turn 6): the rules a real model skipped in run 7c75673540be
(an advocate's "must admit" and "must not", a judge's lens, questions and limits)
are stated at the head and again at the foot of each system prompt, where a model
attends most (lessons-learned #1).
"""
from __future__ import annotations

import json
from typing import Any

from app.case_loader import Advocate, Judge, Panel

GUESS_RULE = (
    'Any prediction about what would have happened, or what someone would have done, must start with "Guess:" '
    "and name the facts behind it. Never state a prediction as a fact."
)

ADVOCATE_REMINDER = (
    "Answer with ONE JSON object in the required advocate format above, and nothing else. "
    'Set "advocate" to "{name}". Use exactly 3 points. Keep the closing to 120 words or fewer.'
)
JUDGE_REMINDER = (
    "Answer with ONE JSON object in the required judge format above, and nothing else. "
    'Set "judge" to "{name}". The verdict must be exactly "JUSTIFIED" or "NOT JUSTIFIED". '
    "Give at least 2 reasons. Rule alone: you have not seen, and must not guess, any other judge's ruling."
)


def advocate_rules(advocate: Advocate) -> str:
    s = advocate.sections
    return "\n".join([
        f"BINDING RULES FOR {advocate.name.upper()}",
        f"- You MUST concede, plainly and in your own argument (in a point or in strongest_point_against), "
        f"at least 2 of these: {s.get('Must admit', '')}",
        f"- You must not: {s.get('Must not', '')}",
        f"- {GUESS_RULE}",
        "- Use only the charge sheet and the TV series as evidence.",
    ])


def judge_rules(judge: Judge) -> str:
    s = judge.sections
    return "\n".join([
        f"BINDING RULES FOR {judge.name.upper()} ({judge.lens})",
        f"- Judge ONLY through your own lens: {s.get('Main focus', '')}",
        f"- Your main_principle must be one of the principles in your profile, named in its terms. {s.get('What matters most', '')}",
        f"- Your reasons must answer your own questions:\n{s.get('Questions this judge must ask', '')}",
        "- Reason in your own words. Do not copy or closely paraphrase any sentence from the advocates' arguments; "
        "weigh them, quote at most a few words, and say which advocate you are answering.",
        f"- Limits: {s.get('Limits', '')}",
        f"- {GUESS_RULE}",
    ])


def advocate_prompt(panel: Panel, advocate: Advocate, charge_sheet: str) -> tuple[str, str]:
    reminder = ADVOCATE_REMINDER.format(name=advocate.name)
    rules = advocate_rules(advocate)
    system = "\n\n".join([
        f"You are an advocate before the Tribunal, case {panel.case_id}. {reminder}",
        rules,
        panel.advocate_format,
        panel.evidence_rules,
        advocate.profile,
        rules,
        reminder,
    ])
    user = f"The charge sheet follows. Argue your side from it.\n\n{charge_sheet.strip()}"
    return system, user


def _arguments_block(panel: Panel, arguments: dict[str, dict[str, Any]]) -> str:
    parts = []
    for adv in panel.advocates:
        side = "DEFENCE" if adv.side == "defence" else "PROSECUTION"
        parts.append(f"### {adv.name} ({side})\n{json.dumps(arguments[adv.id], indent=2, ensure_ascii=False)}")
    return "\n\n".join(parts)


def judge_prompt(
    panel: Panel, judge: Judge, charge_sheet: str, arguments: dict[str, dict[str, Any]]
) -> tuple[str, str]:
    reminder = JUDGE_REMINDER.format(name=judge.name)
    rules = judge_rules(judge)
    system = "\n\n".join([
        f"You are {judge.name} ({judge.lens}) of the Tribunal, case {panel.case_id}. {reminder}",
        rules,
        panel.judge_format,
        panel.evidence_rules,
        judge.profile,
        rules,
        reminder,
    ])
    user = (
        f"## Charge sheet\n\n{charge_sheet.strip()}\n\n"
        f"## The 4 arguments (2 defence, 2 prosecution)\n\n{_arguments_block(panel, arguments)}"
    )
    return system, user


def retry_message(user: str, previous: str, error: str) -> str:
    return (
        f"{user}\n\n---\nYour previous answer was rejected because: {error}\n"
        f"Your previous answer was:\n{previous}\n\n"
        "Answer again with ONE JSON object in the required format, and nothing else."
    )
