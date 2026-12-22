# Deploying the Tribunal on Render (free)

You need: the public GitHub repo with these files pushed, a Render account (sign in with GitHub),
and an OpenRouter API key with a little credit.

1. Go to https://dashboard.render.com → **New** → **Blueprint**.
2. Connect GitHub if asked, and pick **palak-oza/Tribunal_agentic_software**. Render reads `render.yaml`.
3. Render asks for **OPENROUTER_API_KEY**. Paste your key there. It is stored by Render, never in the repo.
4. Click **Apply**. The first build takes a few minutes. When the service shows **Live**, open its URL
   (like `https://tribunal-xxxx.onrender.com`).
5. Check: `<URL>/healthz` shows `{"status":"ok"}`, and the home page shows the case and the charge sheet.
6. Press **Convene the tribunal** and wait about a minute.

Good to know:
- The free plan sleeps after about 15 minutes without visits; the next visit takes up to a minute to wake it.
- The free plan's disk is wiped on restart, so old runs disappear after a restart or a new deploy.
- Every push to `main` redeploys the app (`autoDeploy: true`).
- To change the model: Render → the service → **Environment** → `TRIBUNAL_MODEL` → save (it redeploys).
  If a model answers HTTP 400, also set `TRIBUNAL_JSON_MODE` to `0`.
