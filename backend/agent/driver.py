"""Local dialogue driver.

This is the fallback while Gemini Live is not connected. It only routes a
transcript to tools. Every number still comes from core/.
"""

from __future__ import annotations

import re
from datetime import date

from agent.service import PakkaService
from agent.speech import ambiguous_copy
from core.gates import AFF, NEG
from core.numbers import parse_utterance


def scripted_case4(service: PakkaService, case_id: str = "GUP-4471") -> list[dict]:
    """Run the Friday check through the tools. No model and no network."""
    steps = [
        handle(service, case_id, "owner", "Gupta ji ke 10,000 cap Friday jayenge? Pakka batao."),
        service.answer_call(case_id),
        handle(service, case_id, "supervisor", "nau sau machine four pe nahi, saat sau"),
        handle(service, case_id, "supervisor", "haan"),
        handle(service, case_id, "owner", "Suresh nahi, Imran ko lagao"),
        handle(service, case_id, "owner", "Haan, karo"),
    ]
    if not all(step.get("ok") for step in steps):
        failed = next(step for step in steps if not step.get("ok"))
        raise RuntimeError(failed.get("message") or failed.get("code"))
    return steps


def handle(service: PakkaService, case_id: str, role: str, text: str) -> dict:
    noted = service.note_transcript(case_id, role, text)
    polled = service.poll(case_id)
    if polled["data"].get("state") == "supervisor_unreachable":
        polled["events"] = noted["events"] + polled.get("events", [])
        return polled
    if role == "supervisor":
        result = _supervisor(service, case_id, text)
    else:
        result = _owner(service, case_id, text)
    result["events"] = noted["events"] + polled.get("events", []) + result.get("events", [])
    return result


def _owner(service: PakkaService, case_id: str, text: str) -> dict:
    lowered = text.lower()
    if any(word in lowered for word in ("wapas", "undo")):
        plan = _latest_executed(service, case_id)
        if plan is None:
            return _say(service, case_id, "Undo karne ko koi action nahi.")
        return service.undo_actions(case_id, plan["id"], "owner")
    if "imran" in lowered and any(word in lowered for word in ("nahi", "nahin", "badal", "lagao")):
        return service.propose_actions(case_id, ["Imran", "Suresh", "Ramesh"])
    if any(word in lowered for word in ("complete", "poora ho", "poori ho")):
        return service.mark_complete(case_id, "owner")
    if _is_reply(lowered):
        plan = service.latest_plan(case_id, "readback")
        if plan is not None:
            return service.confirm_actions(case_id, plan["id"], plan["hash"], "owner", via="voice")
        pending = service.latest_pending(case_id)
        if pending is not None and pending["status"] == "pending":
            return service.confirm_number(case_id, pending["id"], "owner", via="voice")
        return _say(service, case_id, "Abhi koi plan ya number pending nahi hai.")
    if "gupta" in lowered or "pakka" in lowered or "order" in lowered:
        return _ask_about_orders(service, text)
    return _say(service, case_id, "Main order check kar sakta hoon. Customer ka naam boliye.")


def _supervisor(service: PakkaService, case_id: str, text: str) -> dict:
    lowered = text.lower()
    if _is_echo(service, case_id, lowered):
        return {"ok": True, "events": []}
    if "approve" in lowered or ("overtime" in lowered and "kar" in lowered):
        plan = service.latest_plan(case_id, "readback")
        if plan is None:
            return service.confirm_actions(case_id, "none", "none", "supervisor", via="voice")
        return service.confirm_actions(case_id, plan["id"], plan["hash"], "supervisor", via="voice")
    heard = parse_utterance(text)
    if heard["value"] is not None:
        return service.capture_number(
            case_id,
            heard["value"],
            heard["unit"],
            heard["machine"],
            "supervisor",
            transcript=text,
        )
    if _is_reply(lowered):
        pending = service.latest_pending(case_id)
        if pending is None or pending["status"] != "pending":
            return _say(service, case_id, "Pehle number boliye.")
        confirmed = service.confirm_number(case_id, pending["id"], "supervisor", via="voice")
        if not confirmed["ok"]:
            return confirmed
        grade = confirmed["data"].get("grade") or {}
        if grade.get("grade") == "CONFLICT" and not grade.get("estimate"):
            proposed = service.propose_actions(case_id)
            return _join(confirmed, proposed)
        return confirmed
    return _say(service, case_id, "Number dobara boliye, machine ke saath.")


