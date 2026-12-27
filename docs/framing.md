# Framing — first draft

Project: **The Tribunal** · Case TRB-JS-001 · Course: Agentic Software Engineering (Plaksha MSAI 2026/27)

This is a first draft. Each item is provisional and is revised against what the build shows (module 06, idea 7).
Changes are recorded in `docs/audit/` with the turn that caused them.

## 1. Problem statement

A person facing a hard moral and political judgment — here, whether Jon Snow was justified in killing
Daenerys Targaryen — tends to hear only one side, or to accept the first confident answer they are given.
They want to see the decision argued from both sides on the same facts, and to see where careful judges,
who measure different things, agree and disagree, so that they can make the final judgment themselves.

## 2. Primary usefulness

The Tribunal lets a person see one hard decision weighed separately by several reasoned judges, so that
the final judgment stays with them. Every later decision is checked against this: anything that hands the
user a single answer to accept (a merged verdict, a score, a recommendation) works against it.

## 3. Stakeholders

| Stakeholder | Relationship | What they need |
|---|---|---|
| The user (a student or reader weighing the case) | Uses the app | Clear, separate verdicts with reasons; to know when a run failed |
| The teacher (Mikael Gorsky) | Grades the project | A public repository whose audit trail links intent, specification, context, agent work and verification |
| The builder (Palak Oza) | Directs the coding agent | A specification and context the agent can build from without guessing |
| The coding agent (OpenCode) | Builds the code | A lean, current context file and a precise specification |
| The LLM provider (OpenRouter and the 7 model providers behind version 2) | The product depends on them, without employing them | Well-formed requests within rate and cost limits; model ids that still exist |
| The people written about (Jon, Daenerys, Tyrion, Grey Worm — fictional) | Their actions are judged | To be argued from the agreed facts, not caricatured |
| @reviewer (course agent) | Checks the repository | Public repo, CLAUDE.md in root, steady history, tests, a README that says how to run |

## 4. Definition of done

Taken from the Session 4 definition of done. Each line can be checked by someone other than the builder.

1. The user submits a charge sheet in the agreed format (the fields of ASSET 01). A charge sheet with a
   missing required field is refused with a message that names the field.
2. 4 advocates and 3 judges run separately. Each advocate sees only the charge sheet and its own profile.
   Each judge sees the charge sheet, all 4 arguments, its own profile and the verdict format — and never
   another judge's ruling.
3. Each output follows the required format (advocate: position, 3 points, strongest point against, doubt,
   closing ≤ 120 words; judge: verdict, main principle, ≥ 2 reasons, strongest objection, doubt).
   An output that does not follow it is not shown as a result.
4. The protocol shows the 3 verdicts side by side, never combined.
5. A failed run is shown as a failure, never as a verdict. There is no default verdict anywhere in the code.
6. The app is deployed, and the repository is public with its audit trail.
7. Added 23 Dec 2026 (teacher's clarification): the Tribunal comes in 2 versions in the same repository and the same
   deployed app. Version 1: the same LLM plays all 7 participants. Version 2: each of the 7 participants is played by a
   different LLM. Everything else is the same in both versions.

Checkpoint (Tue 22.12, 12:00): specification, context file, repository with the first commits.
Final (Tue 29.12, 23:55; moved from 24.12 when the two versions were added): public repository with audit trail, deployed app.

## 5. Out of scope

Each entry is something a reasonable person might have expected to be in scope.

- Combining the 3 verdicts into one, by vote, majority, average or score. The panel never votes.
- A recommendation of what the user should conclude.
- Judges who read or respond to other judges' rulings (no deliberation, no appeal round).
- Evidence from the novels, interviews, fan theories or modern criminal law (unless the exercise leader allows it).
- Claims that a judge's verdict is what Kant, Mill or Arendt would have decided.
- User accounts and sign-in. Runs are stored, but not tied to a person.
- Cases other than TRB-JS-001 with their own advocate and judge panels (the charge sheet can be edited; the panel cannot).
