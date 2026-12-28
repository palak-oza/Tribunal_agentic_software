"""The code around the model: the OpenRouter client fed bad provider responses on
purpose, through a mock transport (no network). SPEC S7, S9, S10; session 7."""
import asyncio
import json

import httpx
import pytest

from app.llm import OPENROUTER_URL, LLMError, OpenRouterClient

KEY = "sk-or-v1-THIS-IS-A-TEST-KEY-1111"


def ok_body(text='{"a": 1}', usage=True):
    body = {"choices": [{"message": {"content": text}}]}
    if usage:
        body["usage"] = {"prompt_tokens": 1200, "completion_tokens": 300, "total_tokens": 1500}
    return body


def client_with(responses, **kw):
    """responses: list of httpx.Response or Exception, served in order."""
    seen = []
    queue = list(responses)

    def handler(request):
        seen.append(request)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    c = OpenRouterClient(KEY, "test/model", retry_pause=0, transport=httpx.MockTransport(handler), **kw)
    return c, seen


def call(c):
    return asyncio.run(c.complete("system text", "user text"))


def test_success_returns_text_and_usage_and_sends_the_right_request():
    c, seen = client_with([httpx.Response(200, json=ok_body())])
    out = call(c)
    assert out.text == '{"a": 1}'
    assert out.usage == {"prompt_tokens": 1200, "completion_tokens": 300, "total_tokens": 1500}
    req = seen[0]
    assert str(req.url) == OPENROUTER_URL
    assert req.headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(req.content)
    assert body["model"] == "test/model"
    assert body["messages"] == [{"role": "system", "content": "system text"}, {"role": "user", "content": "user text"}]
    assert body["response_format"] == {"type": "json_object"}
    assert body["max_tokens"] == 16000
    assert "reasoning" not in body  # default since turn 14: leave thinking to the model


def test_json_mode_can_be_switched_off():
    c, seen = client_with([httpx.Response(200, json=ok_body())], json_mode=False)
    call(c)
    assert "response_format" not in json.loads(seen[0].content)


def test_missing_usage_is_allowed():
    c, _ = client_with([httpx.Response(200, json=ok_body(usage=False))])
    assert call(c).usage == {}


@pytest.mark.parametrize("status", [429, 502, 503])
def test_transient_error_is_retried_once_then_succeeds(status):
    c, seen = client_with([httpx.Response(status), httpx.Response(200, json=ok_body())])
    assert call(c).text == '{"a": 1}'
    assert len(seen) == 2


def test_rate_limit_is_retried_3_times_then_fails_in_plain_words():
    c, seen = client_with([httpx.Response(429)] * 4)
    with pytest.raises(LLMError, match="rate-limiting"):
        call(c)
    assert len(seen) == 4  # first call + 3 retries (SPEC v1.6)


def test_rate_limit_clears_on_the_third_retry():
    c, seen = client_with([httpx.Response(429)] * 3 + [httpx.Response(200, json=ok_body())])
    assert call(c).text == '{"a": 1}' and len(seen) == 4


def test_pauses_grow_and_retry_after_is_honoured_up_to_60s(monkeypatch):
    slept = []

    async def fake_sleep(seconds):
        slept.append(seconds)

    monkeypatch.setattr("app.llm.asyncio.sleep", fake_sleep)
    c = OpenRouterClient(KEY, "m", transport=httpx.MockTransport(
        iter_handler([httpx.Response(429), httpx.Response(503), httpx.Response(429, headers={"Retry-After": "7"}),
                      httpx.Response(429, headers={"Retry-After": "600"})])))
    with pytest.raises(LLMError, match="rate-limiting"):
        call(c)
    assert slept == [5.0, 15.0, 7.0]  # default pauses, then the provider's own Retry-After


