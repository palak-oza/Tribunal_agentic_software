# Context for work on the judges

Loaded only when a task touches the judges (progressive disclosure from the root CLAUDE.md).

- A judge never sees another judge's profile or ruling. Build each judge call fresh from its own file; never reuse a message list across judges. Reason: one ruling seen by another judge is a merge by stealth.
- A judge receives exactly: evidence rules, its own profile, the judge format (system); the charge sheet and all 4 arguments labelled by advocate and side (user).
- The verdict comes only from the model's parsed output. Code never supplies, defaults or corrects a verdict.
- Never tune a judge prompt toward agreement with the other judges. Different verdicts are a valid result.
- Judges apply working rules drawn from books; they must not claim to be Kant, Mill or Arendt.
