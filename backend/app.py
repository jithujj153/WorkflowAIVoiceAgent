"""Gateway. The browser talks to this process; the browser never calculates a grade."""

from __future__ import annotations

import asyncio
import json
import os
import time
import uuid
from collections import defaultdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from agent.driver import handle, scripted_case4
from agent.report import verification_report
from agent.service import PakkaService
from agent.prompts import OWNER_PROMPT, SUPERVISOR_PROMPT
from agent.speech import explain
from live.session import LiveCall, LiveUnavailable, live_status
from live.tools import Heard, apply_spoken, owner_tools, remember, speech_of, supervisor_tools
from store.seed import MemoryStore

app = FastAPI(title="Pakka")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = MemoryStore()
services: dict[str, PakkaService] = {}
rooms: dict[tuple[str, str], set[WebSocket]] = defaultdict(set)
bridges: dict[tuple[str, str, str], LiveCall] = {}
resume_handles: dict[tuple[str, str, str], str] = {}
_SAY = (
    "\n\nWhen a message asks you to say one sentence, speak that sentence and add nothing. "
    "Do not invent a quantity. If a tool returns already_done, stay silent."
)


class Limiter:
    def __init__(self, per_minute: int = 60, session_s: int = 900) -> None:
        self.per_minute = per_minute
        self.session_s = session_s
        self.started: dict[str, float] = {}
        self.buckets: dict[str, list[int]] = {}

    def allow(self, token: str, now: float | None = None) -> str | None:
        moment = time.monotonic() if now is None else now
        opened = self.started.setdefault(token, moment)
        if moment - opened > self.session_s:
            return "session_cap"
        bucket = int(moment // 60)
        current = self.buckets.get(token)
        if current is None or current[0] != bucket:
            self.buckets[token] = [bucket, 1]
            return None
        current[1] += 1
        if current[1] > self.per_minute:
            return "rate"
        return None


limiter = Limiter(
    per_minute=int(os.environ.get("PAKKA_MESSAGES_PER_MIN", "60")),
    session_s=int(os.environ.get("PAKKA_SESSION_S", "900")),
)


def _hostname(value: str) -> str:
    value = value.split(",")[0].strip()
    if value.count(":") == 1:
        return value.rsplit(":", 1)[0]
    return value


def origin_allowed(origin: str | None, request_host: str | None = None) -> bool:
    if not origin:
        return True
    extra = [item.strip() for item in os.environ.get("ALLOWED_ORIGINS", "").split(",") if item.strip()]
    if origin in extra:
        return True
    host = _hostname(origin.split("://", 1)[-1].split("/")[0])
    if request_host and host == _hostname(request_host):
        return True
    return host.startswith("localhost") or host.startswith("127.0.0.1") or host.startswith("testserver")


def service_for(token: str) -> PakkaService:
    factory = store.get(token)
    current = services.get(token)
    if current is None or current.factory is not factory:
        current = PakkaService(factory)
        services[token] = current
    return current


def _presentation(case: dict, plans: list[dict]) -> dict:
    grade = case.get("last_grade") or {}
    plan = plans[-1] if plans else None
    if plan and plan.get("verdict") and plan["status"] in {"readback", "executed", "undone", "expired"}:
        verdict = plan["verdict"]
    elif grade.get("verdict"):
        verdict = grade["verdict"]
    else:
        verdict = "Not checked yet"
    return {
        "verdict": verdict,
        "split": grade.get("split"),
        "grade": grade.get("grade") or "NOT_CHECKED",
        "speech": grade.get("speech"),
        "evidence": grade.get("evidence") or [],
    }


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "live": live_status()}


@app.post("/api/guest")
def guest() -> dict:
    token = "gst-" + uuid.uuid4().hex[:12]
    store.get(token)
    return {"token": token, "live": False}


@app.post("/api/reset")
def reset(token: str) -> dict:
    store.reset(token)
    services.pop(token, None)
    return {"ok": True}


@app.get("/api/factory")
def factory(token: str) -> dict:
    return service_for(token).factory_view()


