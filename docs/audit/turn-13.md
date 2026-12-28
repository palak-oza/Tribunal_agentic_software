# Turn 13 — the courtroom interface, and free hosting

Date: 27 Dec 2026 · Plan: `docs/session-plans/turn-13.md` · Directed and accepted by: Palak Oza
Agent: Claude (Anthropic).

## Intent
Palak asked for the run to read as a courtroom drama: animated characters (judges, lawyers), people speaking in
conversation boxes with summaries, the verdicts in red, the full log and original model output in a side panel, light
animation; and the files to host the app for free.

## Work
- `app/static/court.js` (new) — an SVG courtroom drawn in code: three robed judges at the bench, two advocates at each
  table, a clerk. The figures are original and generic (robes, wigs, nameplates); they are not likenesses of the series'
  actors. The speaker stands, gestures and talks; judges strike the gavel; "thinking" dots while a stage is running;
  a tick when done.
- `app/static/index.html`, `app.js`, `style.css` — rewritten: case file and version in a collapsible panel; the
  courtroom; a transcript with summaries; red verdict stamps (same red for both verdicts); "Skip" and "Replay"; a "Full
  record" side panel (model, time, attempts, tokens, parsed answer, raw answers, prompts per agent); "Past runs".
  Summaries are cut from each agent's own structured answer: no extra model call, nothing invented.
  Reduced-motion users get no animation.
- First version used stage seats; Palak asked for drawn characters, so the seats were replaced by the illustrated court.
- Hosting: `Dockerfile` (port from `$PORT`, default 7860; runs kept in `/tmp`; no key inside), `.dockerignore`
  (`.env` and `.venv` excluded), `Procfile`, `deploy/huggingface-space-README.md`, and `docs/deploy.md` rewritten
  with Render, Hugging Face Spaces and other Docker hosts.
- SPEC v1.10 (§6 rewritten), README.

## Verification
- `python -m pytest -q` → 137 passed (2 new: the page serves the court, the transcript and the record panel, and no
  combining words; the hosting files take the port from `$PORT` and keep the key out).
- Headless Chrome with stand-in models carrying real text from run 7c75673540be (`img/turn-13-*.png`): thinking dots on
  all four advocates while they work; Jon Snow standing with his position in a bubble; Judge B with a red-bordered
  verdict bubble; the transcript, the three red stamps and the record panel at the end.
- Bugs found by looking and fixed in this turn: a progress line stayed visible after the run (a CSS `display` rule
  overrode `hidden`); judges' bubbles picked up the bench's style (a class name clash); model names overflowed the
  nameplates (now shortened, full id on hover).
- The Docker start command was run here and answered `/healthz`; the image itself was not built here (no Docker engine
  in this workspace) and is checked by the host's first build.

## Found on Palak's laptop
`python -m pytest -q` on Windows: 1 failed, 136 passed. `test_hosting_files_are_present_and_keep_the_key_out` read
files without naming an encoding; Windows defaulted to cp1252 and could not decode the emoji in
`deploy/huggingface-space-README.md`. It passed here because Linux defaults to UTF-8. Fixed: every file read in the
tests now names UTF-8 (the app's own reads already did); the suite was re-run under a non-UTF-8 locale → 137 passed.
Lesson #14.

Second finding on Palak's laptop: after extracting turn 13, the page showed the new layout's "Past runs" box but
an empty list and no courtroom. The browser had kept the old `app.js` in its cache. Fixed: the page and every file
under `/static/` are now served with `Cache-Control: no-cache`, so a browser always checks for a newer copy (test added).

## Not yet verified
- The deployed app on a real host, with a real run.
- The Hugging Face upload route (instructions written from the platform's documented flow, not tried here).
