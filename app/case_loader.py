"""Load a case folder (charge sheet, panel, profiles, formats) into memory.

Agents are data, not code: every profile is read from case/<id>/.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

CASES_DIR = Path(__file__).resolve().parent.parent / "case"


_SECTION = re.compile(r"^\*\*(.+?)\.\*\*\s*(.*?)(?=^\*\*.+?\.\*\*|\Z)", re.MULTILINE | re.DOTALL)


def profile_sections(profile: str) -> dict[str, str]:
    """Split a profile into its bold-labelled sections, e.g. {"Must admit": "...", "Limits": "..."}."""
    return {m.group(1).strip(): m.group(2).strip() for m in _SECTION.finditer(profile)}


@dataclass(frozen=True)
class Advocate:
    id: str
    name: str
    side: str  # "defence" or "prosecution"
    profile: str

    @property
    def sections(self) -> dict[str, str]:
        return profile_sections(self.profile)


@dataclass(frozen=True)
class Judge:
    id: str
    name: str
    lens: str
    profile: str

    @property
    def sections(self) -> dict[str, str]:
        return profile_sections(self.profile)


@dataclass(frozen=True)
class Panel:
    case_id: str
    default_charge_sheet: str
    evidence_rules: str
    advocate_format: str
    judge_format: str
    advocates: tuple[Advocate, ...]
    judges: tuple[Judge, ...]


def _read(folder: Path, rel: str) -> str:
    return (folder / rel).read_text(encoding="utf-8").strip()


def load_panel(case_id: str = "TRB-JS-001", cases_dir: Path = CASES_DIR) -> Panel:
    folder = cases_dir / case_id
    spec = json.loads(_read(folder, "panel.json"))
    advocates = tuple(
        Advocate(a["id"], a["name"], a["side"], _read(folder, a["file"])) for a in spec["advocates"]
    )
    judges = tuple(Judge(j["id"], j["name"], j["lens"], _read(folder, j["file"])) for j in spec["judges"])
    if len(advocates) != 4 or len(judges) != 3:
        raise ValueError("The panel must have 4 advocates and 3 judges")
    sides = sorted(a.side for a in advocates)
    if sides != ["defence", "defence", "prosecution", "prosecution"]:
        raise ValueError("The panel must have 2 defence and 2 prosecution advocates")
    return Panel(
        case_id=spec["case_id"],
        default_charge_sheet=_read(folder, "charge_sheet.md"),
        evidence_rules=_read(folder, "evidence_rules.md"),
        advocate_format=_read(folder, "formats/advocate.md"),
        judge_format=_read(folder, "formats/judge.md"),
        advocates=advocates,
        judges=judges,
    )
