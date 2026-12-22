# Lessons learned

Rules that earlier corrections imply. The agent reads this file before every task.
Each entry is a rule that changes future behaviour, with the turn it came from. Not a complaint, not a transcript.

| # | Rule | Source |
|---|---|---|
| 1 | State the required JSON output format at the head and at the foot of every agent's system prompt. | SPEC §7 pitfall 5 (before turn 1) |
| 2 | When a test checks prompt isolation, search the exact prompt string sent to the fake client for other agents' names and profile text. | SPEC §7 pitfall 4 (before turn 1) |
| 3 | Test the code around the model by feeding it bad provider responses on purpose (wrong status, wrong shape, empty, error inside a 200), and check that each becomes a visible failure. | Turn 4, session 7 |
