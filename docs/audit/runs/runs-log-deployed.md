# Run log of the deployed app (https://tribunal-rda8.onrender.com)

Every run of the Tribunal kept by the app, written by `python -m app.export_runs`.
Each run's full record (charge sheet, every prompt, raw answer, error, tokens and timing) is in its JSON file.
The verdicts column lists each judge's own verdict; the Tribunal never combines them.

2 runs: 2 complete, 0 failed.

| Run | When (UTC) | Version | Status | Models | Seconds | Tokens | Verdicts (each judge alone) | Failure or warnings |
|---|---|---|---|---|---|---|---|---|
| [1444c12af4f1](run-1444c12af4f1.json) | 2026-12-28T13:09:43+00:00 | 1 | complete | openai/gpt-4o-mini | 27.71 | 38528 | Judge A: NOT JUSTIFIED; Judge B: JUSTIFIED; Judge C: NOT JUSTIFIED |  |
| [244a1e0d72e1](run-244a1e0d72e1.json) | 2026-12-28T13:07:46+00:00 | 2 | complete | jon_snow: openai/gpt-4o-mini; tyrion_lannister: anthropic/claude-haiku-5.5; daenerys_targaryen: google/gemini-2.5-flash… | 45.74 | 34808 | Judge A: NOT JUSTIFIED; Judge B: JUSTIFIED; Judge C: JUSTIFIED | copy warning: Judge B |
