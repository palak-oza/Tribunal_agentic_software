"""One Tribunal run: 4 advocates, then 3 judges, each a separate model call.

Status is "complete" only if all 7 outputs are valid. Any error or any output
still invalid after 1 retry makes the run "failed", and a failed run carries
no verdicts at all (S7). Code never writes a verdict value.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

from app import prompts
from app.case_loader import Panel
from app.formats import FormatError, validate_advocate, validate_judge
from app.llm import LLMClient, LLMError

MAX_ATTEMPTS = 2  # the first call plus 1 format retry (SPEC §3)


@dataclass
class AgentCall:
    role: str  # "advocate" or "judge"
    agent_id: str
    agent_name: str
    system: str
    user: str
    attempts: list[dict[str, Any]] = field(default_factory=list)
    output: dict[str, Any] | None = None
    error: str | None = None
    seconds: float = 0.0

    @property
    def ok(self) -> bool:
        return self.output is not None and self.error is None


@dataclass
class RunResult:
    status: str  # "complete" or "failed"
    model: str
    arguments: dict[str, dict[str, Any]]
    verdicts: dict[str, dict[str, Any]] | None
    failure: dict[str, str] | None
    calls: list[AgentCall]
    seconds: float

    @property
    def usage(self) -> dict[str, int]:
        total: dict[str, int] = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        for call in self.calls:
            for attempt in call.attempts:
                for key, value in (attempt.get("usage") or {}).items():
                    total[key] = total.get(key, 0) + value
        return total

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["usage"] = self.usage
        return d


ProgressFn = Callable[[str, int, int], None]


async def _call_agent(
    client: LLMClient, call: AgentCall, validate: Callable[[str, str], dict[str, Any]]
) -> AgentCall:
    started = time.perf_counter()
    user = call.user
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            completion = await client.complete(call.system, user)
        except LLMError as exc:
            call.attempts.append({"n": attempt, "user": user, "raw": None, "usage": {}, "error": str(exc)})
            call.error = str(exc)
            break
        raw = completion.text
        try:
            call.output = validate(raw, call.agent_name)
            call.attempts.append({"n": attempt, "user": user, "raw": raw, "usage": completion.usage, "error": None})
            call.error = None
            break
        except FormatError as exc:
            call.attempts.append({"n": attempt, "user": user, "raw": raw, "usage": completion.usage, "error": str(exc)})
            call.error = f"Malformed output: {exc}"
            user = prompts.retry_message(call.user, raw, str(exc))
    call.seconds = round(time.perf_counter() - started, 2)
    return call


def _failure(stage: str, call: AgentCall) -> dict[str, str]:
    return {"stage": stage, "agent": call.agent_name, "reason": call.error or "unknown error"}


async def run_tribunal(
    panel: Panel, charge_sheet: str, client: LLMClient, on_progress: ProgressFn | None = None
) -> RunResult:
    started = time.perf_counter()
    progress = on_progress or (lambda stage, done, total: None)
    calls: list[AgentCall] = []

    # Stage 1: advocates, each alone on the same charge sheet.
    adv_calls = []
    for adv in panel.advocates:
        system, user = prompts.advocate_prompt(panel, adv, charge_sheet)
        adv_calls.append(AgentCall("advocate", adv.id, adv.name, system, user))
    progress("advocates", 0, len(adv_calls))
    done = 0

    async def tracked(call, validate, stage, total):
        nonlocal done
        result = await _call_agent(client, call, validate)
        done += 1
        progress(stage, done, total)
        return result

    await asyncio.gather(*(tracked(c, validate_advocate, "advocates", len(adv_calls)) for c in adv_calls))
    calls.extend(adv_calls)
    failed = next((c for c in adv_calls if not c.ok), None)
    if failed:
        return RunResult("failed", client.model, {}, None, _failure("advocates", failed), calls,
                         round(time.perf_counter() - started, 2))
    arguments = {c.agent_id: c.output for c in adv_calls}

    # Stage 2: judges, each alone, with all 4 arguments and never another ruling.
    judge_calls = []
    for judge in panel.judges:
        system, user = prompts.judge_prompt(panel, judge, charge_sheet, arguments)
        judge_calls.append(AgentCall("judge", judge.id, judge.name, system, user))
    done = 0
    progress("judges", 0, len(judge_calls))
    await asyncio.gather(*(tracked(c, validate_judge, "judges", len(judge_calls)) for c in judge_calls))
    calls.extend(judge_calls)
    failed = next((c for c in judge_calls if not c.ok), None)
    if failed:
        # No partial verdicts: a run with a missing judge shows no verdicts at all.
        return RunResult("failed", client.model, arguments, None, _failure("judges", failed), calls,
                         round(time.perf_counter() - started, 2))
    verdicts = {c.agent_id: c.output for c in judge_calls}
    return RunResult("complete", client.model, arguments, verdicts, None, calls,
                     round(time.perf_counter() - started, 2))
