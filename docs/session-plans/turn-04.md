# Session plan — turn 4: ready for real models and for deployment

Agent: Claude (Anthropic), directed by Palak Oza (see `docs/audit/turn-04.md`).

Goal: the code around the model survives what a real provider does, and the app can be deployed.
Criteria targeted: S7 (failure paths of a real provider), S9 (cost and latency recorded), S10; definition of done item 6 (deployable).

Files the agent may touch:
- `app/llm.py` — return text with token usage; 1 retry with back-off on HTTP 429/502/503 only; ask for JSON output;
  cap the tokens of each answer; never put the key in an error
- `app/workflow.py` — record token usage per attempt; total per run
- `app/main.py` — `GET /healthz` for the host's health check
- `render.yaml`, `.python-version` — deployment on Render
- `tests/test_llm.py` — the OpenRouter client against a mock transport (no network)
- `tests/fakes.py`, `tests/test_workflow.py`, `tests/test_api.py` — adjust for usage
- `docs/SPEC.md` (v1.2), `README.md` (deploy section), `docs/deploy.md`

Out of bounds: prompts' wording, the profiles, the interface layout, GitHub.

Stop and check with Palak if: retrying would mean retrying a malformed answer more than once, or any change
could let a run finish with fewer than 3 verdicts.

Milestone: all tests pass, including bad provider responses fed on purpose (session 7: verify the code around the model).
