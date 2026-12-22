# Session plan — turn 3: storage, API and interface

Goal: a user can submit a charge sheet in the browser and see the protocol or the failure.
Criteria targeted: S1 (API), S7 (UI), S8, S9, S10. Interface per SPEC §6.

Files the agent may touch:
- `app/storage.py` — SQLite: one row per run, full record as JSON
- `app/main.py` — FastAPI: `GET /api/case`, `POST /api/runs`, `GET /api/runs/{id}`, `GET /api/runs/{id}/record`, static files
- `app/static/index.html`, `app.js`, `style.css`
- `tests/test_api.py`, `README.md`

Out of bounds: deployment, model choice, prompt wording.
Stop and check with Palak if: the UI seems to need any summary of the verdicts; a run would need to block the request.
Milestone: tests pass; one manual run in the browser with the fake client and one with OpenRouter, recorded in the audit.
