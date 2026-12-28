# The Tribunal — Specification v1

Case TRB-JS-001 · version 1.12 · 28 Dec 2026 · owner: Palak Oza (decides) · builder: coding agent (Claude, directed by Palak; see `docs/audit/`)

This specification is a hypothesis. It is revised after every build turn; each revision is listed in
§9 and explained in `docs/audit/`. Framing: `docs/framing.md`. Case material: `case/TRB-JS-001/`.

It follows the 5 parts of a complete specification (module 10): goal with its reason, success criteria,
architectural guidance, validation approach, known pitfalls. §6 is the interface specification (Session 4).

---

## 1. Goal, and the reason behind it

**Goal.** Given a charge sheet, run 4 advocates and then 3 judges, each as a separate model call, and show
the user the 4 arguments and the 3 verdicts with their reasons, side by side. The Tribunal comes in 2 versions in the
same app (asset pack, "Two versions"): in **version 1** the same LLM plays all 7 participants; in **version 2** each of
the 7 participants is played by a different LLM. Everything else is the same in both versions: the charge sheet, the
profiles, the sequence and the output formats.

**Reason.** The user, not the machine, makes the final judgment. A single tidy verdict would teach the user
to accept an answer; 3 reasoned verdicts that may conflict leave the responsibility with them. The judges
measure different things (duty and right, harm and liberty, power and responsibility), so their verdicts
cannot be averaged.

Therefore, whenever a choice is unclear, prefer the option that keeps the verdicts separate, keeps each
agent blind to the others where this spec says so, and makes a failure visible.

**Who decides.** Palak Oza decides on scope, the specification and acceptance. The agent proposes, plans and
builds; it does not change this specification without saying so in its plan.

## 2. Success criteria (testable)

Each criterion can be checked by someone who did not build the system. The test that checks it is named.

| # | Criterion | Checked by |
|---|---|---|
| S1 | `POST /api/runs` accepts a charge sheet with all required fields (§4.1) and returns a run id. A missing or empty required field returns HTTP 422 naming every missing field. | `tests/test_charge_sheet.py`, `tests/test_api.py` |
| S2 | A run makes exactly 7 model calls on success (plus at most 1 format retry per agent): 4 advocate calls, then 3 judge calls. No judge call starts before all 4 advocate outputs are valid. | `tests/test_workflow.py` |
| S3 | Each advocate prompt contains the charge sheet and that advocate's profile, and no other advocate's profile or output. | `tests/test_workflow.py` |
| S4 | Each judge prompt contains the charge sheet, all 4 advocate arguments, that judge's profile and the verdict format, and contains no text of any other judge's profile or ruling. | `tests/test_workflow.py` |
| S5 | An advocate output is accepted only if it has: `position` (1 sentence), exactly 3 `points`, `strongest_point_against` with `answer`, `doubt`, and `closing` of 120 words or fewer. | `tests/test_formats.py` |
| S6 | A judge output is accepted only if `verdict` is exactly `JUSTIFIED` or `NOT JUSTIFIED`, and it has `main_principle`, at least 2 `reasons`, `strongest_objection` with `answer`, and `doubt`. | `tests/test_formats.py` |
| S7 | If any agent's output is still invalid after 1 retry, or a model call errors or times out, the run's status is `failed`, the failing agent and reason are shown, and **no verdict panel is shown for that run**. No verdict value is ever filled in by the code. | `tests/test_workflow.py`, `tests/test_api.py` |
| S8 | The result page shows the 3 verdicts side by side, each with its judge's name, principle, reasons, objection and doubt. Nowhere does the page or the API compute or show a count, majority, score or combined verdict. | `tests/test_api.py` (API); visual check in audit |
| S9 | Every run is stored with its charge sheet, model id, each prompt, each raw response, each parsed output, token usage, timings and status, and can be fetched again with `GET /api/runs/{id}`. `python -m app.export_runs` writes every run into the repository's audit trail (`docs/audit/runs/`: a log table and one JSON record per run), and refuses if a record holds anything that looks like a key. | `tests/test_api.py`, `tests/test_workflow.py`, `tests/test_export_runs.py` |
| S10 | The OpenRouter key is read from the environment only and never appears in the repository, logs or API responses. | `tests/test_api.py`; `git grep` in audit |
| S11 | A judge's ruling that shares a run of 12 or more words with an advocate's argument (not counting runs that also appear in the charge sheet) is sent back once with the reason. If the second answer still repeats, the ruling is kept and carries a visible `copy_warning` naming the advocate and the shared words, shown in that judge's column and stored in the record (since v1.8; before, the run failed). Each agent's binding profile rules (advocate: must admit, must not; judge: main focus, principle, questions, limits) and the rule to label predictions as guesses stand at the head and the foot of its prompt. | `tests/test_copycheck.py`, `tests/test_prompts.py`, `tests/test_workflow.py` |
| S12 | `POST /api/runs` takes `version` 1 or 2 (default 1); anything else is refused with HTTP 422 before any model call. In version 1 one model plays all 7 participants; in version 2 the 7 participants are played by 7 different models, taken from `models.json`. A version 2 set-up with a missing participant or a repeated model is refused (HTTP 422), and `/api/case` reports why. The prompts, gates and output formats are identical in both versions. Every run records its version and which model played each participant, and the page shows both. | `tests/test_versions.py`, `tests/test_api.py`, `tests/test_workflow.py` |

