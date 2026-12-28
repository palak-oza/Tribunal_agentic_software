# Session plan — turn 14: normal paid models for both versions

Agent: Claude (Anthropic), directed by Palak Oza.

Why: on the free models, version 1 completed once but took 6.7 minutes (97,464 tokens, mostly hidden reasoning), and
no version 2 run has completed: Tyrion's model (Gemma 4 26B, free) was rate-limited upstream at Google AI Studio on
every attempt (27–28 Dec). The final deadline is Tue 29 Dec, 23:55. Palak has an OpenRouter key with $5 of credit and
decided to use normal (non-reasoning) paid models.

Changes:
- `models.json` — version 1: openai/gpt-4o-mini for all 7 (13 s, 19,230 tokens in run 7c75673540be); version 2: 7 cheap
  non-reasoning models from 7 different companies.
- `app/check_models.py` — a paid model is no longer a failure: each model is shown FOUND or MISSING with its price per
  million tokens; a missing model or a broken version still fails.
- `CLAUDE.md` — the "only free models" rule is replaced by "every model change is recorded and checked".
- `docs/deploy.md` — Hugging Face Docker Spaces may no longer be free (2026 survey); key update steps for Render.
- tests, SPEC v1.11, README, `.env.example`, audit.

Out of bounds: prompts, gates, formats, interface. The retries, JSON-mode fallback and copy warning stay.
Milestone: `python -m app.check_models` shows all FOUND; one complete run of each version on Palak's laptop and on Render.
