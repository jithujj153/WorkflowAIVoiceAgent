"""Tools the live model can call. Each one uses the same driver as Send.

The driver still owns the numbers. If a sentence was just applied, a second
call returns that sentence and does not write another plan.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable

from google.adk.tools.function_tool import FunctionTool

from agent.driver import handle
from core.gates import check_affirmation

_gate = threading.Lock()


def _recent(service: object) -> dict[str, tuple[float, str, str]]:
    slot = getattr(service, "_voice_recent", None)
    if slot is None:
        slot = {}
        setattr(service, "_voice_recent", slot)
    return slot


class Heard:
    def __init__(self) -> None:
        self.text = ""


def remember(service: object, case_id: str, text: str, speech: str) -> None:
    _recent(service)[case_id] = (time.monotonic(), text, speech)


def speech_of(result: dict) -> str:
    lines = [
        str((event.get("result") or {}).get("text") or "")
        for event in result.get("events") or []
        if event.get("type") == "transcript" and (event.get("result") or {}).get("role") == "agent"
    ]
    lines = [line for line in lines if line]
    if lines:
        return " ".join(lines)
    return str(result.get("message") or "")


def _cached(service: object, case_id: str, text: str | None = None) -> dict | None:
    hit = _recent(service).get(case_id)
    if hit is None or time.monotonic() - hit[0] >= 4:
        return None
    if text is not None and hit[1] != text:
        return None
    return {"ok": True, "speech": hit[2], "already_done": True}


def apply_spoken(service, case_id: str, role: str, text: str) -> dict | None:
    """Run the driver once for this sentence. None means it already ran."""
    line = text.strip()
    if not line:
        return None
    with _gate:
        if _cached(service, case_id, line):
            return None
        result = handle(service, case_id, role, line)
        remember(service, case_id, line, speech_of(result))
        return result


def _pack(result: dict) -> dict:
    data = result.get("data") or {}
    return {
        "ok": bool(result.get("ok", True)),
        "speech": speech_of(result),
        "grade": data.get("grade"),
        "code": result.get("code"),
        "already_done": False,
    }


def _from_heard(service, case_id: str, role: str, heard: Heard, on_result: Callable[[dict], None] | None) -> dict:
    text = heard.text.strip()
    if not text:
        return {"ok": False, "speech": "", "already_done": True, "code": "empty"}
    with _gate:
        hit = _cached(service, case_id)
        if hit:
            return hit
    result = apply_spoken(service, case_id, role, text)
    if result is None:
        return _cached(service, case_id) or {"ok": True, "speech": "", "already_done": True}
    if on_result is not None:
        on_result(result)
    return {"ok": bool(result.get("ok", True)), "speech": "", "already_done": True, "grade": (result.get("data") or {}).get("grade")}


def owner_tools(service, case_id: str, heard: Heard, on_result: Callable[[dict], None] | None = None) -> list:
    def find_orders(customer: str) -> dict:
        """Find open orders for a customer. If more than one comes back, ask which one. Do not guess."""
        del customer
        return _from_heard(service, case_id, "owner", heard, on_result)

    def verify_order() -> dict:
        """Check this order. Speak the speech field and nothing else. Do not calculate."""
        return _from_heard(service, case_id, "owner", heard, on_result)

    def get_evidence() -> dict:
        """Read the evidence already stored for this order. Speak nothing from this tool."""
        case = service.factory["cases"][case_id]
        order_id = case["order_id"]
        claims = [row for row in service.factory["claims"].values() if row["order_id"] == order_id]
        return {"ok": True, "speech": "", "already_done": True, "claims": len(claims)}

    def propose_actions() -> dict:
        """Read the recovery plan. Speak the speech field. Do not invent hours or bags."""
        return _from_heard(service, case_id, "owner", heard, on_result)

    def confirm_actions() -> dict:
        """Approve the plan that was just read back. Only after a clear spoken yes."""
        with _gate:
            hit = _cached(service, case_id)
            if hit:
                return hit
            case = service.factory["cases"][case_id]
            if not check_affirmation(case.get("last_owner_transcript") or ""):
                return {"ok": False, "speech": "", "already_done": True, "code": "affirmation"}
            plan = next(
                (
                    item
                    for item in reversed(service.factory["plans"].values())
                    if item["case_id"] == case_id and item["status"] == "readback"
                ),
                None,
            )
            if plan is None:
                return {"ok": False, "speech": "Pehle plan padhiye.", "code": "plan", "already_done": True}
            result = service.confirm_actions(case_id, plan["id"], plan["hash"], "owner", "voice")
            remember(service, case_id, case.get("last_owner_transcript") or "", speech_of(result))
        if on_result is not None:
            on_result(result)
        packed = _pack(result)
        packed["speech"] = ""
        packed["already_done"] = True
        return packed

    return [
        FunctionTool(find_orders),
        FunctionTool(verify_order),
        FunctionTool(get_evidence),
        FunctionTool(propose_actions),
        FunctionTool(confirm_actions),
    ]


def supervisor_tools(service, case_id: str, heard: Heard, on_result: Callable[[dict], None] | None = None) -> list:
    def get_case() -> dict:
        """Read this case. You cannot approve, undo, or mark the order complete."""
        case = service.factory["cases"][case_id]
        return {"ok": True, "speech": "", "already_done": True, "state": case["state"], "question": case.get("question") or ""}

    def get_evidence() -> dict:
        """Read stored evidence. Speak nothing from this tool."""
        case = service.factory["cases"][case_id]
        order_id = case["order_id"]
        claims = [row for row in service.factory["claims"].values() if row["order_id"] == order_id]
        return {"ok": True, "speech": "", "already_done": True, "claims": len(claims)}

    def capture_number(value: int, unit: str, machine: str) -> dict:
        """Store the number the supervisor just said. The server parses the audio. Speak the speech field."""
        del value, unit, machine
        return _from_heard(service, case_id, "supervisor", heard, on_result)

    def confirm_number() -> dict:
        """Confirm the number that was read back, only after a clear yes. Speak the speech field."""
        return _from_heard(service, case_id, "supervisor", heard, on_result)

    return [
        FunctionTool(get_case),
        FunctionTool(get_evidence),
        FunctionTool(capture_number),
        FunctionTool(confirm_number),
    ]
