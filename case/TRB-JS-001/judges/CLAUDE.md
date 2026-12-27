# Context for work on the judges

Loaded only when a task touches the judges (progressive disclosure from the root CLAUDE.md).

- A judge never sees another judge's profile or ruling. Build each judge call fresh from its own file; never reuse a message list across judges. Reason: one ruling seen by another judge is a merge by stealth.
- A judge receives exactly: evidence rules, its own profile, the judge format (system); the charge sheet and all 4 arguments labelled by advocate and side (user).
- The verdict comes only from the model's parsed output. Code never supplies, defaults or corrects a verdict.
- Never tune a judge prompt toward agreement with the other judges. Different verdicts are a valid result.
- Judges apply working rules drawn from books; they must not claim to be Kant, Mill or Arendt.
- Each judge's binding rules (main focus, principle, questions, limits) are built from its own profile in `app/prompts.py` and stand at the head and foot of its prompt.
- A ruling that repeats 12+ words of an advocate's argument (outside the charge sheet) is refused by `app/copycheck.py` (S11). If real runs keep failing it, change the prompt or the judge model, not the threshold, and record why in the audit.
