# Turn 12 — every run in the audit trail

Date: 27 Dec 2026 · Plan: `docs/session-plans/turn-12.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## Intent
Palak asked for an audit and log of all runs. Until now the full records sat only in the git-ignored local database;
the repository held only the runs quoted in turn notes (turn 5a, turns 9–10).

## Work
- `app/export_runs.py` (new) — `python -m app.export_runs` writes `docs/audit/runs/runs-log.md` (one row per finished
  run, newest first: when, version, status, models, seconds, tokens, each judge's own verdict, the failure's stage,
  agent and reason, or which judges carry a copy warning) and `docs/audit/runs/run-<id>.json` (the full record).
  Runs still in progress are skipped. Nothing is written if any record contains text that looks like an OpenRouter key.
- README section, SPEC v1.9 (S9), `CLAUDE.md`, audit index link.

## Verification
- `python -m pytest -q` → 135 passed (2 new).
- A complete and a failed run each get a row and a JSON file; the failed row carries stage, agent and reason; a judge
  with a copy warning is named; a running run is skipped; the log never combines verdicts.
- A record holding a key-like string stops the export and no file is written.

## To do by Palak
Run `python -m app.export_runs` on her laptop after each session of runs and commit `docs/audit/runs/`.
