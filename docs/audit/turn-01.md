# Turn 1 — charge sheet and output validators

Date: 22 Dec 2026 · Plan: `docs/session-plans/turn-01.md` · Accepted by: Palak Oza
Agent: Claude (Anthropic), directed through the plan below. From turn 2 of the final build, turns are run in OpenCode.

## Intent and specification
What counts as valid input and output, before any model is called. Criteria: S1 (parser level), S5, S6.

## Context loaded
`CLAUDE.md`, `docs/lessons-learned.md`, `docs/SPEC.md` §4 and §7.

## Work
- `app/case_loader.py` — loads `panel.json` and profiles; refuses a panel that is not 2+2 advocates and 3 judges.
- `app/charge_sheet.py` — parses `## Field` sections; names every missing or empty required field; fixes allowed verdicts.
- `app/formats.py` — JSON extraction (fence allowed, prose refused); advocate and judge validators. They only accept
  or reject: no repair, no default values.
- Tests: `tests/test_charge_sheet.py` (6), `tests/test_formats.py` (27).

## Verification
- `python -m pytest -q` → 33 passed.
- Checked against intent, not code: the verdict tests try lower case, underscores, a trailing full stop, `None` and a
  missing key; each must raise. The closing limit is tested at 120 (passes) and 121 (fails).
- Checked by reading: no code path in `formats.py` assigns a value to `verdict`.

## Plan vs. actual
Matched the plan. No new dependency beyond `requirements.txt`.