def test_retry_after_is_capped(monkeypatch):
    slept = []

    async def fake_sleep(seconds):
        slept.append(seconds)

    monkeypatch.setattr("app.llm.asyncio.sleep", fake_sleep)
    c = OpenRouterClient(KEY, "m", transport=httpx.MockTransport(
        iter_handler([httpx.Response(429, headers={"Retry-After": "600"}), httpx.Response(200, json=ok_body())])))
    call(c)
    assert slept == [60.0]


def iter_handler(responses):
    queue = list(responses)
    return lambda request: queue.pop(0)


def test_openrouter_reason_is_shown_and_the_key_removed():
    body = {"error": {"message": "Rate limit exceeded: free-models-per-day. Key " + KEY, "code": 429,
                      "metadata": {"provider_name": "Z.AI", "raw": "upstream busy"}}}
    c, _ = client_with([httpx.Response(429, json=body)] * 4)
    with pytest.raises(LLMError) as info:
        call(c)
    msg = str(info.value)
    assert "free-models-per-day" in msg and "Z.AI" in msg and "upstream busy" in msg
    assert KEY not in msg and "[key removed]" in msg


@pytest.mark.parametrize("status,words", [(401, "refused the API key"), (402, "no credit"), (500, "HTTP 500")])
def test_other_errors_are_not_retried(status, words):
    c, seen = client_with([httpx.Response(status)])
    with pytest.raises(LLMError, match=words):
        call(c)
    assert len(seen) == 1


@pytest.mark.parametrize("response,words", [
    (httpx.Response(200, text="<html>gateway</html>"), "not JSON"),
    (httpx.Response(200, json={"error": {"message": "upstream failed", "code": 502}}), "error inside"),
    (httpx.Response(200, json={"choices": []}), "unexpected shape"),
    (httpx.Response(200, json={"choices": [{"message": {}}]}), "unexpected shape"),
    (httpx.Response(200, json=ok_body(text="   ")), "empty answer"),
    (httpx.Response(200, json={"choices": [{"message": {"content": None}}]}), "empty answer"),
])
def test_malformed_provider_answers_become_errors(response, words):
    c, _ = client_with([response])
    with pytest.raises(LLMError, match=words):
        call(c)


def test_timeout_and_network_errors_become_plain_errors():
    c, _ = client_with([httpx.ReadTimeout("slow")], timeout=5)
    with pytest.raises(LLMError, match="within 5 seconds"):
        call(c)
    c, _ = client_with([httpx.ConnectError("down")])
    with pytest.raises(LLMError, match="Could not reach"):
        call(c)


def test_key_never_appears_in_any_error():
    cases = [[httpx.Response(401)], [httpx.Response(500, text=KEY)], [httpx.ConnectError(KEY)],
             [httpx.Response(200, json={"error": {"message": KEY}})]]
    for responses in cases:
        c, _ = client_with(responses)
        with pytest.raises(LLMError) as info:
            call(c)
        assert KEY not in str(info.value)


def test_missing_key_is_refused():
    with pytest.raises(LLMError, match="OPENROUTER_API_KEY"):
        OpenRouterClient("", "m")


