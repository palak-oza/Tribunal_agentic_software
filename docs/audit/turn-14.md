# Turn 14 — normal paid models for both versions

Date: 28 Dec 2026 · Plan: `docs/session-plans/turn-14.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## Why
The record of the free models (turns 8–13, `docs/audit/runs/runs-log.md`):
- Version 1 (Nemotron 3.5 Super VL for all 7) completed once, run b2f918eb4337: 402.6 s, 97,464 tokens, judges
  A NOT JUSTIFIED · B JUSTIFIED · C NOT JUSTIFIED. Most of the tokens were hidden reasoning.
- Version 2 never completed: Tyrion Lannister's model, google/gemma-4-26b-a4b-it:free, was "temporarily rate-limited
  upstream" at Google AI Studio on every attempt (27 and 28 Dec), even after 3 retries over about a minute.
- The only fast run was the paid gpt-4o-mini run 7c75673540be (turn 5a): 12.7 s, 19,230 tokens.
With the final deadline on 29 Dec and an OpenRouter key with $5 of credit, Palak chose normal (non-reasoning) paid
models. Alternatives considered: backup lists of free models per participant (keeps 7 different models but still
slow and uncertain), Palak's own Google AI Studio key for Gemma (fixes one model only), fewer than 7 models in
version 2 (rejected: the asset pack and program page require 7 different LLMs).

## Models
| Participant | Version 1 | Version 2 |
|---|---|---|
| Jon Snow | openai/gpt-4o-mini | openai/gpt-4o-mini |
| Tyrion Lannister | openai/gpt-4o-mini | anthropic/claude-haiku-5.5 |
| Daenerys Targaryen | openai/gpt-4o-mini | google/gemini-2.5-flash-lite |
| Grey Worm | openai/gpt-4o-mini | meta-llama/llama-3.3-70b-instruct |
| Judge A | openai/gpt-4o-mini | mistralai/mistral-small-3.1-24b-instruct |
| Judge B | openai/gpt-4o-mini | qwen/qwen-2.5-72b-instruct |
| Judge C | openai/gpt-4o-mini | deepseek/deepseek-chat |

Version 2's 7 models come from 7 companies, which makes the comparison with version 1 more meaningful than the free
panel (4 NVIDIA models). The ids were chosen from Claude's knowledge and must be confirmed by `check_models`.

## Work
- `models.json` as above.
- `app/check_models.py` — a paid model is allowed and shown with its price per million tokens; only a missing model or
  a broken version fails.
- `CLAUDE.md`, `docs/SPEC.md` v1.11, `README.md`, `.env.example`, `docs/deploy.md` (key update on Render; Hugging Face
  Docker Spaces may no longer be free), lessons #15.

## Verification
- `python -m pytest -q` → 138 passed (2 tests rewritten for the new rule: a paid model is shown with its price and
  passes; the committed `models.json` has one model in version 1 and 7 models from 7 companies in version 2).

## Check on Palak's laptop and corrections
`python -m app.check_models` (28 Dec 2026): 12 of 14 FOUND with prices; `anthropic/claude-3.5-haiku` and
`google/gemini-2.0-flash-001` MISSING (retired). Palak listed OpenRouter's current Anthropic and Google models with
prices; replaced by the cheapest normal (non-batch) ones: `anthropic/claude-haiku-5.5` ($0.10 / $0.50 per 1M) and
`google/gemini-2.5-flash-lite` ($0.10 / $0.40 per 1M). `:batch` variants were left out: they are for batch jobs, not
live calls.
Also: the default reasoning setting moved from "low" to "default" (leave thinking to the model). "low" was right for
the free thinking models, but on Claude and Gemini a reasoning setting switches thinking on, which is slower and
costs more. `check_models` now flags a reasoning setting other than default. Spec v1.11 updated.

## Runs of the deployed app reach the audit trail
Render keeps runs in `/tmp`, wiped on every restart, so runs made on the live app were not in the repository.
`python -m app.export_runs --from <address>` now reads every finished run from the deployed app's API and writes
`docs/audit/runs/runs-log-deployed.md` plus one JSON record per run (test added; 139 tests).

## Not yet verified
- `python -m app.check_models` on Palak's laptop (are all 7 ids still on OpenRouter?).
- A complete real run of each version, locally and on Render, then `python -m app.export_runs`.
