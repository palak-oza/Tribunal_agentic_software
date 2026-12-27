# Turn 6 — hold the agents to their profiles

Date: 23 Dec 2026 · Plan: `docs/session-plans/turn-06.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## Intent and specification
The manual review of real run 7c75673540be (`turn-05-real-run.md`) found that every check passed while the reasoning
did not meet the profiles. This turn makes the profiles binding and adds a machine gate for the one fault a machine can
see (copying). Spec v1.3: new criterion S11; judges may use their own model.

## Context loaded
`CLAUDE.md`, `docs/lessons-learned.md`, `case/TRB-JS-001/judges/CLAUDE.md`, `docs/SPEC.md`, `turn-05-real-run.md`
(the manual review), the profiles in `case/TRB-JS-001/`.

## Work
- `app/case_loader.py` — reads each profile's labelled sections (Must admit, Must not, Main focus, Questions ...).
- `app/prompts.py` — a block of binding rules at the head and the foot of every system prompt:
  advocates must concede at least 2 "must admit" points and keep their "must not" rules; judges must judge only
  through their own lens, name a principle from their profile, answer their own questions, write in their own words,
  and keep their limits; everyone must start a prediction with "Guess:". Profiles and output format are unchanged.
- `app/copycheck.py` (new) — finds a run of 12+ words a judge shares with one advocate, ignoring charge-sheet text.
- `app/workflow.py` — the copy check is part of the judge gate: 1 retry with the reason, then the run fails loudly.
  Judges can run on their own client.
- `app/llm.py`, `app/main.py` — `TRIBUNAL_JUDGE_MODEL` (falls back to `TRIBUNAL_MODEL`).
- Tests: `tests/test_copycheck.py` (6, with real text from run 7c75673540be), `tests/test_prompts.py` (3),
  4 more in `tests/test_workflow.py` and `tests/test_llm.py`.

## Verification
- `python -m pytest -q` → 92 passed.
- Calibration of the copy check on the real run: Judge B shared a 19-word run with Jon Snow (copy); Judge A's longest
  shared run with any advocate was 8 words (a restated claim, accepted in the manual review). A first threshold of 8
  flagged Judge A, so the threshold was set to 12. Tested at the edge: 11 words pass, 12 are refused.
- Real Judge B text is refused; real Judge A text passes; quoting the charge sheet passes.
- Mutation check: disabling the copy gate → 2 workflow tests failed. Restored → 92 passed.
- Isolation still holds: a judge's prompt contains its own lens and questions and no other judge's (test_prompts).

## Context maintenance
`CLAUDE.md` had not been reviewed since turn 3 (module 11: review it at the commit point of every turn). Updated:
deployment, model settings, where prompts and binding rules live, rule 5 (never weaken a gate to make a run pass),
branch-per-turn workflow, and an end-of-turn review step. `case/TRB-JS-001/judges/CLAUDE.md` now names the binding
rules and the copy check.

## Process change from turn 7
To make "commit before every agent run" true in practice and not only on paper: the plan of each turn is sent and
committed first; the work is done on a branch `turn-NN` and merged into `main` only after its tests and audit note.

## Not yet verified
- Whether the binding rules change what a real model writes. To check: 2–3 real runs by Palak, compared with run
  7c75673540be on the 5 faults of the manual review (copying, lens, guesses as facts, must-admit points, labels).
- How often the copy gate fails a real run. If most runs fail on it, it becomes a warning instead of a gate
  (stop-and-check rule in the plan).
- Whether a stronger judge model is needed (`TRIBUNAL_JUDGE_MODEL`).