## 3. Architectural guidance

**Stack.** Python 3.11+, FastAPI, httpx (async), SQLite via the standard library, a plain HTML/CSS/JS front end
served by FastAPI from `app/static/`. No front-end framework, no ORM. Tests with pytest.

**LLM provider.** OpenRouter's chat completions endpoint (`https://openrouter.ai/api/v1/chat/completions`).
The model id comes from `TRIBUNAL_MODEL`; the key from `OPENROUTER_API_KEY`. All model access goes through one
interface, `LLMClient.complete(system, user) -> str`, so tests can use a scripted fake and never the network.

**Layout.**

```
app/
  case_loader.py   reads case/<id>/ files into a Panel (charge sheet, 4 advocates, 3 judges, formats)
  charge_sheet.py  parses and validates a submitted charge sheet (§4.1)
  formats.py       parses and validates advocate and judge outputs (§4.2, §4.3)
  prompts.py       builds each agent's system and user prompt — the only place prompts are assembled
  llm.py           LLMClient interface, OpenRouterClient, errors
  workflow.py      runs advocates, then judges; retries; decides run status
  storage.py       SQLite persistence of runs and agent calls
  main.py          FastAPI app and routes
  static/          index.html, app.js, style.css
case/TRB-JS-001/   the asset pack as prompt files (charge sheet, advocates, judges, formats, evidence rules)
tests/             pytest; never calls the network
docs/              framing, this spec, lessons learned, audit trail, session plans
```

**Workflow.**

1. Validate the charge sheet. Refuse an invalid one before any model call.
2. Run the 4 advocates concurrently. Each gets: system = evidence rules + advocate profile + advocate format;
   user = charge sheet. Each runs alone.
3. If all 4 are valid, run the 3 judges concurrently. Each gets: system = evidence rules + judge profile +
   judge format; user = charge sheet + the 4 arguments, labelled by advocate and side.
4. Run status is `complete` only if all 7 outputs are valid; otherwise `failed`.
5. Malformed output gets 1 retry carrying the validation error. HTTP 429, 502 and 503 get up to 3 retries inside the
   client, after 5, 15 and 30 seconds, or after the provider's `Retry-After` (at most 60 s); any other provider error,
   and a timeout, is not retried. A failure message carries OpenRouter's own short reason, with any key removed.
   At most `TRIBUNAL_MAX_PARALLEL` calls (default 2) run at once; advocates still all finish before any judge starts.
6. The run's version decides each participant's model (`app/versions.py`, `models.json`): version 1 gives all 7 the
   model `version_1.model` (or `TRIBUNAL_MODEL` if set); version 2 gives each participant its own entry of `version_2`.
   One client is made per distinct model. `python -m app.check_models` checks every id against OpenRouter's model list.
7. Each request asks for JSON output: since v1.12 a strict JSON schema of its role's answer (`response_format:
   json_schema`, from `app/formats.py`), so providers that support structured output must return that shape; it leaves
   thinking to the model since v1.11
   (`TRIBUNAL_REASONING=default`; `low` asks a thinking model for low, hidden reasoning). A provider that refuses either with HTTP 400 is asked once more without both;
   `TRIBUNAL_JSON_MODE=0` switches JSON mode off. Each answer is capped at `TRIBUNAL_MAX_TOKENS` (default 16000:
   reasoning models spend part of the budget thinking, and the cap costs nothing on a free model); timeout 180 s.
   An empty answer is a failure that says why the model stopped and after how many tokens; a malformed answer says
   why the model stopped when it was not a normal stop.
8. Since v1.11 the models are normal (non-reasoning) paid OpenRouter models: version 1 openai/gpt-4o-mini; version 2
   seven models from seven companies. `python -m app.check_models` fails if a configured model is missing and shows
   each model's price. (v1.5–v1.10 used free models; see the audit of turns 8–13 for why they were dropped.)

**Output format.** Agents answer with a single JSON object (keys in §4.2, §4.3). The format is stated at the head
and at the foot of the system prompt. A response wrapped in a ```json fence is accepted; any other extra text is not.

**Agents are data, not code.** Advocate and judge profiles live as Markdown files in `case/TRB-JS-001/`.
Code never hard-codes a profile's text, a verdict, or an agent count other than reading the panel.

