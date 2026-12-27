"""Model access. All calls go through LLMClient so tests never touch the network.

The code around the model (session 7): every way the provider can fail becomes an
LLMError with a message a stranger can read, and the key never appears in one.
"""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass, field
from typing import Protocol

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
TRANSIENT_STATUS = {429, 502, 503}  # retried once after a pause (SPEC v1.2)


class LLMError(RuntimeError):
    """A model call failed: network, timeout, provider error or empty answer."""


@dataclass
class Completion:
    text: str
    usage: dict[str, int] = field(default_factory=dict)  # prompt_tokens, completion_tokens, total_tokens


class LLMClient(Protocol):
    model: str

    async def complete(self, system: str, user: str) -> Completion: ...


def _env_flag(name: str, default: str) -> bool:
    return os.environ.get(name, default).strip().lower() in {"1", "true", "yes", "on"}


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 90.0,
        max_tokens: int = 4000,
        json_mode: bool = True,
        retry_pause: float = 3.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if not api_key:
            raise LLMError("OPENROUTER_API_KEY is not set")
        self._api_key = api_key
        self.model = model
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._json_mode = json_mode
        self._retry_pause = retry_pause
        self._transport = transport

    @classmethod
    def from_env(cls, model: str | None = None) -> "OpenRouterClient":
        """Client for one model; key, timeout and limits from the environment.
        Without a model, uses TRIBUNAL_MODEL (default openai/gpt-4o-mini)."""
        model = (model or os.environ.get("TRIBUNAL_MODEL", "")).strip() or "openai/gpt-4o-mini"
        return cls(
            api_key=os.environ.get("OPENROUTER_API_KEY", "").strip(),
            model=model,
            timeout=float(os.environ.get("TRIBUNAL_TIMEOUT", "90")),
            max_tokens=int(os.environ.get("TRIBUNAL_MAX_TOKENS", "4000")),
            json_mode=_env_flag("TRIBUNAL_JSON_MODE", "1"),
        )

    def _payload(self, system: str, user: str) -> dict:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.7,
            "max_tokens": self._max_tokens,
        }
        if self._json_mode:
            payload["response_format"] = {"type": "json_object"}
        return payload

    async def _post(self, payload: dict) -> httpx.Response:
        headers = {"Authorization": f"Bearer {self._api_key}", "X-Title": "The Tribunal"}
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                return await client.post(OPENROUTER_URL, json=payload, headers=headers)
        except httpx.TimeoutException:
            raise LLMError(f"The model did not answer within {self._timeout:.0f} seconds") from None
        except httpx.HTTPError as exc:
            raise LLMError(f"Could not reach the model provider: {type(exc).__name__}") from None

    async def complete(self, system: str, user: str) -> Completion:
        payload = self._payload(system, user)
        resp = await self._post(payload)
        if resp.status_code == 400 and "response_format" in payload:
            # some (often free) providers refuse JSON mode; ask once more without it (SPEC v1.5)
            payload = {k: v for k, v in payload.items() if k != "response_format"}
            resp = await self._post(payload)
        if resp.status_code in TRANSIENT_STATUS:
            await asyncio.sleep(self._retry_pause)
            resp = await self._post(payload)
        if resp.status_code == 429:
            raise LLMError("The model provider is rate-limiting requests (HTTP 429). Wait a minute and run again.")
        if resp.status_code == 401:
            raise LLMError("The model provider refused the API key (HTTP 401). Check OPENROUTER_API_KEY.")
        if resp.status_code == 402:
            raise LLMError("The OpenRouter account has no credit left (HTTP 402).")
        if resp.status_code != 200:
            raise LLMError(f"The model provider returned HTTP {resp.status_code}")
        try:
            body = resp.json()
        except ValueError:
            raise LLMError("The model provider returned an answer that is not JSON") from None
        if isinstance(body, dict) and body.get("error"):
            raise LLMError("The model provider reported an error inside its answer")
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise LLMError("The model provider returned an answer in an unexpected shape") from None
        if not isinstance(content, str) or not content.strip():
            raise LLMError("The model returned an empty answer")
        raw_usage = body.get("usage") or {}
        usage = {k: int(raw_usage[k]) for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                 if isinstance(raw_usage.get(k), (int, float))}
        return Completion(text=content, usage=usage)
