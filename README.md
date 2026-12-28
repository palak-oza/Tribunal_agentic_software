# The Tribunal

A web application in which a panel of language-model agents examines one hard decision — whether Jon Snow
was justified in killing Daenerys Targaryen (case **TRB-JS-001**, HBO's *Game of Thrones* to S8E6) — and returns
separate, reasoned verdicts. **The verdicts are never combined. The final judgment stays with the user.**

It comes in **2 versions** in the same app. You pick one for each run:

| Version | Who plays the 7 participants |
|---|---|
| 1 | The same LLM plays all 4 advocates and all 3 judges |
| 2 | Each of the 7 participants is played by a different LLM |

Everything else (charge sheet, profiles, sequence, output formats, checks) is the same in both. The models are set in
`models.json`; each run records which model played whom. The models are normal, cheap OpenRouter models: version 1
uses openai/gpt-4o-mini for all 7; version 2 uses 7 models from 7 companies. A run costs a fraction of a US cent to a
few cents and takes well under a minute.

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

Open http://127.0.0.1:8000, choose version 1 or 2, and press **Convene the tribunal**. The run plays out in an
illustrated courtroom; the side panel holds the full record of every answer. A run makes 7 model calls.

Before running, check that every model still exists on OpenRouter, and see its price (no key needed):

```bash
python -m app.check_models
```

Settings (in `.env`): `OPENROUTER_API_KEY` (required), `TRIBUNAL_MODEL` (any OpenRouter model id, default
replaces version 1's model from `models.json`), `TRIBUNAL_TIMEOUT` (seconds per call, default 180), `TRIBUNAL_MAX_TOKENS` (default 16000), `TRIBUNAL_REASONING` (default low),
`TRIBUNAL_JSON_MODE` (default 1), `TRIBUNAL_DB` (SQLite path, default `data/tribunal.sqlite3`).

## Deploy (free)

Render from `render.yaml`, Hugging Face Spaces or any Docker host from the `Dockerfile`, buildpack hosts from the
`Procfile`. Step by step: `docs/deploy.md`.

## Log every run in the audit trail

```bash
python -m app.export_runs
```

Writes `docs/audit/runs/runs-log.md` (one row per run: version, status, models, time, tokens, each judge's verdict,
the reason of any failure) and one full JSON record per run. Run it after each session of runs, then commit.
Runs made on the deployed app are kept only until it restarts; save them with
`python -m app.export_runs --from https://tribunal-rda8.onrender.com` (writes `runs-log-deployed.md`).

## Run the tests

```bash
python -m pytest -q
```

The tests never call the network; they use a scripted fake model that records every prompt sent.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/case` | Default charge sheet, question, panel, and the models of both versions |
| POST | `/api/runs` | Body `{"charge_sheet": "...", "version": 1}` (version 1 or 2). 202 `{id, version}`, or 422 `{errors}` |
| GET | `/api/runs` | Recent runs: version, status, time, tokens and each judge's own verdict |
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
| Every run: log table and full records | `docs/audit/runs/` |
| Case material: charge sheet, advocate and judge profiles, formats | `case/TRB-JS-001/` |

## Status

Checkpoint (22 Dec 2026): specification, context file and the first build turns (validators, workflow, API and
interface). Turn 4: hardened against real provider failures, token usage recorded, deploy config. Turn 5a: first real run. Turn 6: agents held to their profiles; judges that copy an advocate are refused. Turn 7: two versions (one model, or 7 different models). Turns 8–13: free models, rate-limit handling, run log, courtroom interface, free hosting. Turn 14: normal paid models (free ones were too slow or rate-limited); 138 tests passing.
Next: real runs of both versions, deploy, final verification (final: Tue 29 Dec 2026, 23:55).
