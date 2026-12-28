"""Model access. All calls go through LLMClient so tests never touch the network.

The code around the model (session 7): every way the provider can fail becomes an
LLMError with a message a stranger can read, and the key never appears in one.
"""
from __future__ import annotations

import asyncio
import os
import re
from dataclasses import dataclass, field
from typing import Protocol

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
TRANSIENT_STATUS = {429, 502, 503}  # retried after a pause (SPEC v1.2; up to 3 times since v1.6)
RETRY_PAUSES = (5.0, 15.0, 30.0)  # seconds before each retry; Retry-After from the provider wins, up to MAX_PAUSE
MAX_PAUSE = 60.0
OPTIONAL_PARAMS = {"response_format", "reasoning"}  # dropped on HTTP 400 (SPEC v1.7)
_KEY_LIKE = re.compile(r"sk-or-[A-Za-z0-9_-]+")


class LLMError(RuntimeError):
    """A model call failed: network, timeout, provider error or empty answer."""


@dataclass
class Completion:
    text: str
    usage: dict[str, int] = field(default_factory=dict)  # prompt_tokens, completion_tokens, total_tokens


class LLMClient(Protocol):
    model: str

    @staticmethod
    def _pause_for(resp: httpx.Response, default: float) -> float:
        try:
            asked = float(resp.headers.get("retry-after", ""))
        except ValueError:
            return default
        return min(max(asked, 0.0), MAX_PAUSE)

    def _reason(self, resp: httpx.Response) -> str:
        """OpenRouter's own short error reason, if any, with any key removed (S10)."""
        try:
            error = resp.json().get("error") or {}
        except (ValueError, AttributeError):
            return ""
        if not isinstance(error, dict):
            return ""
        parts = [error.get("message")]
        meta = error.get("metadata")
        if isinstance(meta, dict):
            parts += [meta.get("provider_name"), meta.get("raw")]
        text = " · ".join(str(p) for p in parts if isinstance(p, (str, int, float)) and str(p).strip())
        if not text:
            return ""
        text = _KEY_LIKE.sub("[key removed]", text.replace(self._api_key, "[key removed]"))
        text = " ".join(text.split())
        return f" — OpenRouter says: {text[:200]}"

    def _why_empty(self, choice: dict, usage: dict) -> str:
        reason = choice.get("finish_reason") or choice.get("native_finish_reason")
        tokens = usage.get("completion_tokens")
        parts = []
        if reason:
            parts.append(f"it stopped with '{reason}'")
        if isinstance(tokens, (int, float)):
            parts.append(f"after {int(tokens)} tokens")
        hint = ""
        if reason == "length":
            hint = "; it used its whole budget, most likely on hidden reasoning (raise TRIBUNAL_MAX_TOKENS or change the model)"
        return f" ({' '.join(parts)}{hint})" if parts else ""

    async def complete(self, system: str, user: str) -> Completion: ...


