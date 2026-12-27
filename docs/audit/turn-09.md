# Turn 9 — gentle with free-model rate limits

Date: 27 Dec 2026 · Plan: `docs/session-plans/turn-09.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## What happened
First real run on the free models (version 1, all 7 participants on `z-ai/glm-5.3:free`, 27 Dec 2026) failed:
"Jon Snow failed while the advocates argued: The model provider is rate-limiting requests (HTTP 429). Wait a minute
and run again." No verdicts were shown, so S7 held: the failure looked like a failure. Cause: 4 advocate calls went
to the same free model at once, and a 429 got only 1 retry after 3 seconds.

Also found while applying turns 7 and 8: both were sent in a zip with the same name, and the turn 8 zip held only the
files changed since turn 7, so turn 7's files never reached Palak's folder (`No module named 'app.versions'`). Fixed by
sending the complete project in every zip from now on.

## Work
- `app/llm.py` — on 429/502/503, up to 3 retries after 5, 15 and 30 s, or the provider's `Retry-After` (max 60 s);
  failures now include OpenRouter's own short reason (message, provider, raw), with any key removed.
- `app/workflow.py` — at most `TRIBUNAL_MAX_PARALLEL` calls at once (default 2). Advocates still all finish before any
  judge starts; each call is still built and validated alone.
- Page hint: a run on free models takes 1–3 minutes. Spec v1.6, `.env.example`, lessons #9.

## Verification
- `python -m pytest -q` → 123 passed (5 new).
- Pauses measured with a patched sleep: 5 s, 15 s, then the provider's `Retry-After` of 7 s; a `Retry-After` of 600 s is
  capped at 60 s.
- The provider's reason appears in the message, and a key placed inside it is replaced by "[key removed]".
- The parallel limit is measured, not assumed: a fake client records the most calls in flight at once: 2 by default,
  4 with a limit of 4, 1 with `TRIBUNAL_MAX_PARALLEL=1`, and the order stays 4 advocates then 3 judges.

## Follow-up run (same day) and model change
With turn 9 in place, version 1 failed again, now with the provider's own reason shown, as intended:
"Jon Snow failed while the advocates argued: ... (HTTP 429) — OpenRouter says: Provider returned error · Decart ·
z-ai/glm-5.3:free is temporarily rate-limited upstream." So the limit was the model's upstream provider, not Palak's
account or the app's request rate. Decision: remove GLM 5.3 from both versions.

| Participant | Version 1 | Version 2 |
|---|---|---|
| all 7 (version 1) | nvidia/nemotron-3.5-super-vl:free | — |
| Jon Snow | | nvidia/nemotron-3.5-super-vl:free |
| Tyrion Lannister | | google/gemma-4-26b-a4b-it:free |
| Daenerys Targaryen | | nvidia/nemotron-3.5-lightning:free |
| Grey Worm | | recursive/flint-v1.1:free |
| Judge A | | nvidia/nemotron-3-ultra-550b-a55b:free |
| Judge B | | nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free |
| Judge C | | particle-ai/particle-1:free |

Version 1 uses the most-used free model on OpenRouter's free-models page, served by NVIDIA itself. Version 2 still has
7 different models, all free; Flint 1.1 (a coding-agent model) is the only free chat model left that was not used.

## Not yet verified
- Real runs of both versions on free models after this change. If version 1 still fails on 429, the reason in the
  message will say whether it is the model's upstream limit (then change version 1's model) or the account's daily
  free cap (then wait for the next day).
