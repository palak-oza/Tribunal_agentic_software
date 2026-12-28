# Session plan — turn 15: strict JSON answers

Agent: Claude (Anthropic), directed by Palak Oza.

Why: a version 2 run on Render failed: "Judge A failed while the judges ruled: Malformed output: Output is not a single
JSON object: Unterminated string starting at ...". Judge A is played by mistralai/mistral-small-3.1-24b-instruct in
version 2. The validator did its job (2 malformed answers → the run failed, no verdict invented); the aim is fewer
malformed answers and a message that says why an answer broke off.

Changes:
- `app/formats.py` — a JSON schema for the advocate and for the judge answer, the same shape the validators check.
- `app/llm.py` — with JSON mode on and a schema given, ask for structured output (`response_format: json_schema`,
  strict); on HTTP 400 the request is repeated without the optional settings, as before. `Completion` carries the
  model's `finish_reason`. Remove 3 helper methods an earlier edit copied into the `LLMClient` interface by mistake.
- `app/workflow.py` — each call sends its role's schema; a malformed answer's error says why the model stopped when
  it was not a normal stop (e.g. it ran out of tokens).
- tests; SPEC v1.12; audit.

Out of bounds: prompts, gates, models, interface.