def test_from_env_reads_settings(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", " " + KEY + " ")
    monkeypatch.setenv("TRIBUNAL_MODEL", "x/y")
    monkeypatch.setenv("TRIBUNAL_MAX_TOKENS", "900")
    monkeypatch.setenv("TRIBUNAL_JSON_MODE", "0")
    c = OpenRouterClient.from_env()
    assert c.model == "x/y" and c._max_tokens == 900 and c._json_mode is False and c._api_key == KEY


def test_from_env_takes_a_model_or_falls_back(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", KEY)
    monkeypatch.setenv("TRIBUNAL_MODEL", "a/default")
    assert OpenRouterClient.from_env().model == "a/default"
    assert OpenRouterClient.from_env("b/chosen").model == "b/chosen"
    monkeypatch.delenv("TRIBUNAL_MODEL")
    assert OpenRouterClient.from_env().model == "openai/gpt-4o-mini"


def test_provider_refusing_json_mode_is_asked_again_without_it():
    c, seen = client_with([httpx.Response(400), httpx.Response(200, json=ok_body())], reasoning="low")
    assert call(c).text == '{"a": 1}'
    first, second = (json.loads(r.content) for r in seen)
    assert "response_format" in first and "reasoning" in first
    assert "response_format" not in second and "reasoning" not in second
    assert {k: v for k, v in first.items() if k not in ("response_format", "reasoning")} == second


def test_400_without_optional_settings_is_not_repeated():
    c, seen = client_with([httpx.Response(400)], json_mode=False, reasoning="default")
    with pytest.raises(LLMError, match="HTTP 400"):
        call(c)
    assert len(seen) == 1


def test_400_twice_fails_in_plain_words():
    c, seen = client_with([httpx.Response(400), httpx.Response(400)])
    with pytest.raises(LLMError, match="HTTP 400"):
        call(c)
    assert len(seen) == 2


def test_low_reasoning_can_still_be_asked_for_thinking_models():
    c, seen = client_with([httpx.Response(200, json=ok_body())], reasoning="low")
    call(c)
    assert json.loads(seen[0].content)["reasoning"] == {"effort": "low", "exclude": True}


def test_empty_answer_says_why_the_model_stopped():
    body = {"choices": [{"message": {"content": ""}, "finish_reason": "length"}],
            "usage": {"prompt_tokens": 3000, "completion_tokens": 4000, "total_tokens": 7000}}
    c, _ = client_with([httpx.Response(200, json=body)])
    with pytest.raises(LLMError) as info:
        call(c)
    msg = str(info.value)
    assert "empty answer" in msg and "'length'" in msg and "after 4000 tokens" in msg and "hidden reasoning" in msg


def test_empty_answer_without_details_stays_plain():
    c, _ = client_with([httpx.Response(200, json=ok_body(text="  ", usage=False))])
    with pytest.raises(LLMError) as info:
        call(c)
    assert str(info.value) == "The model returned an empty answer"


def test_from_env_reads_reasoning_and_new_defaults(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", KEY)
    for var in ("TRIBUNAL_TIMEOUT", "TRIBUNAL_MAX_TOKENS", "TRIBUNAL_REASONING"):
        monkeypatch.delenv(var, raising=False)
    c = OpenRouterClient.from_env("m")
    assert (c._timeout, c._max_tokens, c._reasoning) == (180.0, 16000, "default")
    monkeypatch.setenv("TRIBUNAL_REASONING", "low")
    assert OpenRouterClient.from_env("m")._reasoning == "low"


def test_a_schema_asks_for_strict_structured_output():
    from app.formats import JUDGE_SCHEMA
    c, seen = client_with([httpx.Response(200, json=ok_body())])
    asyncio.run(c.complete("s", "u", JUDGE_SCHEMA))
    rf = json.loads(seen[0].content)["response_format"]
    assert rf["type"] == "json_schema" and rf["json_schema"]["strict"] is True
    assert rf["json_schema"]["name"] == "judge_answer" and rf["json_schema"]["schema"]["properties"]["verdict"]["enum"] == ["JUSTIFIED", "NOT JUSTIFIED"]


def test_a_provider_refusing_the_schema_is_asked_again_without_it():
    from app.formats import ADVOCATE_SCHEMA
    c, seen = client_with([httpx.Response(400), httpx.Response(200, json=ok_body())])
    asyncio.run(c.complete("s", "u", ADVOCATE_SCHEMA))
    assert "response_format" in json.loads(seen[0].content) and "response_format" not in json.loads(seen[1].content)


def test_finish_reason_is_kept():
    body = ok_body()
    body["choices"][0]["finish_reason"] = "length"
    c, _ = client_with([httpx.Response(200, json=body)])
    assert call(c).finish_reason == "length"
