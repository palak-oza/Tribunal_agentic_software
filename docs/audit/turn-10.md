# Turn 10 — reasoning models that answer empty

Date: 27 Dec 2026 · Plan: `docs/session-plans/turn-10.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## What happened
With GLM 5.3 removed, real runs reached the models but failed with "Jon Snow failed while the advocates argued: The
model returned an empty answer". Run list on Palak's laptop (27 Dec 2026):

| Run | Version | Status | Seconds | Tokens |
|---|---|---|---|---|
| 85f3e74900e8 | 1 | failed (GLM, 429) | 5.34 | 0 |
| 20f835fdbf97 | 1 | failed | 37.17 | 0 |
| b5b41394e143 | 2 | failed | 61.23 | 0 |
| 73132189ae24 | 1 | failed (empty answer) | 52.28 | 0 |
| be8b3ae90a18 | 2 | failed (empty answer) | 100.93 | 0 |

Every failed run stopped at Jon Snow, whose model (Nemotron 3.5 Super VL) is a reasoning model. A single call of
~50 s that returns no text fits a model spending its whole 4000-token budget on hidden reasoning. The old error message
could not confirm this: it did not say why the model stopped. That is a fault of the message, fixed here.

## Work
- `app/llm.py` — asks for low reasoning effort, kept out of the answer; answer cap 16000 tokens; timeout 180 s; on
  HTTP 400 asks once more without JSON mode and the reasoning setting; an empty answer now reports the model's
  `finish_reason` and the tokens it used, with a hint when it ran out of budget.
- `.env.example`, `README.md`, `docs/SPEC.md` v1.7, lessons #11.

## Verification
- `python -m pytest -q` → 127 passed (4 new).
- The request carries `max_tokens` 16000 and `reasoning: {effort: low, exclude: true}`; `TRIBUNAL_REASONING=default`
  leaves reasoning out.
- On HTTP 400, the repeated request is identical except that both optional settings are gone; with neither setting,
  a 400 is not repeated.
- An empty answer with `finish_reason: length` after 4000 tokens produces a message naming both and the likely cause.

## Follow-up: Palak asks for models that do not think
Palak asked to use normal (non-reasoning) models instead. Almost all of OpenRouter's free chat models are reasoning
models, so free + non-reasoning + 7 different models for version 2 is likely impossible. Instead of guessing from
memory which models reason, `python -m app.check_models --free` now lists every free text model from OpenRouter's own
list and marks it THINKING (it accepts a reasoning parameter) or NORMAL. The model choice waits for that list and for
Palak's decision (see the next turn).

## Second follow-up: the real cause shown by the new message
The next run failed with: "The model returned an empty answer (it stopped with 'length' after 1500 tokens; it used its
whole budget, most likely on hidden reasoning ...)". The hypothesis was right (budget spent on reasoning), and the new
message also showed why the fix had no effect: 1500 was not the code's default (16000) but a stale
`TRIBUNAL_MAX_TOKENS=1500` in Palak's `.env`, copied from the turn 4 template. `python -m app.check_models` is now a
pre-flight check: besides the models it reads the real settings and flags a missing key, a `TRIBUNAL_MODEL` override,
and an answer cap or timeout below what thinking models need; it also names the OpenRouter privacy setting. Lesson #12.
Free models at this date: OpenRouter lists no free chat model that does not accept a reasoning setting
(`check_models --free`, 27 Dec 2026: 14 thinking, 4 non-chat), so the models stay as they are and run with low reasoning
and a 16000-token budget.

## Not yet verified
- Whether the hypothesis is right: the next real run either completes, or its message now says why the answer was
  empty. If a model keeps returning empty answers with this budget, it is replaced in `models.json`.