@app.get("/api/cases/{case_id}")
def case_view(case_id: str, token: str) -> dict:
    svc = service_for(token)
    case = svc.factory["cases"].get(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="unknown case")
    order = svc.factory["orders"][case["order_id"]]
    product = svc.factory["products"][order["product_id"]]["name"]
    plans = [plan for plan in svc.factory["plans"].values() if plan["case_id"] == case_id]
    plan_ids = {plan["id"] for plan in plans}
    actions = [row for row in svc.factory["actions"].values() if row["plan_id"] in plan_ids]
    events = [event for event in svc.factory["events"] if event["case_id"] == case_id]
    pending = [row for row in svc.factory["pending_numbers"].values() if row["case_id"] == case_id]
    grade = case.get("last_grade")
    recovery = svc.recovery_preview(case_id)
    figures = None
    if recovery:
        figures = {
            "supported": recovery["supported"],
            "unsupported": recovery["unsupported"],
            "remaining": recovery["remaining"],
            "capacity": recovery["capacity"],
            "hours": recovery["hours"],
            "material_need_kg": recovery["material_need_kg"],
            "material_free_kg": recovery["material_free_kg"],
            "material_short_kg": recovery["material_short_kg"],
        }
    return {
        "case": case,
        "order": {**order, "product": product},
        "plans": plans,
        "actions": actions,
        "events": events,
        "pending": pending,
        "grade": grade,
        "why": explain(grade, recovery),
        "figures": figures,
        "sources": svc.source_records(case["order_id"]),
        "presentation": _presentation(case, plans),
    }


@app.get("/api/audit")
def audit(token: str) -> dict:
    return {"audit": service_for(token).factory["audit"]}


@app.get("/api/eval")
def evaluation() -> dict:
    return verification_report()


@app.get("/api/proof")
def proof() -> dict:
    status = live_status()
    return {
        "live": status,
        "built": [
            "Verification engine and recovery arithmetic",
            "Server gates: role, hash, dedupe, policy, undo, expiry, spoken yes",
            "Owner and supervisor tools, including the supervisor timeout",
            "Guest sandbox, reset, rate limit, and the text-path case runner",
            "Evaluation page fed by the engine and the text path",
            "Cloud Run in asia-south1, serving the console and the API together",
        ],
        "pilot": [
            "Gemini Live barge-in was not shown: a test tone did not interrupt playback. A spoken hello, a 2 s tool call, text injection, usage_metadata, and session resumption did pass on gemini-3.8-live. No p50 and no voice score are recorded",
            "Agent Runtime bidirectional streaming",
            "Agent Evaluation console run and Cloud Trace",
            "Noisy-Hinglish benchmark, because the 50 utterances are not recorded",
            "Customer message draft",
            "Real telephony",
        ],
        "latency": {"p50": None, "p95": None, "n": 0},
        "cost_inr": None,
    }


@app.post("/api/replay")
def replay(token: str, case_id: str = "GUP-4471") -> dict:
    """Play the Friday check through the engine. No call to a model."""
    store.reset(token)
    services.pop(token, None)
    svc = service_for(token)
    try:
        steps = scripted_case4(svc, case_id)
    except RuntimeError as exc:
        return JSONResponse(status_code=409, content={"ok": False, "message": str(exc)})
    events = [event for step in steps for event in step.get("events", [])]
    return {"ok": True, "events": events, "live": False, "case": case_view(case_id, token)}


def _dispatch(svc: PakkaService, case_id: str, role: str, message: dict) -> dict:
    kind = message.get("type")
    if kind == "text":
        return handle(svc, case_id, role, str(message.get("text") or ""))
    if kind == "answer":
        if role != "supervisor":
            return {"ok": False, "code": "role", "message": "Only the supervisor can answer.", "events": []}
        return svc.answer_call(case_id)
    if kind == "approve":
        return svc.confirm_actions(
            case_id, str(message.get("plan_id") or ""), str(message.get("hash") or ""), role, via="screen",
        )
    if kind == "undo":
        return svc.undo_actions(case_id, str(message.get("plan_id") or ""), role)
    if kind == "revise":
        if role != "owner":
            return {"ok": False, "code": "role", "message": "Only the owner can change the plan.", "events": []}
        operator = str(message.get("operator") or "Imran")
        return svc.propose_actions(case_id, [operator, "Suresh", "Ramesh"])
    if kind == "complete":
        return svc.mark_complete(case_id, role)
    if kind == "verify":
        if role != "owner":
            return {"ok": False, "code": "role", "message": "Only the owner can run the check.", "events": []}
        return svc.verify(case_id)
    if kind == "latency":
        return svc.record_latency(case_id, int(message.get("ms") or 0))
    return {"ok": False, "code": "message", "message": "Unknown message.", "events": []}


async def _publish(key: tuple[str, str], result: dict) -> None:
    for event in result.get("events") or []:
        await _broadcast(key, event)
    await _broadcast(key, {
        "type": "turn_done",
        "ok": result.get("ok", True),
        "code": result.get("code"),
        "message": result.get("message"),
    })


