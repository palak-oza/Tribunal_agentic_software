"""FastAPI app: the Tribunal's API and interface."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Callable

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import charge_sheet as cs
from app.case_loader import load_panel
from app.llm import LLMClient, LLMError, OpenRouterClient
from app.storage import Store
from app.workflow import run_tribunal

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).resolve().parent / "static"


def _load_dotenv(path: Path = ROOT / ".env") -> None:
    """Minimal .env reader so the key never needs to be in code or shell history."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$", line)
        if m and m.group(1) not in os.environ:
            os.environ[m.group(1)] = m.group(2)


class RunRequest(BaseModel):
    charge_sheet: str


def create_app(
    client_factory: Callable[[], LLMClient] | None = None, db_path: str | None = None
) -> FastAPI:
    _load_dotenv()
    app = FastAPI(title="The Tribunal")
    panel = load_panel()
    store = Store(db_path or os.environ.get("TRIBUNAL_DB", str(ROOT / "data" / "tribunal.sqlite3")))
    make_client = client_factory or OpenRouterClient.from_env

    async def execute(run_id: str, sheet: str) -> None:
        try:
            client = make_client()
        except LLMError as exc:
            store.finish(run_id, "failed", os.environ.get("TRIBUNAL_MODEL", ""), {
                "status": "failed", "arguments": {}, "verdicts": None, "calls": [],
                "failure": {"stage": "setup", "agent": "-", "reason": str(exc)},
            })
            return
        result = await run_tribunal(
            panel, sheet, client, on_progress=lambda stage, done, total: store.progress(run_id, stage, done, total)
        )
        store.finish(run_id, result.status, result.model, result.to_dict())

    @app.get("/api/case")
    def get_case() -> dict[str, Any]:
        fields = cs.parse_fields(panel.default_charge_sheet)
        return {
            "case_id": panel.case_id,
            "question": fields.get("Question", ""),
            "charge_sheet": panel.default_charge_sheet,
            "advocates": [{"id": a.id, "name": a.name, "side": a.side} for a in panel.advocates],
            "judges": [{"id": j.id, "name": j.name, "lens": j.lens} for j in panel.judges],
        }

    @app.post("/api/runs", status_code=202)
    async def create_run(req: RunRequest, background: BackgroundTasks):
        checked = cs.validate(req.charge_sheet)
        if not checked.ok:
            return JSONResponse(status_code=422, content={"errors": checked.errors})
        run_id = store.create(req.charge_sheet)
        background.add_task(execute, run_id, req.charge_sheet)
        return {"id": run_id}

    def _row(run_id: str) -> dict[str, Any]:
        row = store.get(run_id)
        if row is None:
            raise HTTPException(status_code=404, detail="No run with this id")
        return row

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        """The protocol. Verdicts appear only for a complete run (S7, S8)."""
        row = _row(run_id)
        result = row["result"] or {}
        complete = row["status"] == "complete"
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "status": row["status"],
            "stage": row["stage"],
            "done": row["done"],
            "total": row["total"],
            "model": row["model"],
            "seconds": result.get("seconds"),
            "usage": result.get("usage"),
            "failure": result.get("failure"),
            "arguments": result.get("arguments") if complete else None,
            "verdicts": result.get("verdicts") if complete else None,
        }

    @app.get("/api/runs/{run_id}/record")
    def get_record(run_id: str) -> dict[str, Any]:
        """The full record for audit: charge sheet, every prompt, raw response and error (S9)."""
        return _row(run_id)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


app = create_app()
