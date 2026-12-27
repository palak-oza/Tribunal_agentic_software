# Session plan — turn 7: two versions of the Tribunal

Agent: Claude (Anthropic), directed by Palak Oza.

Why: the teacher clarified a requirement (updated asset pack, "Two versions"; final deadline Tue 29 Dec 2026, 23:55).
Version 1: the same LLM plays all 7 participants. Version 2: each of the 7 participants is played by a different LLM.
Everything else is the same in both: charge sheet, profiles, sequence, output formats. Both versions live in the same
repository and the same deployed application.

Criteria targeted: new S12 (two versions), S9 (record which model played whom), definition of done item 7.

Design:
- `models.json` (repository root) — the model of version 1 and the 7 models of version 2, one per participant id.
  The app refuses to start a version 2 run unless all 7 participants have a model and the 7 are all different.
- The user picks the version for each run (default: version 1). The run records its version and each agent's model.
- Replaces turn 6's optional `TRIBUNAL_JUDGE_MODEL`, which was neither version.
- `python -m app.check_models` — asks OpenRouter's public model list whether every configured id exists.

Files the agent may touch:
- `models.json`, `app/versions.py` (new), `app/check_models.py` (new)
- `app/workflow.py`, `app/llm.py`, `app/main.py`, `app/storage.py`, `app/static/*`
- tests for each; `docs/SPEC.md` v1.4; `docs/framing.md`; `CLAUDE.md`; `case/TRB-JS-001/judges/CLAUDE.md`;
  `README.md`; `.env.example`; `docs/deploy.md`

Out of bounds: profiles, charge sheet, prompts' wording, output formats, gates (they stay the same in both versions).

Stop and check with Palak if: a version would need different prompts or gates; a model id cannot be verified.
Milestone: tests pass; then real runs of both versions on Palak's laptop, recorded in the audit.
