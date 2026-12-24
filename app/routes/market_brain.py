"""``/signals/market-brain`` — is the hidden AI test any good, in one page.

Engine ``src/market_brain.py``. Every figure here is computed there and read
through ``read.brain_report``; ops computes none of it, so the page cannot grade
the test on different arithmetic than the engine's.

Registered before ``signal_detail``, which owns ``/signals/{signal_id}``.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

router = APIRouter()

#: Our wording for the engine's action names. An unknown one shows as it came.
ACTION_LABELS = {
    "pause_market": "Pause all new signals",
    "pause_coin": "Pause one coin",
    "block_side": "Block one side",
    "halve_size": "Halve size",
    "raise_size": "Raise size by a quarter",
    "release_strategy": "Let a held-back strategy through",
}
FORECAST_ROWS = (("btc_all", "Bitcoin, all"), ("btc_4h", "Bitcoin, 4 hours"),
                 ("btc_12h", "Bitcoin, 12 hours"), ("btc_24h", "Bitcoin, 24 hours"),
                 ("coins", "Other coins"))


def classify(payload: Any) -> tuple[str, str]:
    """``(state, detail)``. The engine's envelope always carries ``ok``; ops' own
    transport failure never does. Key presence, never truthiness."""
    if not isinstance(payload, dict) or "ok" not in payload:
        return "unreachable", str((payload or {}).get("error") or "no answer") \
            if isinstance(payload, dict) else "no answer"
    if not payload["ok"]:
        error = str(payload.get("error") or "")
        return ("not_reported" if "unknown catalog entry" in error else "failed"), error
    result = payload.get("result")
    if not isinstance(result, dict) or "applied" not in result:
        return "failed", "the engine answered in a shape this page does not know"
    return ("ok" if result.get("test") else "waiting"), ""


def target(action: dict[str, Any]) -> str:
    return " ".join(str(action[k]) for k in ("symbol", "strategy", "side") if action.get(k))


@router.get("/signals/market-brain")
async def market_brain_page(request: Request):
    try:
        payload = await request.app.state.engine_api.diag_run("read.brain_report", {})
    except Exception as exc:  # noqa: BLE001 — a named state, never a 500
        payload = {"error": f"{type(exc).__name__}: {exc}"}
    state, detail = classify(payload)
    report = payload["result"] if state in ("ok", "waiting") else {}
    return request.app.state.templates.TemplateResponse(
        "market_brain.html",
        {"request": request, "active": "market_brain", "state": state, "detail": detail,
         "r": report, "t": report.get("test") or {}, "labels": ACTION_LABELS,
         "forecast_rows": FORECAST_ROWS, "target": target})
