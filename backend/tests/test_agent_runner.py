"""Tests for backend/app/agent_runner.py. The agent subprocess is faked: no network, no key."""

import subprocess
import threading

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import agent_runner

HELD = (
    '[agent] SpendLock decision:\n{\n  "order_id": "ord_abc123",\n  "decision": "held"\n}\n'
    "[agent] I put headphones in the cart.\n"
    "Status: WAITING FOR YOUR APPROVAL (money reserved, not paid), EUR 89.00. Reason: Electronics."
)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    agent_runner._run.update(agent_runner._idle())
    app = FastAPI()
    app.include_router(agent_runner.router)
    with TestClient(app) as c:
        yield c
    agent_runner._run.update(agent_runner._idle())


def fake_execute(monkeypatch, result=None, exc=None, gate=None):
    calls = []

    def run(request, run_id, agent_id):
        calls.append((request, run_id, agent_id))
        if gate is not None:
            gate.wait(5)
        if exc is not None:
            raise exc
        return result

    monkeypatch.setattr(agent_runner, "_execute", run)
    return calls


def wait_done():
    agent_runner._worker.join(5)
    return agent_runner.current_run()


def test_scenarios_in_demo_order(client):
    data = client.get("/agent/scenarios").json()
    assert [s["id"] for s in data] == ["1", "4", "2", "3", "5", "6"]
    assert data[0]["label"] == "Pens & coffee"
    assert all(s["request"] for s in data)


def test_run_done_with_status_summary_and_order(client, monkeypatch):
    calls = fake_execute(monkeypatch, result=(0, HELD, ""))
    r = client.post("/agent/run", json={"request": "  buy   headphones "})
    assert r.status_code == 202
    run_id = r.json()["run_id"]
    assert r.json()["state"] == "running"
    run = wait_done()
    assert calls == [("buy headphones", run_id, "office-agent")]
    assert run["state"] == "done" and run["run_id"] == run_id
    assert run["summary"].startswith("Status: WAITING FOR YOUR APPROVAL")
    assert run["order_id"] == "ord_abc123"
    assert run["request"] == "buy headphones"
    assert run["started_at"] <= run["finished_at"]


def test_no_order_is_done_not_failed(client, monkeypatch):
    fake_execute(monkeypatch, result=(0, "[agent] Too expensive.\nStatus: NO ORDER (the agent did not check out).", ""))
    client.post("/agent/run", json={"request": "buy a car"})
    run = wait_done()
    assert run["state"] == "done" and run["summary"].startswith("Status: NO ORDER") and run["order_id"] is None


@pytest.mark.parametrize(
    "result, exc, summary",
    [
        ((3, "", "The model declined this request.\n"), None, "The model declined this request."),
        ((2, "", ""), None, "Agent exited with code 2"),
        ((0, "no status line", ""), None, "Agent exited with code 0"),
        (None, subprocess.TimeoutExpired(cmd="agent", timeout=90), "Agent timed out"),
        (None, OSError("no python"), "Agent could not start (OSError)"),
    ],
)
def test_failures(client, monkeypatch, result, exc, summary):
    fake_execute(monkeypatch, result=result, exc=exc)
    client.post("/agent/run", json={"request": "buy pens"})
    run = wait_done()
    assert run["state"] == "failed" and run["summary"] == summary


def test_busy_returns_409(client, monkeypatch):
    gate = threading.Event()
    fake_execute(monkeypatch, result=(0, "Status: PAID, EUR 4.90.", ""), gate=gate)
    assert client.post("/agent/run", json={"request": "buy pens"}).status_code == 202
    busy = client.post("/agent/run", json={"request": "buy coffee"})
    assert busy.status_code == 409 and "already" in busy.json()["detail"]
    gate.set()
    assert wait_done()["state"] == "done"
    assert client.post("/agent/run", json={"request": "buy coffee"}).status_code == 202  # free again
    wait_done()


def test_missing_key_returns_503(client, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    calls = fake_execute(monkeypatch, result=(0, "Status: PAID.", ""))
    r = client.post("/agent/run", json={"request": "buy pens"})
    assert r.status_code == 503 and "ANTHROPIC_API_KEY" in r.json()["detail"]
    assert calls == [] and agent_runner.current_run()["state"] == "idle"


@pytest.mark.parametrize("request_text", ["", "   ", "x" * 301])
def test_bad_request_is_422(client, request_text):
    assert client.post("/agent/run", json={"request": request_text}).status_code == 422


def test_idle_shape():
    agent_runner._run.update(agent_runner._idle())
    assert agent_runner.current_run() == {
        "run_id": None,
        "state": "idle",
        "request": None,
        "started_at": None,
        "finished_at": None,
        "summary": None,
        "order_id": None,
    }


def test_execute_runs_agent_without_shell(monkeypatch):
    seen = {}

    def fake_run(cmd, **kw):
        seen.update(cmd=cmd, **kw)
        return subprocess.CompletedProcess(cmd, 0, "Status: PAID.", "")

    monkeypatch.setattr(agent_runner.subprocess, "run", fake_run)
    assert agent_runner._execute("buy pens; rm -rf /", "run_1", "office-agent") == (0, "Status: PAID.", "")
    assert seen["cmd"][1:] == [str(agent_runner.AGENT_SCRIPT), "--", "buy pens; rm -rf /"]  # one argv item, no shell
    assert "shell" not in seen and seen["timeout"] == agent_runner.TIMEOUT_S
    assert seen["env"]["AGENT_RUN_ID"] == "run_1"


@pytest.mark.parametrize("request_text", ["-h", "--dry-run buy pens", "--scenario 2"])
def test_requests_starting_with_dash_reach_the_agent_as_text(request_text, tmp_path):
    """Real argparse in agent.py: after "--" the request is a positional, never an option."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("agent_cli", agent_runner.AGENT_SCRIPT)
    agent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(agent)
    got = {}

    def fake_run(request, dry_run=False):
        got.update(request=request, dry_run=dry_run)
        return "ok", "Status: PAID."

    agent.run = fake_run
    import sys as _sys

    argv = _sys.argv
    _sys.argv = ["agent.py", "--", request_text]
    try:
        assert agent.main() == 0
    finally:
        _sys.argv = argv
    assert got == {"request": request_text, "dry_run": False}
