import asyncio
import logging
import threading
from collections.abc import Callable

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, WebSocket
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect

from app.agents import orchestrator
from app.api.v1.common import plain
from app.db.models.governance import AgentRun, Finding
from app.db.models.org import User
from app.db.session import get_engine, get_session
from app.security.deps import audit, require
from app.security.permissions import areas
from app.security.tokens import read_token
from app.services import events
from app.services.llm import get_llm

log = logging.getLogger(__name__)
router = APIRouter(tags=["agents"])

# which area a user needs to read an agent's output
OUTPUT_AREA = {"sales": "sales_people", "workforce": "workforce", "finance": "finance",
               "marketing": "marketing_spend", "publicity": "publicity", "executive": "audit"}

_running = threading.Lock()


def _run_json(db: Session, run: AgentRun, user: User) -> dict:
    visible = OUTPUT_AREA[run.agent] in areas(user)
    findings = None
    if visible:
        findings = [f.payload for f in db.scalars(
            select(Finding).where(Finding.run_id == run.id).order_by(Finding.id))]
    levels = [f["confidence"] for f in findings or [] if f.get("confidence") is not None]
    return plain({
        "run_id": run.id, "agent": run.agent, "status": run.status,
        "started_at": run.started_at, "finished_at": run.finished_at,
        "error": run.error if visible else None, "llm_cost": run.llm_cost,
        "confidence": round(sum(levels) / len(levels), 2) if levels else None,
        "findings": findings,
    })


@router.get("/agents")
def status(user: User = Depends(require("agents")), db: Session = Depends(get_session)) -> dict:
    items = []
    for name in orchestrator.AGENTS:
        run = db.scalars(select(AgentRun).where(AgentRun.agent == name)
                         .order_by(AgentRun.id.desc()).limit(1)).first()
        items.append(_run_json(db, run, user) if run else
                     {"agent": name, "status": "never run", "findings": None})
    return {"items": items, "llm_available": get_llm().available}


@router.get("/agents/runs")
def runs(limit: int = 50, user: User = Depends(require("agents")),
         db: Session = Depends(get_session)) -> dict:
    rows = db.scalars(select(AgentRun).order_by(AgentRun.id.desc()).limit(min(max(limit, 1), 200)))
    return {"items": [{k: v for k, v in _run_json(db, r, user).items() if k != "findings"}
                      for r in rows]}


@router.get("/agents/runs/{run_id}")
def one_run(run_id: int, user: User = Depends(require("agents")),
            db: Session = Depends(get_session)) -> dict:
    run = db.get(AgentRun, run_id)
    if not run:
        raise HTTPException(404, "No such run")
    return _run_json(db, run, user)


def _run_in_background() -> None:
    try:
        with Session(get_engine()) as db:
            orchestrator.run_all(db, get_llm(), events.publish)
    except Exception:
        log.exception("Agent run failed")
    finally:
        _running.release()
        events.publish({"type": "agents_finished"})


def get_runner():
    return _run_in_background


@router.post("/agents/run", status_code=202)
def run_agents(tasks: BackgroundTasks, user: User = Depends(require("audit")),
               db: Session = Depends(get_session), runner=Depends(get_runner)) -> dict:
    if not _running.acquire(blocking=False):
        raise HTTPException(409, "Agents are already running")
    try:
        audit(db, user.id, "agents_run", "agents")
        tasks.add_task(runner)
    except Exception:
        _running.release()
        raise
    return {"status": "started"}


def socket_allowed() -> Callable[[str], bool]:
    """A check that opens its own short session: a socket lives far too long to hold one."""
    def check(token: str) -> bool:
        user_id = read_token(token, "access")
        if not user_id:
            return False
        with Session(get_engine()) as db:
            user = db.get(User, user_id)
            return bool(user and user.active and "agents" in areas(user))

    return check


@router.websocket("/ws")
async def live_updates(socket: WebSocket, allowed=Depends(socket_allowed)) -> None:
    """The client sends its access token as the first message, so it stays out of URLs."""
    await socket.accept()
    try:
        token = await asyncio.wait_for(socket.receive_text(), timeout=10)
    except (TimeoutError, WebSocketDisconnect):
        return
    if not allowed(token):
        await socket.close(code=4401)
        return
    listener = events.subscribe()
    incoming = asyncio.create_task(socket.receive())  # the only way to notice a client leaving
    try:
        await socket.send_json({"type": "ready"})
        while True:
            event = asyncio.create_task(listener[1].get())
            done, _ = await asyncio.wait({event, incoming}, return_when=asyncio.FIRST_COMPLETED)
            if incoming in done:
                if incoming.result()["type"] == "websocket.disconnect":
                    event.cancel()
                    break
                incoming = asyncio.create_task(socket.receive())
            if event in done:
                await socket.send_json(event.result())
            else:
                event.cancel()
    except WebSocketDisconnect:
        pass
    except RuntimeError:  # socket closed while sending
        pass
    finally:
        incoming.cancel()
        events.unsubscribe(listener)
