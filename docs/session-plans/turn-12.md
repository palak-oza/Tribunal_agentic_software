# Session plan — turn 12: every run in the audit trail

Agent: Claude (Anthropic), directed by Palak Oza.

Why: Palak asked for an audit and log of all runs. The full record of each run (prompts, raw answers, errors, timings,
models) exists only in the local SQLite file `data/tribunal.sqlite3`, which is git-ignored, so the repository's audit
trail held only the runs quoted in turn notes.

Change: `python -m app.export_runs` writes, from the local database,
- `docs/audit/runs/runs-log.md` — one row per run: when, version, status, models, seconds, tokens, each judge's own
  verdict (never combined), and for a failed run the stage, agent and reason;
- `docs/audit/runs/run-<id>.json` — the full record of each run.
It refuses to write anything if a record contains text that looks like an OpenRouter key (S10).

Files: `app/export_runs.py` (new), `tests/test_export_runs.py` (new), README, SPEC v1.9 (S9), CLAUDE.md, audit.
