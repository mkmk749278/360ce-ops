"""`/signals/market-brain`, driven by the engine's own report, not a hand-made one."""
from __future__ import annotations

import os
import sys
import time
from types import SimpleNamespace

os.environ.setdefault("OPS_SESSION_SECRET", "test-secret")
os.environ.setdefault("OPS_AUTH_TOKEN", "test-token")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.routes import market_brain as page  # noqa: E402
from app.routes import mcp  # noqa: E402
from tests.engine_repo import ABSENT, ENGINE_REPO  # noqa: E402

URL = "/signals/market-brain"
EMPTY = {"ok": True, "error": "", "result": {
    "applied": False, "reviews": 0, "rejected": 2, "test": None}}


class FakeEngine:
    def __init__(self, reply):
        self.reply = reply

    async def diag_run(self, key, args=None):
        assert key == "read.brain_report"
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def _get(reply):
    with TestClient(app) as c:
        real = app.state.engine_api
        app.state.engine_api = FakeEngine(reply)
        try:
            c.post("/login", data={"password": "test-token"}, follow_redirects=False)
            r = c.get(URL)
        finally:
            app.state.engine_api = real
    assert r.status_code == 200
    return r.text


@pytest.mark.parametrize("reply,shown", [
    (EMPTY, "WAITING"),
    ({"ok": False, "error": "unknown catalog entry"}, "NOT REPORTED"),
    ({"ok": False, "error": "OperationalError: locked"}, "FAILED"),
    ({"ok": True, "error": "", "result": {}}, "FAILED"),
    ({"endpoint": "/x", "error": ""}, "NO ANSWER"),   # a blank timeout is still a failure
    (None, "NO ANSWER"),
    (RuntimeError("boom"), "NO ANSWER"),
])
def test_each_empty_state_says_which_it_is(reply, shown):
    html = _get(reply)
    assert f">{shown}</span>" in html
    for other in {"WAITING", "NOT REPORTED", "FAILED", "NO ANSWER"} - {shown}:
        assert f">{other}</span>" not in html
    assert "Pass mark" not in html


def _engine():
    if not (ENGINE_REPO / "src" / "market_brain.py").exists():
        pytest.skip(ABSENT)
    if str(ENGINE_REPO) not in sys.path:
        sys.path.insert(0, str(ENGINE_REPO))
    from src import diag_catalog, market_brain
    return diag_catalog, market_brain


@pytest.fixture
def report(tmp_path):
    """Two tests' worth of reviews through the engine's real submit and report."""
    _, mb = _engine()
    import numpy as np

    path, start = str(tmp_path / "b.sqlite"), time.time() - 40 * 3600

    def snap(now):
        t = np.arange(now // 300 * 300 - 499 * 300, now // 300 * 300, 300) * 1000.0
        close = np.linspace(100, 110, len(t))
        return {"now": now, "universe": ["ETHUSDT"],
                "bars": {"BTCUSDT": {"5m": {"open_time": t, "close": close}}}}

    out = None
    for i in range(30):
        body = {"model": "claude-x", "prompt_version": "1" if i < 5 else "2",
                "summary": f"hour {i} <b>bold</b>",
                "forecasts": [{"symbol": "BTCUSDT", "horizon_h": h, "p_up": 0.5, "p_flat": 0.3,
                               "p_down": 0.2, "p_large": 0.1} for h in (4, 12, 24)],
                "events": [{"key": "fed-speech", "kind": "macro", "title": "Fed speech",
                            "urls": ["https://a.com/x"]}] if i == 6 else [],
                "actions": [{"kind": "block_side", "side": "LONG", "hours": 3, "reason": "weak",
                             "basis": {"type": "forecast"}}] if i == 8 else []}
        out = mb.submit(body, snap(start + i * 3600), path=path)
        assert out["accepted"], out
    trades = [{"dispatch_timestamp": start + (8 + k / 10) * 3600, "symbol": "ETHUSDT",
               "terminal_outcome_timestamp": start + 20 * 3600, "direction": "LONG",
               "entry": 100.0, "first_observed_price": 100.0, "pnl_pct": -1.0,
               "outcome_label": "SL_HIT"} for k in range(1, 60)]
    return {"ok": True, "error": "", "result": mb.report(snap(time.time()), trades, [], path=path)}


def test_the_page_renders_the_engines_own_report(report):
    html = _get(report)
    assert "claude-x" in html and "prompt 2" in html
    assert "Fed speech" in html and "Block one side" in html
    assert "Skipped trades did worse than kept trades" in html
    assert "Earlier tests" in html
    assert "&lt;b&gt;bold" in html and "<b>bold" not in html   # AI text is never markup
    assert "Undefined" not in html and "built-in method" not in html
    assert report["result"]["test"]["cut"]["affected"] > 0


def test_every_tool_names_an_entry_the_engine_has():
    catalog, _ = _engine()
    keys = {e["key"] if isinstance(e, dict) else e.key for e in catalog._REGISTRY.values()}
    assert {k for k, _d, _s in mcp.TOOLS.values()} <= keys


def test_every_engine_action_has_a_plain_name():
    _, mb = _engine()
    assert set(page.ACTION_LABELS) == set(mb.ACTIONS)


def test_target_reads_as_words():
    assert page.target({"symbol": None, "strategy": "S", "side": "LONG"}) == "S LONG"
    assert page.target(vars(SimpleNamespace(symbol="ETHUSDT"))) == "ETHUSDT"
