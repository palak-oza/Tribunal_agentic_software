"""A scripted LLM client. It records every prompt actually sent, so tests can
check isolation against the real prompt text (lessons-learned #2)."""
from __future__ import annotations

import asyncio
import re

from app.llm import Completion, LLMError
from tests.conftest import advocate_json, judge_json


class FakeClient:
    model = "fake/scripted"

    def __init__(self, script=None, delay: float = 0.0):
        # script: {agent_name: [response_or_exception, ...]} consumed in order
        self.script = {k: list(v) for k, v in (script or {}).items()}
        self.sent: list[dict] = []
        self.delay = delay
        self.active = 0
        self.max_active = 0  # most calls this client had in flight at once

    @staticmethod
    def _agent_name(system: str) -> tuple[str, str]:
        m = re.search(r'Set "(advocate|judge)" to "([^"]+)"', system)
        assert m, "every system prompt must name its agent"
        return m.group(1), m.group(2)

    async def complete(self, system: str, user: str, schema=None):
        role, name = self._agent_name(system)
        self.sent.append({"role": role, "name": name, "system": system, "user": user, "schema": schema})
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
        finally:
            self.active -= 1
        queue = self.script.get(name)
        if queue:
            item = queue.pop(0)
            if isinstance(item, Exception):
                raise item
            if isinstance(item, Completion):
                return item
            return Completion(item, {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150})
        text = advocate_json(name) if role == "advocate" else judge_json(name, "NOT JUSTIFIED" if name == "Judge B" else "JUSTIFIED")
        return Completion(text, {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150})


def timeout():
    return LLMError("The model did not answer within 90 seconds")