def _ask_about_orders(service: PakkaService, text: str) -> dict:
    found = service.find_orders("Gupta" if "gupta" in text.lower() else text)
    orders = found["data"]["orders"]
    if not orders:
        return _join(found, _say(service, "", "Koi open order nahi mila."))
    chosen = _resolve(text, orders)
    if chosen is None:
        speech = ambiguous_copy(orders)
        said = _say(service, orders[0]["case_id"], speech)
        said["data"]["ambiguous"] = True
        said["data"]["orders"] = orders
        return _join(found, said)
    opened = service.get_case(chosen["id"])
    case_id = opened["data"]["case"]["id"]
    evidence = service.get_evidence(case_id)
    graded = service.verify(case_id)
    parts = [found, opened, evidence, graded]
    grade = graded["data"]["grade"]
    focus = evidence["data"].get("focus_machine")
    if grade == "UNKNOWN" or (grade == "CONFLICT" and focus):
        parts.append(service.request_supervisor_call(case_id))
    elif grade == "CONFLICT":
        parts.append(service.propose_actions(case_id))
    return _join(*parts)


def _resolve(text: str, orders: list[dict]) -> dict | None:
    lowered = text.lower().replace(",", "")
    scored: list[tuple[int, dict]] = []
    for order in orders:
        score = 0
        product = order.get("product", "").lower()
        if "cap" in lowered and "cap" in product:
            score += 1
        if "jar" in lowered and "jar" in product:
            score += 1
        if "friday" in lowered and date.fromisoformat(order["due_at"]).strftime("%A") == "Friday":
            score += 1
        if str(order["qty_due"]) in lowered:
            score += 1
        if score:
            scored.append((score, order))
    if not scored:
        return None
    best = max(score for score, _ in scored)
    top = [order for score, order in scored if score == best]
    return top[0] if len(top) == 1 else None


def _is_echo(service: PakkaService, case_id: str, lowered: str) -> bool:
    """The live model is told to repeat the read-back. That repeat is not a new count."""
    folded = " ".join(re.sub(r"[^a-z0-9]+", " ", lowered).split())
    if folded.startswith("say this sentence"):
        return True
    pending = service.latest_pending(case_id)
    readback = " ".join(re.sub(r"[^a-z0-9]+", " ", (pending or {}).get("readback_text") or "").lower().split())
    return bool(readback) and readback in folded


def _is_reply(lowered: str) -> bool:
    words = set(lowered.replace(",", " ").split())
    return bool(words & (AFF | NEG)) and "imran" not in words


def _latest_executed(service: PakkaService, case_id: str) -> dict | None:
    executed = [
        plan for plan in service.factory["plans"].values()
        if plan["case_id"] == case_id and plan["status"] == "executed"
    ]
    return executed[-1] if executed else None


def _say(service: PakkaService, case_id: str, text: str) -> dict:
    if not case_id:
        return {"ok": True, "data": {"speech": text}, "events": []}
    with service._call() as events:
        service._event(case_id, "transcript", "agent", "driver", {}, {"text": text, "role": "agent", "source": "engine"})
        return {"ok": True, "data": {"speech": text}, "events": list(events)}


def _join(*parts: dict) -> dict:
    events: list[dict] = []
    data: dict = {}
    ok = True
    code = None
    message = None
    for part in parts:
        events.extend(part.get("events") or [])
        data.update(part.get("data") or {})
        if not part.get("ok", True):
            ok = False
            code = part.get("code")
            message = part.get("message")
            break
    return {"ok": ok, "code": code, "message": message, "data": data, "events": events}
