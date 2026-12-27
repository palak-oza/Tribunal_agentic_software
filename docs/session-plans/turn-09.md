# Session plan — turn 9: gentle with free-model rate limits

Agent: Claude (Anthropic), directed by Palak Oza.

Why: the first real run on free models (27 Dec 2026) failed: "Jon Snow failed while the advocates argued: The model
provider is rate-limiting requests (HTTP 429)". The app sent 4 calls at once to one free model and retried only once,
after 3 seconds. The failure was shown correctly as a failure; the aim is fewer such failures, never a hidden one.

Criteria targeted: S7 (failure paths), S2 (still advocates before judges, each alone).

Changes:
- `app/llm.py` — on HTTP 429/502/503, up to 3 retries, waiting 5, 15, 30 seconds, or what `Retry-After` asks (at most
  60 s); OpenRouter's own short error reason is added to the failure message, with the API key removed.
- `app/workflow.py` — at most `TRIBUNAL_MAX_PARALLEL` calls at once (default 2); order and isolation unchanged.
- tests; `docs/SPEC.md` v1.6; `.env.example`; audit.

Out of bounds: prompts, gates, formats, models, interface.
Milestone: tests pass; real runs of both versions complete on free models.
