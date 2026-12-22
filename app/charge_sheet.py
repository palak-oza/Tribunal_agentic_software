"""Parse and validate a submitted charge sheet (SPEC §4.1)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

REQUIRED_FIELDS = (
    "Case ID",
    "Source",
    "Defendant",
    "Deceased",
    "What happened",
    "Question",
    "Allowed verdicts",
    "Type of judgment",
    "Agreed factual record",
)
OPTIONAL_FIELDS = ("Open questions", "Note to the judges")
ALLOWED_VERDICTS = "JUSTIFIED or NOT JUSTIFIED"

_HEADING = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class ChargeSheetResult:
    fields: dict[str, str]
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def parse_fields(text: str) -> dict[str, str]:
    """Split markdown into {heading: body} for each '## Heading' section."""
    matches = list(_HEADING.finditer(text))
    fields: dict[str, str] = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        fields[m.group(1).strip()] = text[m.end():end].strip()
    return fields


def validate(text: str) -> ChargeSheetResult:
    fields = parse_fields(text or "")
    lowered = {k.lower(): k for k in fields}
    normalised: dict[str, str] = {}
    errors: list[str] = []
    for name in REQUIRED_FIELDS + OPTIONAL_FIELDS:
        key = lowered.get(name.lower())
        if key is not None:
            normalised[name] = fields[key]
    for name in REQUIRED_FIELDS:
        if not normalised.get(name):
            errors.append(f"Missing or empty field: {name}")
    verdicts = normalised.get("Allowed verdicts")
    if verdicts and verdicts.strip() != ALLOWED_VERDICTS:
        errors.append(f"Allowed verdicts must be exactly '{ALLOWED_VERDICTS}'")
    return ChargeSheetResult(fields=normalised, errors=errors)
