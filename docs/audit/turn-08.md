# Turn 8 — free models for both versions

Date: 26 Dec 2026 · Plan: `docs/session-plans/turn-08.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## Intent and specification
Palak decided the Tribunal must run at no cost. Both versions move to OpenRouter's free models. Spec v1.5.

## Source of the model choice
OpenRouter's free-models collection page (openrouter.ai/collections/free-models, read 26 Dec 2026) listed 15 `:free`
models; 5 of them are not chat models (decision, tool-call-only and scoring models) and were excluded. From the chat
models:

| Participant | Version 1 | Version 2 |
|---|---|---|
| Jon Snow | z-ai/glm-5.3:free | z-ai/glm-5.3:free |
| Tyrion Lannister | z-ai/glm-5.3:free | google/gemma-4-26b-a4b-it:free |
| Daenerys Targaryen | z-ai/glm-5.3:free | nvidia/nemotron-3.5-super-vl:free |
| Grey Worm | z-ai/glm-5.3:free | nvidia/nemotron-3.5-lightning:free |
| Judge A | z-ai/glm-5.3:free | nvidia/nemotron-3-ultra-550b-a55b:free |
| Judge B | z-ai/glm-5.3:free | nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free |
| Judge C | z-ai/glm-5.3:free | particle-ai/particle-1:free |

Reasons: GLM 5.3 for version 1 because a published December list marks it as supporting structured outputs, which
helps the JSON format. Not used: prime-intellect/intellect-4 (a published daily check reported frequent HTTP 429),
liquid/lfm-3-1.7b (1.7B parameters, too small for the judges' reasoning), recursive/flint-v1.1 (a coding-agent model).
Known limit: only free models were allowed, so 4 of the 7 in version 2 are NVIDIA Nemotron models. They are 4
different models, which meets "a different LLM for each participant", but the panel is less varied than with paid models.

## Work
- `models.json` — the table above.
- `app/llm.py` — on HTTP 400 with JSON mode on, the same call is sent once more without `response_format`; default
  answer cap 4000 tokens.
- `app/check_models.py` — reports FREE or PAID per model from OpenRouter's prices; fails on any paid model.
- `render.yaml` and `.env.example` no longer set `TRIBUNAL_MODEL`. Found while checking every config file: render.yaml
  would have replaced version 1's free model with the paid gpt-4o-mini on the deployed app (lesson #8).
- Updated `docs/SPEC.md` v1.5, `README.md`, `docs/deploy.md`, `CLAUDE.md`, `docs/lessons-learned.md`.

## Verification
- `python -m pytest -q` → 119 passed (4 new).
- The committed `models.json` is tested to contain only `:free` ids, in both versions.
- JSON-mode fallback: the repeated request is identical except for `response_format`; a second 400 fails in plain words;
  without JSON mode a 400 is not repeated.
- Mutation check: disabling the fallback → 2 tests failed. Restored → 119 passed.

## Not yet verified
- That these ids are still listed and still free on the day of use: `python -m app.check_models` on Palak's laptop.
- Real runs of both versions on the free models, and whether each follows the format and passes the copy check.
- Daily rate limits: a run makes 7 requests (more with retries).
