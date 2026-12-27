# Turn 7 — two versions of the Tribunal

Date: 23 Dec 2026 · Plan: `docs/session-plans/turn-07.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## Intent and specification
The teacher clarified a requirement the first asset pack did not state. The updated pack (read on the My program page,
23 Dec 2026) adds one paragraph, "Two versions": version 1, the same LLM plays all 7 participants; version 2, each of
the 7 is played by a different LLM; everything else is the same (charge sheet, profiles, sequence, output formats).
The rest of the pack was compared line by line with `case/TRB-JS-001/` and is unchanged. The Projects page moves the
final deadline to Tue 29 Dec 2026, 23:55. Spec v1.4: new criterion S12; framing: definition-of-done item 7.

## Context loaded
`CLAUDE.md`, `docs/lessons-learned.md`, `docs/SPEC.md`, `docs/framing.md`, the updated asset pack, turn 6's model code.

## Work
- `models.json` — version 1's model and version 2's 7 models, one per participant, from 7 different providers.
- `app/versions.py` (new) — which model plays whom; version 2 is refused unless all 7 have a model and all 7 differ.
  `TRIBUNAL_MODEL` may replace version 1's model (so the deployed app can change it without a commit).
- `app/check_models.py` (new) — `python -m app.check_models` checks every id against OpenRouter's public model list.
- `app/workflow.py` — each participant is called on its own client; runs and calls record version and model.
- `app/main.py`, `app/storage.py` — `version` in `POST /api/runs` (default 1; others refused with 422 before any model
  call); version column, added to older databases automatically; `GET /api/runs` lists recent runs with each judge's
  own verdict; `/api/case` shows both versions' models or why a version is unavailable.
- `app/static/*` — a version choice above the button, the model under each participant's name, the version in the run line.
- Removed turn 6's `TRIBUNAL_JUDGE_MODEL`: it was neither version 1 nor version 2.
- Updated: `docs/SPEC.md` v1.4, `docs/framing.md`, `CLAUDE.md` (new rule 5: the versions differ only in the models),
  `README.md`, `docs/deploy.md`, `.env.example`.

## Verification
- `python -m pytest -q` → 115 passed (23 new).
- The "everything else the same" rule is tested, not assumed: for each participant, the system and user prompts of a
  version 1 run and a version 2 run are identical (`test_prompts_are_identical_in_both_versions`), and both versions
  return the same shape of protocol.
- Version 2: each of the 7 fake models received exactly one call, from its own participant.
- Refusals: version 3, a repeated model, a missing participant — each refused before any model client is made; version 1
  keeps working when version 2 is misconfigured.
- Mutation checks: making every participant use the first client → 3 tests failed; switching off the "7 different
  models" rule → 3 tests failed. Restored → 115 passed.
- An old database without the version column is upgraded, and its runs read as version 1.
- Visual check in headless Chrome with stand-in models (`img/turn-07-version-choice.png`,
  `img/turn-07-version-2-result.png`): both versions offered with their models; a version 2 result shows which model
  played each participant; the verdicts stay side by side.

## Process note
The plan for this turn was written first, but Palak chose to receive the plan and the work together in one package
and commit them in order (plan, then work), so the plan commit does not precede the agent's work in time.

## Not yet verified
- That the 7 model ids in `models.json` exist on OpenRouter today. They were chosen from Claude's knowledge, which can be
  out of date: run `python -m app.check_models` and replace any MISSING id before using version 2.
- Real runs of both versions (Palak, on her laptop), with a manual review of each, as in turn 5a.
- Whether every version 2 model follows the JSON format and passes the copy check; some providers may ignore
  JSON mode (switch: `TRIBUNAL_JSON_MODE=0`).
- Deployment.
