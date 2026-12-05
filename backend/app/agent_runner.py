"""Run the shopping agent from the dashboard ("Ask your agent" panel). Owner: Tezqx.

Contract (board #2, Feature 0):
    GET  /agent/scenarios           -> [{id, label, request}] in demo order
    POST /agent/run {request, agent_id?}
                                    -> 202 {run_id, state: "running"}
                                    -> 409 if a run is already going
                                    -> 503 if ANTHROPIC_API_KEY is missing
    current_run() -> {run_id, state: idle|running|done|failed, request,
                      started_at, finished_at, summary, order_id}   (for /events)

The agent runs as a subprocess (`python agent/agent.py <request>`, no shell) in a
background thread, one at a time, with a hard timeout: a subprocess can be killed,
a thread cannot. agent.py exits 0 when it finished and prints the code-built
"Status: ..." line last; its steps reach the dashboard through /agent-log, tagged
with AGENT_RUN_ID.
"""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from . import store

ROOT = Path(__file__).resolve().parents[2]
AGENT_SCRIPT = ROOT / "agent" / "agent.py"
TIMEOUT_S = 90
ORDER_ID = re.compile(r'"order_id":\s*"([A-Za-z0-9_-]+)"')

router = APIRouter()

_lock = threading.Lock()
_run: dict = {}
_worker: Optional[threading.Thread] = None  # the running thread, kept for tests


def _idle() -> dict:
    return {
        "run_id": None,
        "state": "idle",
        "request": None,
        "started_at": None,
        "finished_at": None,
        "summary": None,
        "order_id": None,
    }


_run.update(_idle())


def current_run() -> dict:
    """Snapshot of the latest run, for GET /events."""
    with _lock:
        return dict(_run)


def reset() -> None:
    """Forget a finished run (a running one keeps going)."""
    with _lock:
        if _run["state"] != "running":
            _run.update(_idle())


class RunRequest(BaseModel):
    request: str = Field(min_length=1, max_length=300)
    agent_id: Optional[str] = Field(default=None, max_length=64)

    @field_validator("request")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("request must not be blank")
        return v


def _load_agent_module():
    """Import agent/agent.py for its SCENARIOS and SCENARIO_LABELS."""
    spec = importlib.util.spec_from_file_location("spendlock_agent", AGENT_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@router.get("/agent/scenarios")
def scenarios() -> list[dict]:
    agent = _load_agent_module()
    labels = getattr(agent, "SCENARIO_LABELS", {})
    order = list(labels) + [k for k in agent.SCENARIOS if k not in labels]
    return [{"id": k, "label": labels.get(k, f"Scenario {k}"), "request": agent.SCENARIOS[k]} for k in order]


def _execute(request: str, run_id: str, agent_id: str) -> tuple[int, str, str]:
    """Run the agent once. Returns (exit_code, stdout, stderr). Raises subprocess.TimeoutExpired."""
    env = {**os.environ, "AGENT_RUN_ID": run_id, "AGENT_ID": agent_id, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run(
        # "--" ends option parsing: a request like "-h" or "--dry-run buy pens" stays plain text.
        [sys.executable, str(AGENT_SCRIPT), "--", request],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_S,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _last_line(text: str) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""


def _finish(run_id: str, **fields) -> None:
    with _lock:
        if _run["run_id"] == run_id:  # ignore a stale thread after a reset
            _run.update(fields, finished_at=time.time())


def _work(request: str, run_id: str, agent_id: str) -> None:
    try:
        code, out, err = _execute(request, run_id, agent_id)
    except subprocess.TimeoutExpired:
        store.add_log("agent", f"[{run_id}] Agent timed out after {TIMEOUT_S} s")
        _finish(run_id, state="failed", summary="Agent timed out")
        return
    except Exception as e:  # could not start the agent at all
        store.add_log("agent", f"[{run_id}] Agent could not start: {type(e).__name__}")
        _finish(run_id, state="failed", summary=f"Agent could not start ({type(e).__name__})")
        return

    last = _last_line(out)
    orders = ORDER_ID.findall(out or "")
    if code == 0 and last.startswith("Status:"):
        _finish(run_id, state="done", summary=last, order_id=orders[-1] if orders else None)
    else:
        reason = _last_line(err) or f"Agent exited with code {code}"
        _finish(run_id, state="failed", summary=reason[:300], order_id=orders[-1] if orders else None)


@router.post("/agent/run", status_code=202)
def start_run(body: RunRequest) -> dict:
    global _worker
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(503, "The agent needs a Claude API key: set ANTHROPIC_API_KEY in .env and restart.")
    run_id = f"run_{uuid.uuid4().hex[:8]}"
    agent_id = body.agent_id or "office-agent"
    with _lock:
        if _run["state"] == "running":
            raise HTTPException(409, "The agent is already shopping. Wait for it to finish.")
        _run.update(_idle())
        _run.update(run_id=run_id, state="running", request=body.request, started_at=time.time())
    store.add_log("agent", f"[{run_id}] Dashboard asked the agent: {body.request}")
    _worker = threading.Thread(target=_work, args=(body.request, run_id, agent_id), daemon=True)
    _worker.start()
    return {"run_id": run_id, "state": "running"}
