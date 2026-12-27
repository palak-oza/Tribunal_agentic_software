"""Write every stored run into the repository's audit trail (SPEC S9).

Run:  python -m app.export_runs
Reads the local database (TRIBUNAL_DB, default data/tribunal.sqlite3) and writes
  docs/audit/runs/runs-log.md      one row per run, newest first
  docs/audit/runs/run-<id>.json    the full record of each run
It writes nothing if any record contains text that looks like an API key (S10).
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from app.case_loader import load_panel
from app.storage import Store

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "audit" / "runs"
_KEY_LIKE = re.compile(r"sk-or-[A-Za-z0-9_-]{8,}")


def _cell(text: object, limit: int = 160) -> str:
    s = " ".join(str(text or "").split()).replace("|", "/")
    return s if len(s) <= limit else s[: limit - 1] + "…"


def _models_cell(models: dict | None) -> str:
    if not models:
        return ""
    distinct = sorted(set(models.values()))
    return distinct[0] if len(distinct) == 1 else "; ".join(f"{pid}: {m}" for pid, m in models.items())


def log_rows(rows: list[dict], judge_names: dict[str, str]) -> list[str]:
    lines = [
        "| Run | When (UTC) | Version | Status | Models | Seconds | Tokens | Verdicts (each judge alone) | Failure or warnings |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        result = row.get("result") or {}
        verdicts = result.get("verdicts") if row["status"] == "complete" else None
        verdict_cell = "; ".join(f"{judge_names.get(j, j)}: {v.get('verdict')}" for j, v in (verdicts or {}).items())
        note = ""
        failure = result.get("failure")
        if failure:
            note = f"{failure.get('stage')} · {failure.get('agent')}: {failure.get('reason')}"
        elif verdicts:
            warned = [judge_names.get(j, j) for j, v in verdicts.items() if v.get("copy_warning")]
            note = ("copy warning: " + ", ".join(warned)) if warned else ""
        tokens = (result.get("usage") or {}).get("total_tokens", "")
        lines.append(
            f"| [{row['id']}](run-{row['id']}.json) | {row['created_at']} | {row.get('version', 1)} | {row['status']} "
            f"| {_cell(_models_cell(result.get('models')) or row.get('model'), 120)} | {result.get('seconds', '')} "
            f"| {tokens} | {_cell(verdict_cell)} | {_cell(note, 220)} |"
        )
    return lines


def export(store: Store, out: Path = OUT) -> int:
    panel = load_panel()
    judge_names = {j.id: j.name for j in panel.judges}
    rows = [r for r in store.recent(100000) if r["status"] != "running"]
    texts = {r["id"]: json.dumps(r, indent=2, ensure_ascii=False) for r in rows}
    leaks = [rid for rid, text in texts.items() if _KEY_LIKE.search(text)]
    if leaks:
        raise SystemExit(f"Refusing to export: runs {', '.join(leaks)} contain text that looks like an API key.")
    out.mkdir(parents=True, exist_ok=True)
    for rid, text in texts.items():
        (out / f"run-{rid}.json").write_text(text + "\n", encoding="utf-8")
    complete = sum(r["status"] == "complete" for r in rows)
    header = [
        "# Run log",
        "",
        "Every run of the Tribunal kept in the local database, written by `python -m app.export_runs`.",
        "Each run's full record (charge sheet, every prompt, raw answer, error, tokens and timing) is in its JSON file.",
        "The verdicts column lists each judge's own verdict; the Tribunal never combines them.",
        "",
        f"{len(rows)} runs: {complete} complete, {len(rows) - complete} failed.",
        "",
    ]
    (out / "runs-log.md").write_text("\n".join(header + log_rows(rows, judge_names)) + "\n", encoding="utf-8")
    return len(rows)


def main() -> int:
    from app.main import ROOT as APP_ROOT, _load_dotenv
    _load_dotenv()
    db = os.environ.get("TRIBUNAL_DB", str(APP_ROOT / "data" / "tribunal.sqlite3"))
    if not Path(db).exists():
        print(f"No database at {db}: no runs to export.")
        return 1
    n = export(Store(db))
    print(f"Wrote {n} runs to {OUT.relative_to(ROOT)} (runs-log.md and one JSON file per run).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
