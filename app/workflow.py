"""One Tribunal run: 4 advocates, then 3 judges, each a separate model call.

Status is "complete" only if all 7 outputs are valid. Any error or any output
still invalid after 1 retry makes the run "failed", and a failed run carries
no verdicts at all (S7). Code never writes a verdict value.
"""
from __future__ import annotations

import asyncio
import os
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

from app import prompts
from app.case_loader import Panel
from app.copycheck import copied_from
from app.formats import ADVOCATE_SCHEMA, JUDGE_SCHEMA, FormatError, validate_advocate, validate_judge
from app.llm import LLMClient, LLMError

MAX_ATTEMPTS = 2  # the first call plus 1 format retry (SPEC §3)


@dataclass
class AgentCall:
    role: str  # "advocate" or "judge"
    agent_id: str
    agent_name: str
    system: str
    user: str
    model: str = ""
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
    model: str  # one id in version 1; "7 models" in version 2 (see models)
    arguments: dict[str, dict[str, Any]]
    verdicts: dict[str, dict[str, Any]] | None
    failure: dict[str, str] | None
    calls: list[AgentCall]
    seconds: float
    version: int = 1
    models: dict[str, str] = field(default_factory=dict)  # participant id -> model id (S12)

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
            completion = await client.complete(call.system, user, ADVOCATE_SCHEMA if call.role == "advocate" else JUDGE_SCHEMA)
        except LLMError as exc:
            call.attempts.append({"n": attempt, "user": user, "raw": None, "usage": {}, "error": str(exc)})
            call.error = str(exc)
            break
        raw = completion.text
        try:
            call.output = validate(raw, call.agent_name, attempt == MAX_ATTEMPTS)
            call.attempts.append({"n": attempt, "user": user, "raw": raw, "usage": completion.usage, "error": None})
            call.error = None
            break
        except FormatError as exc:
            call.attempts.append({"n": attempt, "user": user, "raw": raw, "usage": completion.usage, "error": str(exc)})
            stopped = completion.finish_reason
            why = f" (the model stopped with '{stopped}')" if stopped and stopped != "stop" else ""
            call.error = f"Malformed output: {exc}{why}"
            user = prompts.retry_message(call.user, raw, str(exc))
    call.seconds = round(time.perf_counter() - started, 2)
    return call


def _failure(stage: str, call: AgentCall) -> dict[str, str]:
    return {"stage": stage, "agent": call.agent_name, "reason": call.error or "unknown error"}


def judge_validator(panel: Panel, charge_sheet: str, arguments: dict[str, dict[str, Any]]):
    """Format check (S6), then copy check (S11): a judge that repeats an advocate's wording is rejected."""
    names = {a.id: a.name for a in panel.advocates}

    def validate(raw: str, expected_name: str, final: bool = False) -> dict[str, Any]:
        output = validate_judge(raw, expected_name)
        copied = copied_from(output, arguments, names, charge_sheet)
        if copied and not final:
            raise FormatError(
                "the ruling repeats the wording of " + "; ".join(copied)
                + ". Weigh the arguments through your own lens and write your reasons in your own words"
            )
        if copied:
            # S11 since v1.8: on the last attempt the ruling is kept, with a visible warning (never silently)
            output["copy_warning"] = "This ruling repeats the wording of " + "; ".join(copied)
        return output

    return validate


async def run_tribunal(
    panel: Panel,
    charge_sheet: str,
    client: LLMClient,
    on_progress: ProgressFn | None = None,
    clients: dict[str, LLMClient] | None = None,
    version: int = 1,
    max_parallel: int | None = None,
) -> RunResult:
    """Run the panel. `clients` maps a participant id to its own client (version 2);
    a participant without one uses `client` (version 1: one client for all 7)."""
    started = time.perf_counter()
    clients = clients or {}
    # free models rate-limit bursts: at most this many calls at once (SPEC v1.6); order and isolation unchanged
    limit = max_parallel or int(os.environ.get("TRIBUNAL_MAX_PARALLEL", "2") or 2)
    gate = asyncio.Semaphore(max(1, limit))

    def client_for(pid: str) -> LLMClient:
        return clients.get(pid, client)

    models = {p.id: client_for(p.id).model for p in (*panel.advocates, *panel.judges)}
    distinct = sorted(set(models.values()))
    model = distinct[0] if len(distinct) == 1 else f"{len(distinct)} models"

    def finish(status, arguments, verdicts, failure):
        return RunResult(status, model, arguments, verdicts, failure, calls,
                         round(time.perf_counter() - started, 2), version, models)

    progress = on_progress or (lambda stage, done, total: None)
    calls: list[AgentCall] = []

    # Stage 1: advocates, each alone on the same charge sheet.
    adv_calls = []
    for adv in panel.advocates:
        system, user = prompts.advocate_prompt(panel, adv, charge_sheet)
        adv_calls.append(AgentCall("advocate", adv.id, adv.name, system, user, models[adv.id]))
    progress("advocates", 0, len(adv_calls))
    done = 0

    async def tracked(call, validate, stage, total):
        nonlocal done
        async with gate:
            result = await _call_agent(client_for(call.agent_id), call, validate)
        done += 1
        progress(stage, done, total)
        return result

    def advocate_validator(raw: str, expected_name: str, final: bool = False) -> dict[str, Any]:
        return validate_advocate(raw, expected_name)

    await asyncio.gather(*(tracked(c, advocate_validator, "advocates", len(adv_calls)) for c in adv_calls))
    calls.extend(adv_calls)
    failed = next((c for c in adv_calls if not c.ok), None)
    if failed:
        return finish("failed", {}, None, _failure("advocates", failed))
    arguments = {c.agent_id: c.output for c in adv_calls}

    # Stage 2: judges, each alone, with all 4 arguments and never another ruling.
    judge_calls = []
    for judge in panel.judges:
        system, user = prompts.judge_prompt(panel, judge, charge_sheet, arguments)
        judge_calls.append(AgentCall("judge", judge.id, judge.name, system, user, models[judge.id]))
    done = 0
    progress("judges", 0, len(judge_calls))
    validate = judge_validator(panel, charge_sheet, arguments)
    await asyncio.gather(*(tracked(c, validate, "judges", len(judge_calls)) for c in judge_calls))
    calls.extend(judge_calls)
    failed = next((c for c in judge_calls if not c.ok), None)
    if failed:
        # No partial verdicts: a run with a missing judge shows no verdicts at all.
        return finish("failed", arguments, None, _failure("judges", failed))
    verdicts = {c.agent_id: c.output for c in judge_calls}
    return finish("complete", arguments, verdicts, None)
