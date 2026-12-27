# Turn 11 — the copy check becomes a visible warning

Date: 27 Dec 2026 · Plan: `docs/session-plans/turn-11.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## What happened
With the stale `.env` fixed (turn 10), a real version 1 run (all 7 on Nemotron 3.5 Super VL) passed all 4 advocates for
the first time on free models, then failed at Judge A: "Malformed output: the ruling repeats the wording of Jon Snow
("daenerys was unarmed and not attacking jon when he stabbed her he ..."); Grey Worm ("guess if jon had publicly
charged her or tried to restrain her ...")".

## Judgment
The shared runs are a restated fact and a "Guess: if Jon had ..." line, which turn 6's binding rules require from every
agent. In version 1 one model writes all 7 parts, so shared wording is expected and is not the fault the check was
built for (judges B and C reusing Jon Snow's argument in run 7c75673540be). Turn 6's plan named this case: if real runs
fail on the copy check, it becomes a warning, not a gate. Palak decided the Tribunal must work now. The threshold stays
at 12 words; the check still sends a copying ruling back once.

## Work
- `app/workflow.py` — on the last attempt, a ruling that still repeats an advocate is kept and gets `copy_warning`;
  format faults (verdict, reasons, shape) still fail the run.
- `app/static/*` — the warning is shown in that judge's column, marked, with a note that it was asked to rewrite.
- `docs/SPEC.md` v1.8 (S11), `case/TRB-JS-001/judges/CLAUDE.md`, lessons #13.

## Verification
- `python -m pytest -q` → 133 passed (3 new, 1 rewritten).
- A judge copying twice: the run completes, only that judge has `copy_warning`, naming Jon Snow; the second request
  carried the "own words" reason.
- A judge that rewrites after the first rejection carries no warning.
- A judge with a malformed verdict twice still fails the run: only the copy check was relaxed.

## Not yet verified
- A complete real run of both versions on the free models.
