# The Tribunal as a container. Runs on any host that runs Docker images for free
# (Hugging Face Spaces, Render, Koyeb, Railway). The API key is never baked in:
# set OPENROUTER_API_KEY as a secret in the host's settings.
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# runs are kept in /tmp (writable on every host; wiped when the host restarts)
ENV TRIBUNAL_DB=/tmp/tribunal.sqlite3 \
    PORT=7860 \
    PYTHONUNBUFFERED=1

EXPOSE 7860
# PORT is 7860 for Hugging Face Spaces; Render, Koyeb and Railway set their own PORT
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
