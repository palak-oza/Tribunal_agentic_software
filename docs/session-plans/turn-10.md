# Session plan — turn 10: reasoning models that answer empty

Agent: Claude (Anthropic), directed by Palak Oza.

Why: after GLM 5.3 was removed, runs failed with "Jon Snow failed while the advocates argued: The model returned an
empty answer" (Nemotron 3.5 Super VL, both versions). Jon Snow's single call took about 50 s before failing, which
fits a reasoning model spending its whole 4000-token answer budget on hidden reasoning and returning no text.
This is a hypothesis: the current error does not record why the answer was empty.

Changes:
- `app/llm.py` — ask for low reasoning effort, excluded from the answer (`reasoning: {effort: low, exclude: true}`,
  switch `TRIBUNAL_REASONING=default` to leave the model's own setting); answer cap 16000 tokens; timeout 180 s;
  on HTTP 400 ask once more without the optional settings (JSON mode and reasoning); an empty answer now reports why
  the model stopped (`finish_reason`) and how many tokens it used.
- tests; `docs/SPEC.md` v1.7; `.env.example`; audit.

Out of bounds: prompts, gates, formats, models (unless the new error message shows a model cannot answer at all).
Milestone: tests pass; real runs of both versions; if a run still fails, its message says why.
