"""Check that every model in models.json exists on OpenRouter (SPEC S12).

Run:  python -m app.check_models
It reads OpenRouter's public model list (no key needed, no cost) and prints each
participant's model as FOUND or MISSING, and FREE or PAID. Exit code 1 if any is
missing, costs money, or a version breaks its rule, so it can also act as a gate
before deployment.
"""
from __future__ import annotations

import sys

import httpx

from app.case_loader import load_panel
from app.versions import VERSIONS, VersionError, assignment, load_models

MODELS_URL = "https://openrouter.ai/api/v1/models"


def _is_free(model: dict) -> bool:
    pricing = model.get("pricing") or {}
    try:
        return float(pricing.get("prompt", 1)) == 0 and float(pricing.get("completion", 1)) == 0
    except (TypeError, ValueError):
        return False


def available_models(transport: httpx.BaseTransport | None = None) -> dict[str, bool]:
    """{model id: is free} for every model on OpenRouter's public list."""
    with httpx.Client(timeout=30, transport=transport) as client:
        resp = client.get(MODELS_URL)
    resp.raise_for_status()
    return {m["id"]: _is_free(m) for m in resp.json().get("data", []) if isinstance(m, dict) and "id" in m}


def check(config: dict | None = None, transport: httpx.BaseTransport | None = None) -> tuple[bool, list[str]]:
    panel = load_panel()
    names = {p.id: p.name for p in (*panel.advocates, *panel.judges)}
    lines, ok = [], True
    try:
        known = available_models(transport)
    except (httpx.HTTPError, ValueError) as exc:
        return False, [f"Could not read OpenRouter's model list: {type(exc).__name__}"]
    for version in VERSIONS:
        try:
            models = assignment(panel, version, config if config is not None else load_models())
        except VersionError as exc:
            lines.append(f"Version {version}: BROKEN — {exc}")
            ok = False
            continue
        lines.append(f"Version {version}:")
        for pid, model in models.items():
            found = model in known
            free = found and known[model]
            ok = ok and found and free
            price = "FREE" if free else ("PAID" if found else "-")
            lines.append(f"  {names[pid]:<20} {model:<52} {'FOUND' if found else 'MISSING':<8} {price}")
    return ok, lines


def main() -> int:
    ok, lines = check()
    print("\n".join(lines))
    print("All models found, all free." if ok else "Fix models.json before running these versions (a model is missing or costs money).")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
