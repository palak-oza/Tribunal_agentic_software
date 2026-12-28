# Audit trail

Every real run, with its full record, is in [`runs/`](runs/runs-log.md) (`python -m app.export_runs`).

One file per build turn. Each links the four parts of the turn:
intent and specification (which SPEC criteria), context (which context files were loaded),
the agent's work (commits), and verification (what was checked, how, and the result).

| Turn | Date | Criteria | Commits | Verified |
|---|---|---|---|---|
| 0 | 22 Dec 2026 | framing, spec v1, context file, case files | see turn-00 | review by Palak |
| 1 | 22 Dec 2026 | S1 (parser), S5, S6 | see turn-01 | pytest: 33 passed |
| 2 | 22 Dec 2026 | S2, S3, S4, S7 | see turn-02 | pytest: 45 passed; mutation check |
| 3 | 22 Dec 2026 | S1, S7, S8, S9, S10 | see turn-03 | pytest: 56 passed; screenshots |
| 4 | 22 Dec 2026 | S7, S9, S10, DoD 6 | see turn-04 | pytest: 79 passed; bad responses fed on purpose; mutation check |
| 5a | 23 Dec 2026 | S2, S5, S6, S8, S9 (real model) | no code change | real run 7c75673540be: 7/7 valid first try; judges split 1–2; manual review found 5 content faults |
| 6 | 23 Dec 2026 | S11, S4 (profiles), context review | see turn-06 | pytest: 92 passed; copy check calibrated on run 7c75673540be; mutation check |
| 7 | 23 Dec 2026 | S12, DoD 7 (two versions), S9 | see turn-07 | pytest: 115 passed; prompts identical across versions; 2 mutation checks; screenshots |
| 8 | 26 Dec 2026 | S12 on free models, S7 (JSON-mode fallback) | see turn-08 | pytest: 119 passed; mutation check |
| 9 | 27 Dec 2026 | S7 (rate limits), S2; GLM 5.3 removed | see turn-09 | pytest: 123 passed; real failure reason read from the provider |
| 10 | 27 Dec 2026 | S7 (empty answers from reasoning models) | see turn-10 | pytest: 127 passed |
| 11 | 27 Dec 2026 | S11 (copy check → visible warning) | see turn-11 | pytest: 133 passed |
| 12 | 27 Dec 2026 | S9 (all runs in the audit trail) | see turn-12 | pytest: 135 passed |
| 13 | 27 Dec 2026 | §6 courtroom interface; free hosting | see turn-13 | pytest: 137 passed; screenshots |
| 14 | 28 Dec 2026 | S12 on normal paid models | see turn-14 | pytest: 138 passed |
| 15 | 28 Dec 2026 | S5, S6, S7 (strict JSON answers) | see turn-15 | pytest: 145 passed; mutation check |
