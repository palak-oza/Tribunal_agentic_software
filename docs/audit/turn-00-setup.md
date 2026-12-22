# Turn 0 — framing, specification, context

Date: 22 Dec 2026 · Directed and accepted by: Palak Oza

## Intent
Prepare everything the agent needs before it writes code: framing (module 06), specification (module 10),
context file (module 11) and the case as data.

## Work
- `docs/framing.md` — problem, stakeholders, definition of done (from Session 4), out of scope.
- `docs/SPEC.md` v1 — 5 parts plus the interface spec; success criteria S1–S10 each name their test.
- `CLAUDE.md` — the 4 rules that must never break at the top; pointers instead of repeated content.
- `opencode.json` — loads `CLAUDE.md` and `docs/lessons-learned.md` in every OpenCode session.
- `case/TRB-JS-001/` — asset pack v1.0 as Markdown; `panel.json` fixes the panel; `judges/CLAUDE.md` holds judge-only rules.

## Verification
- Read through: every Session 4 definition-of-done line appears in framing §4 and maps to at least one criterion S1–S10.
- `git grep -n "OPENROUTER_API_KEY="` shows only `.env.example`, with an empty value.

## Decisions
- Output format is JSON rather than headed prose, so that validation is mechanical (SPEC §3).
- Agents are data: no profile text in code.
