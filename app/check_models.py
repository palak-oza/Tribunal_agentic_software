"""Check that every model in models.json exists on OpenRouter (SPEC S12).

Run:  python -m app.check_models          check the models in models.json and the settings in .env
      python -m app.check_models --free   list every free text model, marked THINKING or NORMAL
It reads OpenRouter's public model list (no key needed, no cost) and prints each
participant's model as FOUND or MISSING, with its price per million tokens (FREE for
free models). Exit code 1 if any is missing or a version breaks its rule, so it can
also act as a gate before deployment. (Until turn 14 a paid model also failed.)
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


def _price(model: dict) -> str:
    """'FREE', or '$in / $out per 1M tokens' from OpenRouter's per-token prices."""
    if _is_free(model):
        return "FREE"
    pricing = model.get("pricing") or {}
    try:
        return f"${float(pricing.get('prompt', 0)) * 1e6:.2f} in / ${float(pricing.get('completion', 0)) * 1e6:.2f} out per 1M"
    except (TypeError, ValueError):
        return "price unknown"


def available_models(transport: httpx.BaseTransport | None = None) -> dict[str, str]:
    """{model id: price label} for every model on OpenRouter's public list."""
    with httpx.Client(timeout=30, transport=transport) as client:
        resp = client.get(MODELS_URL)
    resp.raise_for_status()
    return {m["id"]: _price(m) for m in resp.json().get("data", []) if isinstance(m, dict) and "id" in m}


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
            ok = ok and found
            price = known.get(model, "-")
            lines.append(f"  {names[pid]:<20} {model:<45} {'FOUND' if found else 'MISSING':<8} {price}")
    return ok, lines


def _thinks(model: dict) -> bool:
    params = set(model.get("supported_parameters") or [])
    return bool(params & {"reasoning", "include_reasoning"})


def free_models(transport: httpx.BaseTransport | None = None) -> list[tuple[str, bool]]:
    """[(id, thinks)] for every free model that turns text into text, as OpenRouter's list describes it."""
    with httpx.Client(timeout=30, transport=transport) as client:
        resp = client.get(MODELS_URL)
    resp.raise_for_status()
    out = []
    for m in resp.json().get("data", []):
        if not isinstance(m, dict) or "id" not in m or not _is_free(m):
            continue
        arch = m.get("architecture") or {}
        if "text" not in (arch.get("output_modalities") or ["text"]):
            continue
        out.append((m["id"], _thinks(m)))
    return sorted(out, key=lambda x: (x[1], x[0]))


RECOMMENDED = {"TRIBUNAL_MAX_TOKENS": 16000, "TRIBUNAL_TIMEOUT": 180}


def check_settings(env: dict[str, str]) -> tuple[bool, list[str]]:
    """Flag settings that break runs on free reasoning models (lesson #12: a stale .env overrides new defaults)."""
    lines, ok = ["Settings (.env and environment):"], True
    if not env.get("OPENROUTER_API_KEY", "").strip():
        lines.append("  PROBLEM  OPENROUTER_API_KEY is not set")
        ok = False
    else:
        lines.append("  ok       OPENROUTER_API_KEY is set")
    if env.get("TRIBUNAL_MODEL", "").strip():
        lines.append(f"  PROBLEM  TRIBUNAL_MODEL={env['TRIBUNAL_MODEL']} replaces version 1's model; remove it to use models.json")
        ok = False
    for name, low in RECOMMENDED.items():
        value = env.get(name, "").strip()
        if not value:
            lines.append(f"  ok       {name} not set (default {low})")
            continue
        try:
            number = float(value)
        except ValueError:
            lines.append(f"  PROBLEM  {name}={value} is not a number")
            ok = False
            continue
        if number < low:
            lines.append(f"  PROBLEM  {name}={value} is too low for thinking models; set {low} or remove the line")
            ok = False
        else:
            lines.append(f"  ok       {name}={value}")
    reasoning = env.get("TRIBUNAL_REASONING", "default").strip().lower()
    if reasoning not in ("low", "medium", "high", "default", ""):
        lines.append(f"  PROBLEM  TRIBUNAL_REASONING={env['TRIBUNAL_REASONING']} must be low, medium, high or default")
        ok = False
    elif reasoning in ("low", "medium", "high"):
        lines.append(f"  PROBLEM  TRIBUNAL_REASONING={reasoning} switches thinking on for normal models; set default or remove the line")
        ok = False
    return ok, lines


def main() -> int:
    if "--free" in sys.argv[1:]:
        rows = free_models()
        for model_id, thinks in rows:
            print(f"{model_id:<55} {'THINKING' if thinks else 'NORMAL (not chat?)' if not model_id.endswith(':free') else 'NORMAL'}")
        print(f"{sum(not t for _, t in rows)} normal, {sum(t for _, t in rows)} thinking free text models.")
        return 0
    import os

    from app.main import _load_dotenv
    _load_dotenv()
    ok, lines = check()
    print("\n".join(lines))
    print("All models found." if ok else "Fix models.json before running these versions (a model is missing).")
    settings_ok, settings = check_settings(dict(os.environ))
    print("\n".join(settings))
    print("If a run fails with HTTP 402, the OpenRouter account needs credit; with HTTP 404 'No endpoints found matching"
          " your data policy', check OpenRouter: Settings > Privacy.")
    return 0 if ok and settings_ok else 1


if __name__ == "__main__":
    sys.exit(main())
