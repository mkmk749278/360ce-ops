"""The market brain's MCP door and its machine tokens."""
from __future__ import annotations

import json
import os

os.environ.setdefault("OPS_SESSION_SECRET", "test-secret")
os.environ.setdefault("OPS_AUTH_TOKEN", "test-token")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.machine_tokens import MachineTokenStore  # noqa: E402
from app.main import app  # noqa: E402
from app.routes import mcp  # noqa: E402


class FakeEngine:
    def __init__(self, reply=None):
        self.calls = []
        self.reply = reply

    async def diag_run(self, key, args=None):
        self.calls.append((key, dict(args or {})))
        if self.reply is not None:
            return self.reply
        return {"ok": True, "key": key, "error": "", "result": {"echo": key}}


@pytest.fixture
def ctx(tmp_path):
    with TestClient(app) as c:
        real = app.state.engine_api
        app.state.machine_tokens = MachineTokenStore(str(tmp_path / "mt.json"))
        app.state.engine_api = FakeEngine()
        token, tid = app.state.machine_tokens.issue(label="hourly", ttl_sec=3600)
        try:
            yield c, token, tid
        finally:
            app.state.engine_api = real


def _rpc(c, token, method, params=None, id_=1):
    body = {"jsonrpc": "2.0", "id": id_, "method": method}
    if params is not None:
        body["params"] = params
    return c.post("/mcp", json=body, headers={"Authorization": f"Bearer {token}"})


def test_no_token_is_401_json_not_a_login_redirect(ctx):
    c, _, _ = ctx
    r = c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
               follow_redirects=False)
    assert r.status_code == 401 and "machine token" in r.json()["error"]


def test_an_app_or_guest_style_token_is_not_a_machine_token(ctx):
    c, _, _ = ctx
    assert _rpc(c, "4JKC6-64ME8-6JE1D-9YVFJ", "ping").status_code == 401


def test_initialize_and_tools_list(ctx):
    c, token, _ = ctx
    init = _rpc(c, token, "initialize", {"protocolVersion": mcp.PROTOCOL_VERSION})
    assert init.json()["result"]["capabilities"] == {"tools": {"listChanged": False}}
    names = {t["name"] for t in _rpc(c, token, "tools/list").json()["result"]["tools"]}
    assert names == set(mcp.TOOLS)


def test_a_notification_is_acknowledged_without_a_body(ctx):
    c, token, _ = ctx
    r = c.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 202


def test_each_tool_forwards_exactly_its_catalog_key(ctx):
    c, token, _ = ctx
    r = _rpc(c, token, "tools/call", {"name": "event_memory",
                                      "arguments": {"symbol": "ethusdt"}})
    res = r.json()["result"]
    assert res["isError"] is False and json.loads(res["content"][0]["text"]) == {
        "echo": "read.brain_memory"}
    assert app.state.engine_api.calls == [("read.brain_memory", {"symbol": "ETHUSDT", "limit": 20})]


def test_submit_review_carries_the_token_label_as_source_and_is_audited(ctx, tmp_path):
    c, token, _ = ctx
    review = {"model": "m", "actions": []}
    _rpc(c, token, "tools/call", {"name": "submit_review", "arguments": {"review": review}})
    assert app.state.engine_api.calls == [
        ("action.brain_submit", {"review": review, "source": "mcp:hourly"})]
    from app import audit
    rows = [e for e in audit.tail(app.state.settings.audit_log_path, limit=50)
            if e.get("action") == "mcp_tool_call"]
    assert rows and rows[0]["actor"] == "machine:hourly"


def test_the_scope_is_the_tool_table_and_nothing_else(ctx):
    c, token, tid = ctx
    r = _rpc(c, token, "tools/call", {"name": "kill_switch", "arguments": {}})
    assert r.json()["error"]["code"] == -32602
    assert app.state.engine_api.calls == []
    assert app.state.machine_tokens.list_tokens()[0]["denials"] == 1
    # Exactly one tool writes, and it is the review.
    writers = {n for n, (k, _d, _s) in mcp.TOOLS.items() if not k.startswith("read.")}
    assert writers == {"submit_review"}


def test_a_bad_symbol_never_reaches_the_engine(ctx):
    c, token, _ = ctx
    r = _rpc(c, token, "tools/call", {"name": "event_memory",
                                      "arguments": {"symbol": "../etc"}})
    assert r.json()["result"]["isError"] is True and app.state.engine_api.calls == []


def test_an_engine_failure_is_an_error_result_not_a_success(ctx):
    c, token, _ = ctx
    app.state.engine_api = FakeEngine(reply={"endpoint": "/x", "error": ""})
    res = _rpc(c, token, "tools/call", {"name": "market_pack"}).json()["result"]
    assert res["isError"] is True
    assert json.loads(res["content"][0]["text"])["transport_error"] == "no answer"


def test_revoke_is_effective_on_the_next_call(ctx):
    c, token, tid = ctx
    assert _rpc(c, token, "ping").status_code == 200
    assert app.state.machine_tokens.revoke(tid)
    assert _rpc(c, token, "ping").status_code == 401


def test_expired_token_is_refused(tmp_path):
    store = MachineTokenStore(str(tmp_path / "m.json"))
    token, _ = store.issue(label="x", ttl_sec=-1)
    assert store.verify(token) is None


def test_only_the_hash_is_persisted(tmp_path):
    p = tmp_path / "m.json"
    token, _ = MachineTokenStore(str(p)).issue(label="x", ttl_sec=60)
    assert token not in p.read_text()
    assert MachineTokenStore(str(p)).verify(token) is not None  # survives reload


def test_owner_can_mint_and_the_token_is_shown_once(ctx):
    c, _, _ = ctx
    c.post("/login", data={"password": "test-token"}, follow_redirects=False)
    r = c.post("/control/access/machine/issue", data={"label": "a", "ttl": "7d"},
               follow_redirects=False)
    assert r.status_code == 303
    first = c.get("/control/access").text
    assert "Market brain tokens" in first and 'id="new-machine-token">lmt_' in first
    assert "lmt_" not in c.get("/control/access").text  # never re-displayed


def test_a_guest_session_cannot_mint_or_reach_mcp_by_cookie(ctx):
    from app import guest_scope
    for path in ("/mcp", "/control/access/machine/issue", "/control/access/machine/revoke"):
        assert path in guest_scope.OWNER_ONLY


def test_arguments_are_bounded_before_the_engine(ctx):
    c, token, _ = ctx
    for tool, bad in (("event_memory", {"limit": 0}), ("event_memory", {"limit": True}),
                      ("submit_review", {}), ("submit_review", {"review": "text"}),
                      ("submit_review", {"review": {"summary": "x" * 30_000}})):
        res = _rpc(c, token, "tools/call", {"name": tool, "arguments": bad}).json()["result"]
        assert res["isError"] is True, (tool, bad)
    assert app.state.engine_api.calls == []


def test_a_rejected_review_is_readable_and_audited_as_rejected(ctx):
    c, token, _ = ctx
    app.state.engine_api = FakeEngine(reply={"ok": True, "error": "", "result": {
        "accepted": False, "errors": ["model and prompt_version are required"]}})
    res = _rpc(c, token, "tools/call", {"name": "submit_review",
                                        "arguments": {"review": {}}}).json()["result"]
    # Not a transport failure: the AI reads the reasons and corrects itself.
    assert res["isError"] is False
    assert json.loads(res["content"][0]["text"])["errors"]
    from app import audit
    row = next(e for e in audit.tail(app.state.settings.audit_log_path, limit=50)
               if e.get("action") == "mcp_tool_call")
    assert row["params"]["accepted"] is False