def _env_flag(name: str, default: str) -> bool:
    return os.environ.get(name, default).strip().lower() in {"1", "true", "yes", "on"}


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 180.0,
        max_tokens: int = 16000,
        reasoning: str = "default",
        json_mode: bool = True,
        retry_pause: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if not api_key:
            raise LLMError("OPENROUTER_API_KEY is not set")
        self._api_key = api_key
        self.model = model
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._json_mode = json_mode
        self._reasoning = reasoning
        # retry_pause, if given, replaces every pause (tests use 0)
        self._pauses = RETRY_PAUSES if retry_pause is None else (retry_pause,) * len(RETRY_PAUSES)
        self._transport = transport

    @classmethod
    def from_env(cls, model: str | None = None) -> "OpenRouterClient":
        """Client for one model; key, timeout and limits from the environment.
        Without a model, uses TRIBUNAL_MODEL (default openai/gpt-4o-mini)."""
        model = (model or os.environ.get("TRIBUNAL_MODEL", "")).strip() or "openai/gpt-4o-mini"
        return cls(
            api_key=os.environ.get("OPENROUTER_API_KEY", "").strip(),
            model=model,
            timeout=float(os.environ.get("TRIBUNAL_TIMEOUT", "180")),
            max_tokens=int(os.environ.get("TRIBUNAL_MAX_TOKENS", "16000")),
            reasoning=os.environ.get("TRIBUNAL_REASONING", "default").strip().lower() or "default",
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
        if self._reasoning in ("low", "medium", "high"):
            # reasoning models spend the answer budget on hidden thinking; keep it short and out of the answer
            payload["reasoning"] = {"effort": self._reasoning, "exclude": True}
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

    @staticmethod
    def _pause_for(resp: httpx.Response, default: float) -> float:
        try:
            asked = float(resp.headers.get("retry-after", ""))
        except ValueError:
            return default
        return min(max(asked, 0.0), MAX_PAUSE)

    def _reason(self, resp: httpx.Response) -> str:
        """OpenRouter's own short error reason, if any, with any key removed (S10)."""
        try:
            error = resp.json().get("error") or {}
        except (ValueError, AttributeError):
            return ""
        if not isinstance(error, dict):
            return ""
        parts = [error.get("message")]
        meta = error.get("metadata")
        if isinstance(meta, dict):
            parts += [meta.get("provider_name"), meta.get("raw")]
        text = " · ".join(str(p) for p in parts if isinstance(p, (str, int, float)) and str(p).strip())
        if not text:
            return ""
        text = _KEY_LIKE.sub("[key removed]", text.replace(self._api_key, "[key removed]"))
        text = " ".join(text.split())
        return f" — OpenRouter says: {text[:200]}"

    def _why_empty(self, choice: dict, usage: dict) -> str:
        reason = choice.get("finish_reason") or choice.get("native_finish_reason")
        tokens = usage.get("completion_tokens")
        parts = []
        if reason:
            parts.append(f"it stopped with '{reason}'")
        if isinstance(tokens, (int, float)):
            parts.append(f"after {int(tokens)} tokens")
        hint = ""
        if reason == "length":
            hint = "; it used its whole budget, most likely on hidden reasoning (raise TRIBUNAL_MAX_TOKENS or change the model)"
        return f" ({' '.join(parts)}{hint})" if parts else ""

    async def complete(self, system: str, user: str) -> Completion:
        payload = self._payload(system, user)
        resp = await self._post(payload)
        if resp.status_code == 400 and (OPTIONAL_PARAMS & payload.keys()):
            # some (often free) providers refuse JSON mode or reasoning settings; ask once more without them
            payload = {k: v for k, v in payload.items() if k not in OPTIONAL_PARAMS}
            resp = await self._post(payload)
        for pause in self._pauses:
            if resp.status_code not in TRANSIENT_STATUS:
                break
            await asyncio.sleep(self._pause_for(resp, pause))
            resp = await self._post(payload)
        if resp.status_code == 429:
            raise LLMError("The model provider is rate-limiting requests (HTTP 429)"
                           f"{self._reason(resp)}. Wait a minute and run again.")
        if resp.status_code == 401:
            raise LLMError("The model provider refused the API key (HTTP 401). Check OPENROUTER_API_KEY.")
        if resp.status_code == 402:
            raise LLMError("The OpenRouter account has no credit left (HTTP 402).")
        if resp.status_code != 200:
            raise LLMError(f"The model provider returned HTTP {resp.status_code}{self._reason(resp)}")
        try:
            body = resp.json()
        except ValueError:
            raise LLMError("The model provider returned an answer that is not JSON") from None
        if isinstance(body, dict) and body.get("error"):
            raise LLMError(f"The model provider reported an error inside its answer{self._reason(resp)}")
        try:
            choice = body["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise LLMError("The model provider returned an answer in an unexpected shape") from None
        raw_usage = body.get("usage") or {}
        if not isinstance(content, str) or not content.strip():
            raise LLMError("The model returned an empty answer" + self._why_empty(choice, raw_usage))
        usage = {k: int(raw_usage[k]) for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                 if isinstance(raw_usage.get(k), (int, float))}
        return Completion(text=content, usage=usage)
