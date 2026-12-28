# Hosting the Tribunal for free

The app is one small web server (`uvicorn app.main:app`). Everything a host needs is in the repository:
`Dockerfile` (any Docker host), `render.yaml` (Render), `Procfile` (Railway, Koyeb and other buildpack hosts).
The OpenRouter key is never in the repository: each host asks for it as a secret. The models are cheap paid models
(since turn 14), so the key's OpenRouter account needs some credit; a run costs a fraction of a cent to a few cents.

Before deploying, on your laptop: `python -m app.check_models` should show no PROBLEM.

## Option A — Render (free web service, deploys from your GitHub repository)

1. Push the latest code to GitHub (`git push origin main`).
2. Sign in at render.com with GitHub → **New** → **Blueprint** → pick `palak-oza/Tribunal_agentic_software`.
3. Render reads `render.yaml` and asks for `OPENROUTER_API_KEY`: paste your key → **Apply**.
4. When it shows **Live**, open its address (`https://tribunal-xxxx.onrender.com`) and check `<address>/healthz`
   shows `{"status":"ok"}`. Every later push to `main` redeploys it.

Render's free plan sleeps after about 15 minutes without visits (the first visit then takes up to a minute) and wipes
stored runs on restart. While a run is on screen the page keeps the service awake.

## Option B — Hugging Face Spaces (upload in the browser)

Note (28 Dec 2026): a 2026 survey of free tiers reports that Hugging Face made Docker Spaces a paid feature, so check
the current plan before choosing this option. Render (Option A) is the free option used for the submitted app.


1. Sign in at huggingface.co → **New Space**: name `tribunal`, **SDK: Docker** → **Blank**, hardware
   **CPU basic (free)**, **Public** → **Create Space**.
2. **Settings → Variables and secrets → New secret**: name `OPENROUTER_API_KEY`, value your key.
3. **Files → Add file → Upload files**: drag in everything from your `tribunal` folder except `.venv`, `.env`, `.git`,
   `data` and `docs/audit/img`. Then open the Space's `README.md`, replace it with the contents of
   `deploy/huggingface-space-README.md` (its header tells Hugging Face to use the Dockerfile on port 7860), and commit.
4. The Space builds (2–4 minutes) and shows **Running** at `https://<your-hf-name>-tribunal.hf.space`.

## Option C — any other Docker host (Koyeb, Railway, Fly.io)

Point the host at the GitHub repository and choose the Dockerfile. Set the secret `OPENROUTER_API_KEY`. The image
listens on `$PORT` (default 7860), keeps runs in `/tmp`, and answers `GET /healthz` for health checks.

## Good to know

- Runs are kept in `/tmp` on every host and disappear when the host restarts. Export them from your laptop runs with
  `python -m app.export_runs`; the deployed app's runs can be read at `<address>/api/runs`.
- To change the key on Render: the service → **Environment** → `OPENROUTER_API_KEY` → **Edit** → **Save changes**
  (Render restarts the app with the new key).
- To change a model: edit `models.json`, run `python -m app.check_models`, commit and push again.
