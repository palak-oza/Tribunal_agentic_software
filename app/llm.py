"""Model access. All calls go through LLMClient so tests never touch the network."""
from __future__ import annotations

import os
from typing import Protocol

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class LLMError(RuntimeError):
    """A model call failed: network, timeout, provider error or empty answer."""


class LLMClient(Protocol):
    model: str

    async def complete(self, system: str, user: str) -> str: ...


class OpenRouterClient:
    def __init__(self, api_key: str, model: str, timeout: float = 90.0):
        if not api_key:
            raise LLMError("OPENROUTER_API_KEY is not set")
        self._api_key = api_key
        self.model = model
        self._timeout = timeout

    @classmethod
    def from_env(cls) -> "OpenRouterClient":
        return cls(
            api_key=os.environ.get("OPENROUTER_API_KEY", ""),
            model=os.environ.get("TRIBUNAL_MODEL", "openai/gpt-4o-mini"),
            timeout=float(os.environ.get("TRIBUNAL_TIMEOUT", "90")),
        )

    async def complete(self, system: str, user: str) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.7,
        }
        headers = {"Authorization": f"Bearer {self._api_key}", "X-Title": "The Tribunal"}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(OPENROUTER_URL, json=payload, headers=headers)
        except httpx.TimeoutException:
            raise LLMError(f"The model did not answer within {self._timeout:.0f} seconds") from None
        except httpx.HTTPError as exc:
            raise LLMError(f"Could not reach the model provider: {type(exc).__name__}") from None
        if resp.status_code != 200:
            raise LLMError(f"The model provider returned HTTP {resp.status_code}")
        try:
            content = resp.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise LLMError("The model provider returned an answer in an unexpected shape") from None
        if not isinstance(content, str) or not content.strip():
            raise LLMError("The model returned an empty answer")
        return content
