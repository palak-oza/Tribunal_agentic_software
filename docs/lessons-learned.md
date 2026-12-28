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
| 9 | Design for the provider's limits, not the happy path: free models refuse bursts, so send few calls at once and back off on 429 before failing. | Turn 9, first free-model run |
| 10 | Before changing code after a provider failure, read the provider's own reason: it tells a busy model (change the model) from an exhausted account (wait) from the app's own burst (change the app). | Turn 9 follow-up |
| 11 | Make every failure message carry the evidence needed to fix it (here: why the model stopped and after how many tokens); a bare "empty answer" forces a guess. | Turn 10 |
| 12 | A local .env copied from an old template overrides new defaults silently (TRIBUNAL_MAX_TOKENS=1500 stayed after the default became 16000). The pre-flight check now reads the real settings and flags stale values. | Turn 10, run failing after 1500 tokens |
| 13 | A gate calibrated on one model's behaviour can misfire when one model writes both sides: in version 1 the same model shares facts and required phrases across advocates and judges. Prefer a visible warning over a hard failure when the fault is about quality, not correctness. | Turn 11 |
| 14 | Always name the encoding when reading or writing text (`encoding="utf-8"`): Windows defaults to cp1252, so a test that passes on Linux can fail on Palak's laptop. Run the tests under a non-UTF-8 locale too. | Turn 13, Windows test failure |
| 15 | Free models cost nothing per call but cost time and reliability: version 1 took 6.7 minutes and version 2 never completed. Weigh the cost of a model in minutes and failed runs as well as in money. | Turn 14 |
| 16 | Describe the required answer to the provider as a schema, not only in the prompt: where structured output is supported, the provider enforces the shape. The validator stays as the gate, because not every provider enforces it. | Turn 15 |
