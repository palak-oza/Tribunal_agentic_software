# Turn 4 — ready for real models and for deployment

Date: 22 Dec 2026 · Plan: `docs/session-plans/turn-04.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic). Palak chose to direct Claude instead of OpenCode from this turn on; every turn
records which agent did the work.

## Intent and specification
The code around the model must survive what a real provider does, record the cost of each run, and deploy.
Criteria: S7, S9, S10; definition of done item 6. Spec revised to v1.2 (see SPEC §9).

## Context loaded
`CLAUDE.md`, `docs/lessons-learned.md`, `docs/SPEC.md` §2, §3, §7, §8; study module 13 (verification before trust).

## Work
- `app/llm.py` — returns `Completion(text, usage)`; asks for JSON output; caps answer tokens; retries HTTP 429/502/503
  once after a pause; turns 401, 402, other HTTP errors, non-JSON bodies, error objects inside a 200, wrong shapes,
  empty answers, timeouts and network errors into plain-language `LLMError`s. The key never enters a message.
- `app/workflow.py` — token usage stored per attempt; total per run (`RunResult.usage`).
- `app/main.py` — `GET /healthz`; `usage` in the run protocol. `app/static/app.js` shows tokens in the run line.
- `render.yaml`, `.python-version`, `docs/deploy.md`; README and `.env.example` updated.
- Tests: new `tests/test_llm.py` (21 tests, mock transport, no network); usage tests in workflow and API.

## Verification
- `python -m pytest -q` → 79 passed.
- Bad responses fed on purpose (session 7, idea 6): every malformed provider answer above raises an error; none
  becomes a result.
- Mutation check: made the client return `{}` instead of raising on an unexpected shape → 2 tests in
  `tests/test_llm.py` failed. Reverted → 79 passed.
- One of my own test expectations was wrong (a message with no `content` key reports "unexpected shape", not
  "empty answer"); the test was corrected, the code was not changed, as both are loud failures.
- Key checks: a test key placed in error bodies, network errors and provider error objects never appears in an
  `LLMError`.

## Not yet verified
- No real OpenRouter call (this workspace cannot reach the provider). Real runs happen on the deployed app in turn 5.
- `render.yaml` has not been applied yet; it is checked when Palak creates the Blueprint.
- `response_format` is accepted by `openai/gpt-4o-mini`; other models may refuse it (switch: `TRIBUNAL_JSON_MODE=0`).
