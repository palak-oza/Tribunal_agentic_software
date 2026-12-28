# CLAUDE.md — context for the coding agent

Read this at the start of every session. It is the project's memory between sessions. Keep it lean.

## What this project is

The Tribunal: a FastAPI web app in which 4 advocate agents and 3 judge agents (LLM calls via OpenRouter)
examine case TRB-JS-001 — was Jon Snow justified in killing Daenerys Targaryen? — and the user sees
3 separate, reasoned verdicts. The final judgment stays with the user. Deployed on Render (`render.yaml`).
It comes in 2 versions in the same app: version 1, one LLM plays all 7 participants; version 2, a different LLM for
each of the 7. Everything else is identical in both versions.

## Rules that must never break

1. **Never combine the verdicts.** No vote, majority, count, score, summary or consensus, in code or UI.
   Reason: a combined verdict hands the user an answer to accept, which defeats the project's purpose.
2. **Never write a verdict value in code.** If an output fails validation, the run fails and shows as failed.
   Reason: a silent default verdict looks like a real result and nobody notices it.
3. **A judge never sees another judge's profile or ruling.** Each agent call is built fresh in `app/prompts.py`.
4. **Never commit a secret.** The OpenRouter key lives only in `.env` (git-ignored) and in Render's settings.
5. **The two versions differ only in the models.** Never give a version its own prompts, gates or formats.
   Reason: the course defines version 2 as the same Tribunal with 7 LLMs; any other difference spoils the comparison.
6. **Never weaken a gate to make a run pass.** Validators and the copy check (S11) only accept or reject; a failing
   real run means the prompt or the model changes, not the gate. Reason: a gate that bends is decoration.

## Where things are

- Specification (what to build, success criteria S1–S10): `docs/SPEC.md` — read the criteria for your task.
- Framing and out-of-scope list: `docs/framing.md`.
- Case material (agents are data, not code): `case/TRB-JS-001/`. Working on judges? Also read
  `case/TRB-JS-001/judges/CLAUDE.md`.
- Lessons from earlier corrections: `docs/lessons-learned.md` — read before every task.
- Audit trail, one file per build turn: `docs/audit/`. Every run, exported with `python -m app.export_runs`:
  `docs/audit/runs/`. Real-run manual reviews: `turn-05-real-run.md`.
- Prompts are built only in `app/prompts.py`; binding profile rules go at the head and the foot (lesson #4).
- Model access only through `app/llm.py`. Which model plays whom: `models.json` (read by `app/versions.py`).
  Since turn 14 the models are normal paid models (Palak's credit; free models were too slow or rate-limited).
  After any change to `models.json`, run `python -m app.check_models` (fails on a missing model, shows prices)
  and record the change and its reason in the audit.
- Deployment steps: `docs/deploy.md`.

## Standards and processes

- Run the tests: `python -m pytest -q`. All must pass before you report a task as done.
- Run the app: `uvicorn app.main:app --reload`, then open http://127.0.0.1:8000.
- Each turn: write the session plan in `docs/session-plans/`, Palak commits it, then work on a branch `turn-NN`;
  merge into `main` only after the tests pass and the turn's audit note lists what was verified (no gate, no merge).
- Do not add a dependency without saying why in the plan. Current dependencies: `requirements.txt`.

## Code quality

- Python 3.11+, type hints, small functions. Standard library `sqlite3`; no ORM. Plain HTML/CSS/JS front end.
- All model access goes through `LLMClient` in `app/llm.py`. Tests use the scripted fake; tests never call the network.
- A test must check the intent in the spec (for example, search the prompt actually sent), not a flag the code sets.

## Problem-solving heuristics

- If your output is confidently wrong, check the specification for a missing reason or criterion and say so.
- If a fix causes a new fault twice in a row, stop, return to the last commit and restate the fault.
- Prefer removing confusing code or context over adding a new rule.

## Collaboration protocol

- Palak decides scope and accepts work. Propose changes to `docs/SPEC.md`; do not edit it silently.
- When you report done, list: files changed, tests added, criteria (S#) now met, anything not verified.
- At the end of every turn, review this file: strike what is stale, fix what drifted, add what is missing.
- When corrected, add the rule the correction implies to `docs/lessons-learned.md`.
