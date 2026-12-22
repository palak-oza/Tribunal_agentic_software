# Session plan — turn 1: inputs and output formats

Goal: the parts that decide what counts as valid, before any model is called.
Criteria targeted: S1 (charge sheet validation, parser level), S5, S6.

Files the agent may touch:
- `app/__init__.py`, `app/case_loader.py` — read `case/TRB-JS-001/` into a Panel
- `app/charge_sheet.py` — parse `## Field` sections, list missing required fields
- `app/formats.py` — parse JSON (allow a ```json fence), validate advocate and judge outputs, return errors
- `tests/test_charge_sheet.py`, `tests/test_formats.py`, `tests/conftest.py`
- `requirements.txt`

Out of bounds this turn: any network call, the workflow, the API, the UI.

Stop and check with Palak if: a format rule in SPEC §4 is ambiguous; a new dependency seems needed.
Milestone: `python -m pytest -q` passes; every rule in SPEC §4.2/§4.3 has a failing-input test.