## 4. Formats

### 4.1 Charge sheet (input)

Markdown with one `## <Field>` heading per field. Required fields, all non-empty:
`Case ID`, `Source`, `Defendant`, `Deceased`, `What happened`, `Question`, `Allowed verdicts`,
`Type of judgment`, `Agreed factual record`. Optional: `Open questions`, `Note to the judges`.
`Allowed verdicts` must be exactly `JUSTIFIED or NOT JUSTIFIED`. The default charge sheet is
`case/TRB-JS-001/charge_sheet.md`; the user may edit it before submitting.

### 4.2 Advocate output

```json
{
  "advocate": "<name>",
  "position": "<one sentence: justified or not, and why>",
  "points": [{"claim": "...", "facts": "..."}, {...}, {...}],
  "strongest_point_against": {"point": "...", "answer": "..."},
  "doubt": "<one unclear fact or what-if that could change the outcome>",
  "closing": "<≤ 120 words>"
}
```

### 4.3 Judge output

```json
{
  "judge": "<name>",
  "verdict": "JUSTIFIED" | "NOT JUSTIFIED",
  "main_principle": "...",
  "reasons": [{"reason": "...", "facts": "..."}, {...}],
  "strongest_objection": {"objection": "...", "answer": "..."},
  "doubt": "<the assumption that would most likely flip the verdict>"
}
```

## 5. Validation approach

- **Automated, every commit:** `pytest` runs the whole suite with a scripted fake LLM. It checks formats (S5, S6),
  prompt isolation (S3, S4), call order and count (S2), failure handling (S7), the API (S1, S8, S9) and that no
  key leaks (S10). A test must check the intent stated here, not just the code as written.
- **Manual, each build turn that touches the model call:** one real run against OpenRouter; record model id,
  run id, time, cost if shown, and any malformed output in the turn's audit file.
- **Gate:** a turn is merged into `main` only when `pytest` passes and the turn's audit file lists what was verified
  and how (module 13: no gate, no merge).

## 6. Interface specification

**User flow.**
1. The page opens on the case: the exact question, a collapsible case file (the charge sheet in an editable text area,
   pre-filled with TRB-JS-001, and the choice of version 1 or 2 with their models), and one primary button,
   "Convene the tribunal". Below it, an illustrated courtroom: three judges at the bench, the defence on the left, the
   prosecution on the right, the clerk in the middle; nameplates show each person and the model that plays them.
2. Invalid charge sheet → the page stays and names each missing field. Nothing runs.
3. While a run works, the people who are preparing show "thinking" dots; the line under the scene says which stage
   it is in and how many are ready.
4. Complete → the proceedings play: the clerk reads the question; Jon Snow, Daenerys Targaryen, Tyrion Lannister and
   Grey Worm stand in turn and speak a one-line summary of their position in a speech bubble; the clerk says the judges
   rule alone; each judge speaks a verdict and principle and strikes the gavel; the clerk closes with "The tribunal
   does not combine these verdicts. The judgment is yours." Each speech also appears in a transcript below the scene
   with a short summary (position, claims, what the advocate concedes; verdict, principle, reasons, doubt).
   Then the 3 verdict cards, each verdict as a red stamp (the same red for both verdicts). "Skip" shows everything at
   once; "Replay" plays it again. Summaries are cut from the agent's own answer; nothing is generated for them.
