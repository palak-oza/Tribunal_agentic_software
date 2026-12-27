# Session plan — turn 8: free models for both versions

Agent: Claude (Anthropic), directed by Palak Oza.

Why: Palak wants the Tribunal to run at no cost. Both versions move to OpenRouter's free models (ids ending in `:free`),
taken from OpenRouter's own free-models collection page (read 26 Dec 2026), not from memory.

Criteria targeted: S12 (two versions) unchanged in meaning; S7 (failure paths of free endpoints).

Changes:
- `models.json` — version 1: one free model for all 7; version 2: 7 different free chat models.
- `app/llm.py` — if a provider refuses JSON mode (HTTP 400), repeat that call once without it; default answer cap
  raised to 4000 tokens, because several free models reason before answering and the cap costs nothing now.
- `app/check_models.py` — also reports each model's price and fails if any configured model is not free.
- `render.yaml`, `.env.example` — no longer set `TRIBUNAL_MODEL`, which would replace version 1's free model with a
  paid one.
- tests; `docs/SPEC.md` v1.5; README, deploy guide, context file, audit.

Out of bounds: prompts, gates, formats, interface.
Stop and check with Palak if: fewer than 7 different free chat models are available.
Milestone: tests pass; `python -m app.check_models` on Palak's laptop shows all FOUND and FREE; real runs of both versions.
