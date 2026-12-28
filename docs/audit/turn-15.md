# Turn 15 — strict JSON answers

Date: 28 Dec 2026 · Plan: `docs/session-plans/turn-15.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## What happened
A version 2 run on the deployed app failed: "Judge A failed while the judges ruled: Malformed output: Output is not a
single JSON object: Unterminated string starting at ...". Judge A is played by mistralai/mistral-small-3.1-24b-instruct
in version 2. Both attempts returned JSON that broke off inside a text value. The validator behaved as specified (S6,
S7): it rejected both and the run failed instead of showing an invented verdict.

Palak asked whether Pydantic should have caught this. Pydantic checks the request the browser sends to the app; the
model's answer is checked by `app/formats.py`, and that check did catch it. No validator can turn a cut-off answer
into a ruling, so the fix is to make such answers rarer and their cause visible.

## Work
- `app/formats.py` — `ADVOCATE_SCHEMA` and `JUDGE_SCHEMA`, the same shapes the validators accept (verdict as an enum of
  the 2 allowed values); counts stay with the validators.
- `app/llm.py` — with JSON mode on and a schema given, the request asks for strict structured output
  (`response_format: json_schema`); on HTTP 400 it is repeated without the optional settings. `Completion` carries the
  model's `finish_reason`. Removed 3 helper methods that an earlier edit (turn 9–10) had copied into the `LLMClient`
  interface by mistake; they were never called there.
- `app/workflow.py` — each call sends its role's schema; a malformed answer's error adds "(the model stopped with '…')"
  when the stop was not normal.
- SPEC v1.12, lessons #16.

## Verification
- `python -m pytest -q` → 145 passed (6 new).
- The schemas' required keys equal what the validators return, and extra keys are not allowed.
- A cut-off judge answer with `finish_reason: length` fails the run with "Unterminated string … (the model stopped with
  'length')".
- A provider that refuses the schema (HTTP 400) is asked again without it.
- Mutation check: sending no schema → 1 test failed. Restored → 145 passed.

## Not yet verified
- Whether Mistral Small 3.1's provider honours the schema. If Judge A still breaks off, the new message says why; the
  next step is to replace Judge A's model with another company's model not yet in version 2.
