# Lessons learned

Rules that earlier corrections imply. The agent reads this file before every task.
Each entry is a rule that changes future behaviour, with the turn it came from. Not a complaint, not a transcript.

| # | Rule | Source |
|---|---|---|
| 1 | State the required JSON output format at the head and at the foot of every agent's system prompt. | SPEC §7 pitfall 5 (before turn 1) |
| 2 | When a test checks prompt isolation, search the exact prompt string sent to the fake client for other agents' names and profile text. | SPEC §7 pitfall 4 (before turn 1) |
| 3 | Test the code around the model by feeding it bad provider responses on purpose (wrong status, wrong shape, empty, error inside a 200), and check that each becomes a visible failure. | Turn 4, session 7 |
| 4 | A profile rule that matters (must admit, must not, a judge's lens and questions) goes at the head and the foot of the prompt, not only inside the profile: a real model skipped rules that sat in the middle. | Turn 6, review of run 7c75673540be |
| 5 | Check content with a person, not only shape with code: run 7c75673540be passed every validator while the judges copied the defence. | Turn 6 |
| 6 | When a requirement is clarified, read the source again in full and compare it with what was built before changing code; change the spec and framing first, then the code. | Turn 7, updated asset pack |
| 7 | A model id written from memory is a guess: check it against the provider's list (`python -m app.check_models`) before relying on it. | Turn 7 |
| 8 | A deployment setting can silently undo a repository decision (render.yaml set TRIBUNAL_MODEL to a paid model while models.json was free): search every config file for a setting before changing what it controls. | Turn 8 |
