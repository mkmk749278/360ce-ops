"""``/mcp`` — the hidden market brain's only door into the engine.

A stateless MCP server over Streamable HTTP: each ``POST /mcp`` carries one
JSON-RPC 2.0 message and gets one JSON response. It is authenticated by a
**machine token** (``app/machine_tokens.py``), never by the owner session or the
engine Bearer.

**The tool table below is the whole scope.** Each tool maps to ONE engine
diagnostic-catalog key; ops forwards the key and the engine decides what it may
do (``360-v2/src/diag_catalog.py``). Exactly one tool writes anything,
``submit_review``, and the engine records that review in a file no live setting,
signal or order reads (``360-v2/src/market_brain.py``).

Every ``tools/call`` is audited (actor ``machine:<label>``), success or not.
"""
from __future__ import annotations

import json
import re
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from app import audit

router = APIRouter()

PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {"name": "360ce-ops-market-brain", "version": "1"}
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,20}USDT$")
_EMPTY = {"type": "object", "properties": {}, "additionalProperties": False}

#: name -> (catalog key, description, input schema). The whole scope. The engine
#: owns the review's rules and names every one a review breaks, so they are not
#: copied here to drift.
TOOLS: dict[str, tuple[str, str, dict]] = {
    "market_pack": (
        "read.brain_pack",
        "Read first. Every coin's moves, movement size, volume, funding and open interest; "
        "the US release calendar; insider unlocks; the engine's own open and closed book; "
        "running imaginary actions; the last week's event diary; your scored record; and "
        "the rules a review must meet.", _EMPTY),
    "event_memory": (
        "read.brain_memory",
        "Past events, newest first, with the time we first saw each and what Bitcoin and "
        "the named coin did 1, 4, 12 and 24 hours later. All filters are optional.",
        {"type": "object", "additionalProperties": False, "properties": {
            "kind": {"type": "string", "maxLength": 20},
            "symbol": {"type": "string", "description": "for example ETHUSDT"},
            "text": {"type": "string", "maxLength": 80},
            "limit": {"type": "integer", "minimum": 1, "maximum": 100}}}),
    "submit_review": (
        "action.brain_submit",
        "Record this hour's review: forecasts, diary events and imaginary actions. All or "
        "nothing: a rejected review records nothing and names every rule it broke.",
        {"type": "object", "required": ["review"], "additionalProperties": False,
         "properties": {"review": {"type": "object"}}}),
    "scoreboard": (
        "read.brain_report",
        "How the forecasts and imaginary actions have scored, with pass marks and missed "
        "hours. Not needed in an hourly run: your record is already in market_pack.", _EMPTY),
}


def _rpc(id_: Any, *, result: Any = None, error: tuple[int, str] | None = None) -> JSONResponse:
    body: dict[str, Any] = {"jsonrpc": "2.0", "id": id_}
    if error:
        body["error"] = {"code": error[0], "message": error[1]}
    else:
        body["result"] = result
    return JSONResponse(body)


def _auth(request: Request) -> dict[str, Any] | None:
    store = getattr(request.app.state, "machine_tokens", None)
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if store is None or scheme.lower() != "bearer":
        return None
    return store.verify(token.strip())


def _tool_args(name: str, args: Any, label: str) -> dict[str, Any]:
    """The engine args for *name*, or ValueError. Ops passes no free-form target."""
    args = args if isinstance(args, dict) else {}
    if name == "event_memory":
        out: dict[str, Any] = {}
        for key, longest in (("kind", 20), ("text", 80)):
            if args.get(key):
                out[key] = str(args[key])[:longest]
        if args.get("symbol"):
            out["symbol"] = str(args["symbol"]).upper()
            if not _SYMBOL_RE.match(out["symbol"]):
                raise ValueError("symbol must look like XXXUSDT")
        limit = args.get("limit", 20)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be an integer 1-100")
        return dict(out, limit=limit)
    if name == "submit_review":
        review = args.get("review")
        if not isinstance(review, dict):
            raise ValueError("review must be an object")
        if len(json.dumps(review)) > 20_000:
            raise ValueError("review too large")
        return {"review": review, "source": f"mcp:{label}"}
    return {}


@router.get("/mcp")
async def mcp_get() -> Response:
    # Stateless server: no server-initiated stream.
    return Response(status_code=405, headers={"Allow": "POST"})


@router.post("/mcp")
async def mcp_post(request: Request) -> Response:
    rec = _auth(request)
    if rec is None:
        return JSONResponse({"error": "invalid, expired or revoked machine token"},
                            status_code=401,
                            headers={"WWW-Authenticate": "Bearer"})
    try:
        msg = await request.json()
    except Exception:  # noqa: BLE001
        return _rpc(None, error=(-32700, "parse error"))
    if isinstance(msg, list):
        return _rpc(None, error=(-32600, "batches are not supported"))
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _rpc(None, error=(-32600, "invalid request"))
    method, id_ = msg.get("method"), msg.get("id")
    if id_ is None:  # a notification — acknowledged, no body
        return Response(status_code=202)

    if method == "initialize":
        return _rpc(id_, result={
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVER_INFO,
            "instructions": (
                "Hidden test. Read market_pack, then send one review per hour with "
                "submit_review. Nothing recorded here changes a live signal or order."),
        })
    if method == "ping":
        return _rpc(id_, result={})
    if method == "tools/list":
        return _rpc(id_, result={"tools": [
            {"name": n, "description": d, "inputSchema": s}
            for n, (_k, d, s) in TOOLS.items()]})
    if method != "tools/call":
        return _rpc(id_, error=(-32601, f"method not found: {method}"))

    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
    name = str(params.get("name") or "")
    label = str(rec.get("label") or "market-brain")
    settings = request.app.state.settings
    entry = TOOLS.get(name)
    if entry is None:
        request.app.state.machine_tokens.record_denial(rec["id"])
        audit.record(settings.audit_log_path, action="mcp_denied",
                     params={"tool": name}, result={}, ok=False, actor=f"machine:{label}")
        return _rpc(id_, error=(-32602, f"unknown tool: {name}"))
    key = entry[0]
    try:
        engine_args = _tool_args(name, params.get("arguments"), label)
    except ValueError as exc:
        return _rpc(id_, result={"isError": True,
                                 "content": [{"type": "text", "text": str(exc)}]})

    out = await request.app.state.engine_api.diag_run(key, engine_args)
    # The engine envelope always carries `ok`; ops' transport wrapper never does.
    # Key presence, never truthiness (CLAUDE.md 2026-09-03).
    if isinstance(out, dict) and "ok" in out:
        ok, payload = bool(out["ok"]), (out.get("result") if out["ok"] else out)
    else:
        ok, payload = False, {"transport_error": (out or {}).get("error") or "no answer",
                              "endpoint": (out or {}).get("endpoint")}
    # What came back goes in `params`: the audit row flattens `result` to "ok".
    seen: dict[str, Any] = {"tool": name, "key": key, "symbol": engine_args.get("symbol")}
    if name == "submit_review" and isinstance(payload, dict):
        seen["accepted"] = payload.get("accepted")
    audit.record(settings.audit_log_path, action="mcp_tool_call", params=seen,
                 result={"error": "the engine call failed"}, ok=ok, actor=f"machine:{label}")
    return _rpc(id_, result={"isError": not ok, "content": [
        {"type": "text", "text": json.dumps(payload, default=str)}]})