5. Failed → a failure panel with the agent, the stage and the reason (including the provider's own reason). "Run
   again". No partial verdicts.
6. The "Full record" side panel shows, for each agent, the model, time, attempts and tokens, the full parsed answer,
   every raw model answer and both prompts; it can be hidden. "Past runs" replays any stored run.

**Information hierarchy.** First: the question. Then: the 3 verdicts, each column headed by the judge's name and
lens, the verdict word, then main principle, reasons, strongest objection, doubt. Then: the 4 arguments.
Under each participant's name: the model that played it. Last: run details (version, model(s), time, tokens, run id).

**Interaction model.** One text area, one choice of version, one button; Skip, Replay, Past runs and the Full record toggle. No per-participant model picker, no voting, no sorting.

**Feedback.** Slow: a stage indicator, never a blank page. Empty: the default charge sheet is always present.
Failed: shown as a failure (§S7), in words a stranger understands, never as a blank or a default verdict.

## 7. Known pitfalls

1. **A silent default verdict.** Filling `verdict` with a default when parsing fails is the worst fault this
   system can have. Code must never write a verdict value; only a parsed model output can.
2. **Cross-contamination between judges.** Running judges in one conversation, sharing a message list, or
   passing "previous results" leaks one ruling into another. Each judge call is built fresh from the panel.
3. **Merging by stealth.** "Summary", "consensus", "2 of 3 judges said" or colour-coding a majority is a merge.
   Not allowed anywhere.
4. **Tests that confirm the code instead of the intent.** Prompt-isolation tests must search the actual prompt
   sent for other judges' names and profile text, not check a flag the code sets itself.
5. **Format drift in model output.** Models add prose around JSON or rename keys. State the format at the head and
   foot of the prompt; accept a ```json fence; retry once with the validation error; then fail loudly.
6. **Hindsight and outside evidence.** Prompts must carry the evidence rules: only the charge sheet and the TV
   series; guesses labelled as guesses; no novels, interviews, fan theories or criminal law.
7. **Impersonation.** Judges apply working rules drawn from books; they do not claim to be Kant, Mill or Arendt.
8. **Secrets.** The OpenRouter key goes in `.env` (ignored by git). A committed key is exposed for good and must
   be replaced.
9. **Making judges "agree more".** Agreement is not a goal. Never tune prompts toward agreement.

## 8. Open decisions (left open on purpose)

- Which model backs the agents (configurable; to be locked only after real runs show which follows the format).
- Which 7 models make up version 2 (`models.json`; since v1.11 seven cheap non-reasoning models from seven companies, to be confirmed by `check_models` and real runs). To be checked with `python -m app.check_models` and real runs. Known confound: if one side's models are stronger, version 2 measures the models as well as the arguments.
- ~~Deployment host~~ Decided in turn 4: Render free web service (`render.yaml`). Known limit: its disk is wiped on restart, so stored runs last until the next restart or deploy.

## 9. Revision log

| Version | Date | Change | Why |
|---|---|---|---|
| v1 | 22 Dec 2026 | First version | Checkpoint |
| v1.1 | 22 Dec 2026 | §3: the 1 retry applies only to malformed output; provider errors and timeouts fail at once | Turn 2: retrying a failing provider only delays a failure the user must see |
| v1.12 | 28 Dec 2026 | Strict JSON schema per role; finish reason in malformed-answer errors | A version 2 run failed on Judge A (Mistral Small 3.1): unterminated JSON twice |
| v1.11 | 28 Dec 2026 | Both versions on normal paid models; check_models shows prices and fails only on a missing model | Free models: version 1 took 6.7 min; version 2 never completed (Gemma rate-limited upstream); Palak has $5 of credit |
| v1.10 | 27 Dec 2026 | §6: illustrated, animated courtroom; speech bubbles with summaries; red verdict stamps; full-record side panel; past runs. Free hosting files (Dockerfile, Procfile, Hugging Face Space header) | Palak: a courtroom drama that makes a run readable; host it for free |
| v1.9 | 27 Dec 2026 | S9: every run exported into `docs/audit/runs/` | Palak: the audit trail must hold all runs, not only those quoted in turn notes |
| v1.8 | 27 Dec 2026 | S11: the copy check warns visibly on the second attempt instead of failing the run; threshold unchanged | A real version 1 run failed only on Judge A's copy check, on a restated fact and a required "Guess:" line written by the same model; turn 6 plan's stop-and-check |
| v1.7 | 27 Dec 2026 | Low hidden reasoning; answer cap 16000; timeout 180 s; 400 fallback drops JSON mode and reasoning; empty answers report why | Runs failed with an empty answer from Nemotron 3.5 Super VL after ~50 s, consistent with the budget spent on reasoning |
| v1.6 | 27 Dec 2026 | Up to 3 retries with growing pauses on 429/502/503; Retry-After honoured; OpenRouter's reason in the failure; at most 2 calls at once | First real run on free models failed with HTTP 429 (version 1, Jon Snow): 4 simultaneous calls to one free model, 1 retry after 3 s |
| v1.5 | 26 Dec 2026 | Both versions on OpenRouter free models; JSON-mode fallback on HTTP 400; answer cap 4000; check_models also checks price; `TRIBUNAL_MODEL` no longer set by default | Palak: the Tribunal must run at no cost |
| v1.4 | 23 Dec 2026 | Goal and S12: two versions (one model for all 7; 7 different models) in the same app; `models.json`; version choice in the interface; removed v1.3's `TRIBUNAL_JUDGE_MODEL` | Teacher's clarification in the updated asset pack ("Two versions"); final deadline moved to 29 Dec 2026, 23:55 |
| v1.3 | 23 Dec 2026 | S11 (copy check, binding rules at head and foot); separate judge model (replaced in v1.4) | Manual review of real run 7c75673540be: judges B and C copied the defence, C ignored its lens, advocates skipped must-admit points |
| v1.2 | 22 Dec 2026 | §3: 1 retry after a pause for HTTP 429/502/503; JSON mode; token cap; S9 records token usage; §8 host decided (Render) | Turn 4: 7 concurrent calls can hit a rate limit that clears in seconds; cost per run must be visible (module 9) |