async def _voice_follow(token: str, case_id: str, role: str, bridge: LiveCall | None, result: dict) -> None:
    speech = speech_of(result)
    if bridge is not None and speech:
        bridge.speak(speech)
    if role == "supervisor":
        notice = ""
        for event in result.get("events") or []:
            if event.get("type") == "injection":
                notice = str((event.get("result") or {}).get("text") or "")
        owner = bridges.get((token, case_id, "owner"))
        if owner is not None and notice:
            owner.speak(notice)
    await _publish((token, case_id), result)


async def _broadcast(key: tuple[str, str], payload: dict) -> None:
    dead = []
    for socket in list(rooms.get(key, ())):
        try:
            await socket.send_json(payload)
        except Exception:
            dead.append(socket)
    for socket in dead:
        rooms[key].discard(socket)


@app.websocket("/ws/{case_id}/{role}")
async def socket(ws: WebSocket, case_id: str, role: str, token: str = "local") -> None:
    if role not in {"owner", "supervisor"} or not origin_allowed(ws.headers.get("origin"), ws.headers.get("host")):
        await ws.close(code=1008)
        return
    if case_id not in store.get(token)["cases"]:
        await ws.close(code=1008)
        return
    await ws.accept()
    key = (token, case_id)
    bridge_key = (token, case_id, role)
    rooms[key].add(ws)
    status = live_status()
    bridge: LiveCall | None = None
    heard = Heard()
    if status["connected"]:
        loop = asyncio.get_running_loop()

        def on_tool(result: dict) -> None:
            asyncio.run_coroutine_threadsafe(_voice_follow(token, case_id, role, bridge, result), loop)

        service = service_for(token)
        if role == "owner":
            tools = owner_tools(service, case_id, heard, on_tool)
            instruction = OWNER_PROMPT + _SAY
        else:
            tools = supervisor_tools(service, case_id, heard, on_tool)
            instruction = SUPERVISOR_PROMPT + _SAY
        try:
            bridge = await LiveCall.open(
                instruction,
                tools,
                resume_handles.get(bridge_key),
                speaker=role,
            )
        except (LiveUnavailable, TimeoutError, asyncio.TimeoutError):
            bridge = None
    if bridge is not None:
        bridges[bridge_key] = bridge
    await ws.send_json({
        "type": "hello",
        "live": bridge is not None,
        "model": status["model"] or None,
        "role": role,
        "case_id": case_id,
    })

    spoken = ""
    partial = ""
    mic_closed = False

    async def run_spoken(text: str) -> None:
        nonlocal spoken
        line = text.strip()
        if not line or line == spoken:
            return
        result = apply_spoken(service_for(token), case_id, role, line)
        if result is None:
            spoken = line
            return
        spoken = line
        await _voice_follow(token, case_id, role, bridge, result)

    async def emit(payload: dict) -> None:
        nonlocal partial
        if payload.get("type") == "usage":
            service_for(token).note_usage(case_id, payload.get("tokens_in"), payload.get("tokens_out"))
        await ws.send_json(payload)
        if payload.get("type") != "caption" or payload.get("who") != role:
            return
        partial = str(payload.get("text") or "")
        if bridge is not None and bridge.is_echo(partial):
            return
        heard.text = partial
        if payload.get("finished") or mic_closed:
            await run_spoken(partial)

    if bridge is not None:
        bridge.set_emit(emit)
    try:
        while True:
            incoming = await ws.receive()
            if incoming.get("type") == "websocket.disconnect":
                break
            if incoming.get("bytes") is not None and bridge is not None:
                bridge.send_pcm(incoming["bytes"])
                continue
            if not incoming.get("text"):
                continue
            message = json.loads(incoming["text"])
            if message.get("type") == "mic_end" and bridge is not None:
                mic_closed = True
                bridge.end_utterance()
                if partial:
                    await run_spoken(partial)
                continue
            reason = limiter.allow(token)
            if reason:
                await _broadcast(key, {"type": "error", "code": reason, "message": "Session limit reached."})
                await _broadcast(key, {"type": "turn_done", "ok": False, "code": reason})
                continue
            result = _dispatch(service_for(token), case_id, role, message)
            if message.get("type") == "text":
                remember(service_for(token), case_id, str(message.get("text") or ""), speech_of(result))
            await _voice_follow(token, case_id, role, bridge, result)
    except WebSocketDisconnect:
        rooms[key].discard(ws)
    finally:
        rooms[key].discard(ws)
        bridges.pop(bridge_key, None)
        if bridge is not None:
            if bridge.resume_handle:
                resume_handles[bridge_key] = bridge.resume_handle
            await bridge.close()


_static = os.environ.get("PAKKA_STATIC", "")
if _static and Path(_static, "index.html").is_file():
    app.mount("/", StaticFiles(directory=_static, html=True), name="console")
