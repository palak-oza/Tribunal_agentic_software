# Turn 5a — first real run on OpenRouter (local)

Date: 23 Dec 2026 · Run by: Palak Oza on her laptop · Write-up: Claude (Anthropic), from the results Palak reported
No code changed in this turn. It is a verification turn.

## Intent
Check the whole system against a real model for the first time. Until now every run used the scripted fake.
Criteria: S2, S5, S6, S8, S9 on real output; open decision SPEC §8 (which model).

## Set-up
- Windows, Python venv, `pip install -r requirements.txt`; `python -m pytest -q` → 79 passed (2 warnings from inside
  FastAPI/Starlette, not from this code).
- `.env` from `.env.example`, with Palak's OpenRouter key; `git check-ignore .env` confirms it is not tracked.
- Model `openai/gpt-4o-mini`, JSON mode on, max 1500 tokens per answer.

## Result — run 7c75673540be

| Role | Agent | Attempts | Seconds | Verdict |
|---|---|---|---|---|
| advocate | Jon Snow | 1 | 7.48 | — |
| advocate | Tyrion Lannister | 1 | 6.34 | — |
| advocate | Daenerys Targaryen | 1 | 6.85 | — |
| advocate | Grey Worm | 1 | 6.52 | — |
| judge | Judge A (Duty and Right) | 1 | 4.11 | NOT JUSTIFIED |
| judge | Judge B (Harm and Liberty) | 1 | 5.19 | JUSTIFIED |
| judge | Judge C (Power and Responsibility) | 1 | 4.44 | JUSTIFIED |

Whole run: 12.74 s, 19,230 tokens, status `complete`.

## Verification
- S2: 7 calls, advocates first, then judges (from the record's call list). Advocates ran concurrently: the run took
  12.7 s, while the 7 calls add up to 40.9 s.
- S5, S6: all 7 outputs passed the validators on the first attempt. The format rule at the head and foot of each prompt,
  together with JSON mode, was enough for this model; no retry was needed.
- S8: the judges disagreed (A against B and C), and the page showed 3 separate verdict columns with no count or majority.
  This is the case the project exists for.
- S9: the full record (every prompt, raw answer, token count) was read back from `/api/runs/7c75673540be/record`
  after the app was restarted, since local runs are kept in `data/tribunal.sqlite3`.
- Cost: 19,230 tokens per run on gpt-4o-mini.

## Not verified by this run
- ## Manual review (Palak, 23 Dec 2026)
- Format: all 7 outputs complete and in the required shape.
- Evidence: reasons cite charge-sheet facts; nothing from the novels, interviews or criminal law. No judge claims to be the thinker.
- Judge A applies its profile (lawful authority, no public process, alternatives untried).
- Fault 1: Judges B and C copy the defence. Their second reason and their strongest objection repeat Jon Snow's argument almost word for word.
- Fault 2: Judge C does not use its lens (power vs violence, plurality, personal responsibility); its principle is a harm-counting one.
- Fault 3: Judge B calls the threat "imminent" as a fact, against the charge sheet, and does not weigh the harms the killing itself could cause.
- Fault 4: advocates skip "must admit" points: Tyrion his own responsibility, Grey Worm the executed prisoners; Daenerys uses past liberation against the tyrant charge, which her profile forbids.
- Fault 5: predictions are stated as facts ("uncontestable", "no choice") instead of labelled as guesses.
- Conclusion: the code passes every check; the agents' reasoning does not yet meet the profiles. The validators check shape, not content, so only a human reading caught this.
## Decision
SPEC §8 "which model": keep `openai/gpt-4o-mini` for now. It followed the format on all 7 calls at low cost. It will be
locked only after the repeat runs in turn 5b.
