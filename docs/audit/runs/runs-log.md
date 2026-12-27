# Run log

Every run of the Tribunal kept in the local database, written by `python -m app.export_runs`.
Each run's full record (charge sheet, every prompt, raw answer, error, tokens and timing) is in its JSON file.
The verdicts column lists each judge's own verdict; the Tribunal never combines them.

11 runs: 2 complete, 9 failed.

| Run | When (UTC) | Version | Status | Models | Seconds | Tokens | Verdicts (each judge alone) | Failure or warnings |
|---|---|---|---|---|---|---|---|---|
| [78895edbcda5](run-78895edbcda5.json) | 2026-12-27T12:08:13+00:00 | 2 | failed | jon_snow: nvidia/nemotron-3.5-super-vl:free; tyrion_lannister: google/gemma-4-26b-a4b-it:free; daenerys_targaryen: nvid… | 381.67 | 34727 |  | advocates · Tyrion Lannister: The model provider is rate-limiting requests (HTTP 429) — OpenRouter says: Provider returned error · Google AI Studio · google/gemma-4-26b-a4b-it:free is temporarily rate-limited upstream. … |
| [b2f918eb4337](run-b2f918eb4337.json) | 2026-12-27T11:59:20+00:00 | 1 | complete | nvidia/nemotron-3.5-super-vl:free | 402.62 | 97464 | Judge A: NOT JUSTIFIED; Judge B: JUSTIFIED; Judge C: NOT JUSTIFIED | copy warning: Judge A, Judge B, Judge C |
| [df5b051c89aa](run-df5b051c89aa.json) | 2026-12-27T11:50:54+00:00 | 2 | failed | jon_snow: nvidia/nemotron-3.5-super-vl:free; tyrion_lannister: google/gemma-4-26b-a4b-it:free; daenerys_targaryen: nvid… | 346.86 | 29534 |  | advocates · Tyrion Lannister: The model provider is rate-limiting requests (HTTP 429) — OpenRouter says: Provider returned error · Google AI Studio · google/gemma-4-26b-a4b-it:free is temporarily rate-limited upstream. … |
| [ac6407155fea](run-ac6407155fea.json) | 2026-12-27T11:41:33+00:00 | 1 | failed | nvidia/nemotron-3.5-super-vl:free | 348.28 | 85517 |  | judges · Judge A: Malformed output: the ruling repeats the wording of Jon Snow ("daenerys was unarmed and not attacking jon when he stabbed her he ..."); Grey Worm ("guess if jon had publicly charged her or tried to res… |
| [be1f50e377ce](run-be1f50e377ce.json) | 2026-12-27T11:36:31+00:00 | 1 | failed | nvidia/nemotron-3.5-super-vl:free | 41.43 | 0 |  | advocates · Jon Snow: The model returned an empty answer (it stopped with 'length' after 1500 tokens; it used its whole budget, most likely on hidden reasoning (raise TRIBUNAL_MAX_TOKENS or change the model)) |
| [be8b3ae90a18](run-be8b3ae90a18.json) | 2026-12-27T11:27:42+00:00 | 2 | failed | jon_snow: nvidia/nemotron-3.5-super-vl:free; tyrion_lannister: google/gemma-4-26b-a4b-it:free; daenerys_targaryen: nvid… | 100.93 | 0 |  | advocates · Jon Snow: The model returned an empty answer |
| [73132189ae24](run-73132189ae24.json) | 2026-12-27T11:25:47+00:00 | 1 | failed | nvidia/nemotron-3.5-super-vl:free | 52.28 | 0 |  | advocates · Jon Snow: The model returned an empty answer |
| [b5b41394e143](run-b5b41394e143.json) | 2026-12-27T11:16:11+00:00 | 2 | failed | jon_snow: z-ai/glm-5.3:free; tyrion_lannister: google/gemma-4-26b-a4b-it:free; daenerys_targaryen: nvidia/nemotron-3.5-… | 61.23 | 0 |  | advocates · Jon Snow: The model provider is rate-limiting requests (HTTP 429) — OpenRouter says: Provider returned error · Decart · z-ai/glm-5.3:free is temporarily rate-limited upstream. Please retry shortly, or add yo… |
| [20f835fdbf97](run-20f835fdbf97.json) | 2026-12-27T11:09:02+00:00 | 1 | failed | z-ai/glm-5.3:free | 37.17 | 0 |  | advocates · Jon Snow: The model provider is rate-limiting requests (HTTP 429) — OpenRouter says: Provider returned error · Decart · z-ai/glm-5.3:free is temporarily rate-limited upstream. Please retry shortly, or add yo… |
| [85f3e74900e8](run-85f3e74900e8.json) | 2026-12-27T11:03:17+00:00 | 1 | failed | z-ai/glm-5.3:free | 5.34 | 0 |  | advocates · Jon Snow: The model provider is rate-limiting requests (HTTP 429). Wait a minute and run again. |
| [7c75673540be](run-7c75673540be.json) | 2026-12-22T18:54:15+00:00 | 1 | complete | openai/gpt-4o-mini | 12.74 | 19230 | Judge A: NOT JUSTIFIED; Judge B: JUSTIFIED; Judge C: JUSTIFIED |  |
