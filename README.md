# The Tribunal

A web application in which a panel of language-model agents examines one hard decision — whether Jon Snow
was justified in killing Daenerys Targaryen (case **TRB-JS-001**, HBO's *Game of Thrones* to S8E6) — and returns
separate, reasoned verdicts. **The verdicts are never combined. The final judgment stays with the user.**

Course project for *Agentic Software Engineering* (Plaksha University, MSAI 2026/27), built by directing a coding agent.
Which agent did each turn, and how each was verified, is recorded in `docs/audit/`.

## How it works

1. You submit a charge sheet (pre-filled with TRB-JS-001; editable, one `## Field` heading per field).
2. 4 advocates argue, each alone on the same charge sheet: Jon Snow and Tyrion Lannister (defence),
   Daenerys Targaryen and Grey Worm (prosecution).
3. 3 judges rule, each alone, on the charge sheet and all 4 arguments: Judge A (Duty and Right, Kant),
   Judge B (Harm and Liberty, Mill), Judge C (Power and Responsibility, Arendt). No judge sees another's ruling.
4. You see the 3 verdicts side by side with their reasons, then the 4 arguments.
   If any call fails or returns a malformed answer, the run is shown as **failed**, with no verdicts.

## Run it locally

Requires Python 3.11+ and an [OpenRouter](https://openrouter.ai) API key.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # then put your key in .env (never commit it)
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 and press **Convene the tribunal**. A run makes 7 model calls and takes about a minute.

Settings (in `.env`): `OPENROUTER_API_KEY` (required), `TRIBUNAL_MODEL` (any OpenRouter model id, default
`openai/gpt-4o-mini`), `TRIBUNAL_TIMEOUT` (seconds per call, default 90), `TRIBUNAL_MAX_TOKENS` (default 1500),
`TRIBUNAL_JSON_MODE` (default 1), `TRIBUNAL_DB` (SQLite path, default `data/tribunal.sqlite3`).

## Deploy

The app deploys as a free Render web service from `render.yaml`. Step by step: `docs/deploy.md`.

## Run the tests

```bash
python -m pytest -q
```

The tests never call the network; they use a scripted fake model that records every prompt sent.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/case` | Default charge sheet, question and panel |
| POST | `/api/runs` | Body `{"charge_sheet": "..."}`. 202 `{id}`, or 422 `{errors}` naming each missing field |
| GET | `/api/runs/{id}` | Status and progress; arguments and verdicts only when `complete`; `failure` when `failed` |
| GET | `/api/runs/{id}/record` | Full record for audit: every prompt, raw response, token usage and error |
| GET | `/healthz` | Health check for the host |

## Repository map — the audit trail

| What | Where |
|---|---|
| Framing (problem, stakeholders, definition of done, out of scope) | `docs/framing.md` |
| Specification (goal, success criteria S1–S10, architecture, validation, pitfalls, interface) | `docs/SPEC.md` |
| Context file for the agent (loaded by OpenCode via `opencode.json`) | `CLAUDE.md`, `case/TRB-JS-001/judges/CLAUDE.md` |
| Lessons learned from corrections | `docs/lessons-learned.md` |
| Session plan for each build turn | `docs/session-plans/` |
| What each turn did and how it was verified | `docs/audit/` |
| Case material: charge sheet, advocate and judge profiles, formats | `case/TRB-JS-001/` |

## Status

Checkpoint (22 Dec 2026): specification, context file and the first build turns (validators, workflow, API and
interface). Turn 4: hardened against real provider failures, token usage recorded, deploy config; 79 tests passing.
Next: deploy, real runs on OpenRouter, final verification (final, 24 Dec 2026).
