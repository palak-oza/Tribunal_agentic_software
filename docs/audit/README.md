# Audit trail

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
