"""The two versions of the Tribunal (SPEC S12).

Version 1: the same model plays all 7 participants.
Version 2: each of the 7 participants is played by a different model.
Everything else — charge sheet, profiles, sequence, output formats, gates — is the same.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from app.case_loader import Panel

MODELS_FILE = Path(__file__).resolve().parent.parent / "models.json"
VERSIONS = (1, 2)


class VersionError(ValueError):
    """The model set-up of a version is incomplete or breaks its rule."""


def load_models(path: Path = MODELS_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def assignment(panel: Panel, version: int, config: dict | None = None) -> dict[str, str]:
    """Return {participant id: model id} for all 7 participants of the given version.

    TRIBUNAL_MODEL, when set, replaces the model of version 1 (so a deployment can change it
    without a commit); version 2 is read only from models.json so its 7 models stay on record.
    """
    if version not in VERSIONS:
        raise VersionError(f"Unknown version {version!r}; the Tribunal has versions 1 and 2")
    config = config if config is not None else load_models()
    ids = [a.id for a in panel.advocates] + [j.id for j in panel.judges]
    if version == 1:
        model = os.environ.get("TRIBUNAL_MODEL", "").strip() or str(config.get("version_1", {}).get("model", "")).strip()
        if not model:
            raise VersionError("Version 1 has no model: set version_1.model in models.json")
        return {pid: model for pid in ids}
    table = config.get("version_2", {})
    missing = [pid for pid in ids if not str(table.get(pid, "")).strip()]
    if missing:
        raise VersionError("Version 2 has no model for: " + ", ".join(missing))
    models = {pid: str(table[pid]).strip() for pid in ids}
    seen: dict[str, str] = {}
    for pid, model in models.items():
        if model in seen:
            raise VersionError(f"Version 2 needs 7 different models, but {seen[model]} and {pid} both use {model}")
        seen[model] = pid
    return models
