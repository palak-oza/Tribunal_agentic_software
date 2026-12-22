# Turn 2 — prompts, LLM client and workflow

Date: 22 Dec 2026 · Plan: `docs/session-plans/turn-02.md` · Accepted by: Palak Oza
Agent: Claude (Anthropic), directed through the plan.

## Intent and specification
A run is 4 separate advocate calls, then 3 separate judge calls, and any failure is loud. Criteria: S2, S3, S4, S7.

## Context loaded
`CLAUDE.md`, `docs/lessons-learned.md`, `case/TRB-JS-001/judges/CLAUDE.md`, `docs/SPEC.md` §2, §3, §7.

## Work
- `app/prompts.py` — builds each prompt fresh from the panel; format stated at head and foot (lesson #1).
- `app/llm.py` — `LLMClient` protocol; `OpenRouterClient` turns timeouts, HTTP errors and empty answers into `LLMError`
  with a message a stranger can read. The key is never included in an error.
- `app/workflow.py` — advocates concurrently, then judges concurrently; 1 retry on malformed output only
  (provider errors are not retried); `failed` runs carry `verdicts = None`.
- `tests/fakes.py` records every prompt sent; `tests/test_workflow.py` (12 tests).

## Verification
- `python -m pytest -q` → 45 passed.
- Isolation tests search the exact prompts sent (lesson #2): another judge's profile heading, name-as-author and lens
  must be absent; all 4 advocate arguments must be present.
- Mutation check: temporarily added every judge profile to each judge's prompt → `test_each_judge_sees_all_arguments_and_no_other_judge`
  failed (1 failed, 11 passed). Reverted → 45 passed. The test checks intent, not the code's own flag.
- Failure paths tested: malformed verdict twice, missing verdict key, advocate timeout (no judge is called),
  provider HTTP 502. Each ends in `failed`, names stage and agent, and has no verdicts.

## Not yet verified
- No real OpenRouter call yet (needs Palak's key). To do in turn 3 manual check.

## Plan vs. actual
Matched. Added one decision not in the plan: provider errors are not retried (only malformed output is),
so a failing provider fails fast. Recorded in SPEC §9.
