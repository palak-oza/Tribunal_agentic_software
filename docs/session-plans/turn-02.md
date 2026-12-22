# Session plan — turn 2: prompts, LLM client and workflow

Goal: one run = 4 advocates, then 3 judges, each a separate call, with loud failure.
Criteria targeted: S2, S3, S4, S7.

Files the agent may touch:
- `app/prompts.py` — the only place prompts are built (format at head and foot: lessons-learned #1)
- `app/llm.py` — `LLMClient` protocol, `OpenRouterClient`, `LLMError`
- `app/workflow.py` — run advocates concurrently, then judges concurrently; 1 format retry; status
- `tests/fakes.py`, `tests/test_workflow.py`

Out of bounds: API, storage, UI. No real network call in tests.
Stop and check with Palak if: isolation would need a shared conversation; a run could finish with fewer than 3 verdicts.
Milestone: tests prove isolation by searching the exact prompts sent (lessons-learned #2), and every failure path ends
in status "failed" with no verdicts.
