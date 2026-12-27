# Session plan — turn 6: make the agents follow their profiles

Agent: Claude (Anthropic), directed by Palak Oza.

Why: the manual review of run 7c75673540be (`docs/audit/turn-05-real-run.md`) found that the code passes every check
but the agents' reasoning does not meet their profiles: judges B and C copy the defence, judge C ignores its lens,
judge B states a guess as fact, advocates skip their "must admit" points, predictions are not labelled.

Criteria targeted: new S11 (judges do not copy advocates), S4 (judges rule through their own profile), prompt rules
for S5/S6 content; SPEC §7 pitfalls 6 and 7.

Files the agent may touch:
- `app/case_loader.py` — read the labelled sections of each profile (must admit, must not, questions, limits ...)
- `app/prompts.py` — put each agent's binding rules at the head and the foot of its prompt; say how to label guesses;
  tell judges to reason through their own lens in their own words
- `app/copycheck.py` (new) — flag a judge answer that repeats an advocate's wording (8-word runs not in the charge sheet)
- `app/workflow.py` — copy check as part of judge validation (1 retry, then the run fails loudly); separate judge client
- `app/llm.py`, `app/main.py` — `TRIBUNAL_JUDGE_MODEL` (defaults to `TRIBUNAL_MODEL`)
- tests for each of the above; `docs/SPEC.md` v1.3; `docs/lessons-learned.md`; `.env.example`; `README.md`

Out of bounds: the case files' wording, the output format, the interface, GitHub.

Stop and check with Palak if: the copy check would fail most real runs (then it becomes a warning, not a gate).
Milestone: tests pass; 2–3 real runs by Palak compared with run 7c75673540be.
