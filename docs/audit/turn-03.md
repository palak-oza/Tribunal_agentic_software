# Turn 3 — storage, API and interface

Date: 22 Dec 2026 · Plan: `docs/session-plans/turn-03.md` · Accepted by: Palak Oza
Agent: Claude (Anthropic), directed through the plan.

## Intent and specification
A user can submit a charge sheet and see the protocol, or the failure. Criteria: S1 (API), S7 (UI), S8, S9, S10; SPEC §6.

## Context loaded
`CLAUDE.md`, `docs/lessons-learned.md`, `docs/SPEC.md` §2, §3, §6.

## Work
- `app/storage.py` — SQLite, one row per run with the full record as JSON.
- `app/main.py` — `create_app()` with an injectable client factory; runs execute as a background task; the run status
  endpoint returns verdicts only for `complete` runs; `/record` returns every prompt and raw response.
  A missing key fails the run visibly instead of crashing.
- `app/static/` — one text area, one button, stage progress, failure panel, 3 verdict columns side by side,
  arguments grouped by side. All verdict words are styled alike: no colour that suggests a majority.
- `tests/test_api.py` (11 tests). `README.md` now says how to run the project and maps the audit trail.

## Verification
- `python -m pytest -q` → 56 passed.
- Visual check in headless Chrome with the scripted fake client (screenshots in `img/`):
  - `turn-03-complete.png` — 3 verdicts side by side (A and C JUSTIFIED, B NOT JUSTIFIED), each with its lens, principle,
    reasons, objection and doubt; the line "The tribunal does not combine these verdicts. The judgment is yours."
  - `turn-03-failed.png` — Judge C returned malformed output twice: red failure panel naming Judge C and the reason;
    no verdicts shown.
  - `turn-03-invalid.png` — charge sheet with only a Case ID: all 8 missing fields named; no run started.
- Found by looking and fixed in this turn: after a run, the result sat below the charge sheet out of view.
  The page now scrolls to the protocol or the failure panel.
- Key leak checks: a test key set in the environment does not appear in any API response; `git grep` finds no
  OpenRouter key in the repository.

## Not yet verified
- A real run on OpenRouter (needs Palak's key in `.env`): record model id, run id, duration and any malformed
  output here before the final. Open decision SPEC §8: which model.
- Deployment (final).
