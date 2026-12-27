# Session plan — turn 11: the copy check becomes a visible warning

Agent: Claude (Anthropic), directed by Palak Oza.

Why: with the answer budget fixed, a real version 1 run got through all 4 advocates and failed at Judge A: "Malformed
output: the ruling repeats the wording of Jon Snow ("daenerys was unarmed and not attacking jon when he stabbed her he
...")"; Grey Worm ("guess if jon had publicly charged her or tried to restrain her ...")". The shared runs are a restated
fact and a "Guess: if Jon had ..." line that the binding rules require of every agent. In version 1 one model writes
both advocates and judges, so shared wording is expected and is not the copying the check was built for (turn 6,
judges reusing an advocate's argument). The turn 6 plan's stop-and-check applies: "If most runs fail on the copy gate,
it becomes a warning instead of a gate." Palak asked for the Tribunal to work now.

Change: a judge that repeats an advocate is still asked once to rewrite in its own words; if the second answer still
repeats, the ruling is kept and carries a visible `copy_warning` naming the advocate and the shared words, shown on the
page in that judge's column and stored in the record. The threshold (12 words) is not changed.

Files: `app/workflow.py`, `app/static/app.js`, `app/static/style.css`, tests, `docs/SPEC.md` v1.8 (S11),
`case/TRB-JS-001/judges/CLAUDE.md`, audit.
