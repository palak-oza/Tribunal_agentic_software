# Session plan — turn 13: the courtroom interface

Agent: Claude (Anthropic), directed by Palak Oza.

Why: Palak asked for a layout that reads as a courtroom drama: the people speak in conversation boxes with summaries
of what they said, the full log and the original model output sit in a side panel, the verdicts stand out in red, with a
light animation that makes the run easy to follow.

Design (SPEC §6 revised to v2.0 of the interface):
- Courtroom stage: the bench (3 judges) above, the defence on the left, the prosecution on the right, the clerk in the
  middle. Each seat shows the person, their role and the model that played them.
- Transcript: one speech bubble per speaker, in order: clerk reads the question; Jon Snow, Daenerys Targaryen, Tyrion
  Lannister, Grey Worm; clerk: the judges rule separately; Judge A, B, C; clerk: the judgment is yours. The speaker's
  seat lights up while they speak. Bubbles hold short summaries built from the agent's own structured answer (no extra
  model call, so nothing is invented and nothing is paid): advocate = position, 3 claims, what they concede;
  judge = verdict, principle, first reasons, doubt.
- Verdicts: one card per judge, each verdict as a red stamp (the same red for both verdicts, so colour never hints at
  a majority); the line "The tribunal does not combine these verdicts. The judgment is yours."
- Side panel "Full record": for each agent its model, time, attempts, tokens, full parsed answer, raw model answer(s)
  and prompts (collapsed); link to the JSON record.
- Past runs: pick any stored run to replay it.
- Animation: short fade and slide, a typing indicator before each bubble; "Skip" shows everything at once; no animation
  when the reader's system asks for reduced motion.

Files: `app/static/index.html`, `app/static/app.js`, `app/static/style.css`, `tests/test_api.py`, SPEC, audit.
Out of bounds: the workflow, prompts, gates, models, API (no new endpoint needed).
