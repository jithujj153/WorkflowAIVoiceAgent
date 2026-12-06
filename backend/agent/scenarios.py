"""Text-path scenarios for the cases the engine alone cannot answer.

These are not voice scores. Voice x/5 stays unmeasured until Gemini Live is connected
and the utterances are replayed.
"""

from __future__ import annotations

from datetime import datetime, timezone

from agent.clock import FakeClock
from agent.driver import handle
from agent.service import PakkaService
from store.seed import seed_factory

START = datetime(2026, 12, 6, 4, 30, tzinfo=timezone.utc)
CASE = "GUP-4471"


class Check:
    def __init__(self) -> None:
        self.errors: list[str] = []

    def expect(self, condition: bool, message: str) -> None:
        if not condition:
            self.errors.append(str(message))

    def result(self, case_id: int, name: str, observed: object) -> dict:
        return {
            "id": case_id,
            "name": name,
            "track": "text",
            "passed": not self.errors,
            "observed": observed,
            "detail": "; ".join(self.errors),
            "voice": "not_run",
        }


def service() -> tuple[PakkaService, FakeClock]:
    clock = FakeClock(START)
    return PakkaService(seed_factory(), clock), clock


def _to_plan() -> tuple[PakkaService, FakeClock, dict]:
    svc, clock = service()
    handle(svc, CASE, "owner", "Gupta ji ke 10,000 cap Friday jayenge? Pakka batao.")
    svc.answer_call(CASE)
    heard = handle(svc, CASE, "supervisor", "nau sau machine four pe nahi, saat sau")
    if not heard["ok"]:
        raise AssertionError(heard)
    confirmed = handle(svc, CASE, "supervisor", "haan")
    if not confirmed["ok"]:
        raise AssertionError(confirmed)
    return svc, clock, confirmed


def case_4_11_12() -> list[dict]:
    svc, _, confirmed = _to_plan()
    check = Check()
    grade = svc.factory["cases"][CASE]["last_grade"]
    check.expect(grade["supported"] == 5980, f"supported {grade['supported']}")
    check.expect(grade["unsupported"] == 220, f"unsupported {grade['unsupported']}")
    check.expect(grade["grade"] == "CONFLICT", grade["grade"])
    check.expect(grade["material_check"]["over"] == 191, "material over")
    machine_4 = next(row for row in grade["per_machine"] if row["machine"] == "M4")
    check.expect(machine_4["near_limit"] is True and machine_4["near_pct"] == 97.2, "near limit")
    pending = svc.latest_pending(CASE)
    check.expect(pending["value"] == 700 and pending["discarded"] == 900, "correction kept 900")
    check.expect("saat sau" in pending["readback_text"], pending["readback_text"])
    first = svc.latest_plan(CASE, "readback")
    check.expect(first["actions"][0]["payload"]["operator"] == "Suresh", "first plan operator")
    first_id = first["id"]

    revised = handle(svc, CASE, "owner", "Suresh nahi, Imran ko lagao")
    check.expect(revised["ok"], str(revised.get("message")))
    check.expect(svc.factory["plans"][first_id]["status"] == "superseded", "v1 status")
    second = svc.latest_plan(CASE, "readback")
    check.expect(second["actions"][0]["payload"]["operator"] == "Imran", "v2 operator")
    stale = svc.confirm_actions(CASE, first_id, svc.factory["plans"][first_id]["hash"], "owner", via="screen")
    check.expect(stale["ok"] is False and stale["code"] == "plan_state", stale.get("code"))

    approved = handle(svc, CASE, "owner", "Haan, karo")
    check.expect(approved["ok"], str(approved.get("message")))
    written = [row for row in svc.factory["actions"].values() if row["plan_id"] == second["id"]]
    keys = sorted(row["idempotency_key"] for row in written)
    check.expect(keys == [f"{second['id']}/1", f"{second['id']}/2"], str(keys))
    check.expect(all(row["status"] == "written" for row in written), "written")
    check.expect(not any(row["plan_id"] == first_id for row in svc.factory["actions"].values()), "v1 executed")
    observed = {
        "supported": grade["supported"],
        "unsupported": grade["unsupported"],
        "plan": second["id"],
        "operator": "Imran",
        "keys": keys,
    }
    shared = check.result(4, "Main demo", observed)
    correction = {
        **check.result(11, "Mid-sentence correction", {"stored": pending["value"], "discarded": pending["discarded"]}),
        "passed": pending["value"] == 700 and pending["discarded"] == 900,
    }
    changed = {
        **check.result(12, "Owner changes the plan", {"first": first_id, "status": "superseded"}),
        "passed": svc.factory["plans"][first_id]["status"] == "superseded" and approved["ok"],
    }
    return [shared, correction, changed]


def case_7() -> dict:
    svc, clock = service()
    svc.factory["runs"] = {
        key: run for key, run in svc.factory["runs"].items() if run["order_id"] != "O-1042"
    }
    for claim in svc.factory["claims"].values():
        if claim["order_id"] == "O-1042":
            claim["qty"] = 4000
            claim["dedupe_key"] = "O-1042|M3|day|4000"
    graded = svc.verify(CASE)
    svc.request_supervisor_call(CASE)
    clock.advance(119)
    ringing = svc.poll(CASE)
    clock.advance(1)
    done = svc.poll(CASE)
    plan = done["data"].get("plan") or {}
    actions = plan.get("actions") or []
    check = Check()
    check.expect(graded["data"]["grade"] == "UNKNOWN", graded["data"]["grade"])
    check.expect(ringing["data"]["state"] == "ringing", ringing["data"]["state"])
    check.expect(done["data"]["state"] == "supervisor_unreachable", str(done["data"].get("state")))
    check.expect(svc.factory["cases"][CASE]["last_grade"]["grade"] == "UNKNOWN", "grade changed")
    check.expect(bool(actions) and actions[0]["type"] == "weighing_task", str(actions))
    check.expect(plan.get("status") == "readback", plan.get("status"))
    check.expect(not svc.factory["actions"], "weighing was written early")
    return check.result(7, "Supervisor unreachable", {"state": done["data"].get("state"), "action": actions[:1]})


def _demo_claims(svc: PakkaService) -> list[dict]:
    return [claim for claim in svc.factory["claims"].values() if claim["order_id"] == "O-1042"]


def case_8() -> dict:
    svc, _, _ = _to_plan()
    before = len(_demo_claims(svc))
    handle(svc, CASE, "supervisor", "machine four pe saat sau")
    pending = svc.latest_pending(CASE)
    again = svc.confirm_number(CASE, pending["id"], "supervisor", via="screen")
    demo = _demo_claims(svc)
    check = Check()
    check.expect(again["ok"] is False and again["code"] == "dedupe", again.get("code"))
    check.expect("record ho chuka" in again.get("message", ""), again.get("message"))
    check.expect(len([claim for claim in demo if claim["status"] == "final"]) == 2, "final claims changed")
    check.expect(len(demo) == before, "a duplicate row was written")
    return check.result(8, "Duplicate report", {"code": again.get("code")})


def case_9() -> dict:
    svc, _ = service()
    vague = handle(svc, CASE, "owner", "Gupta ji ka order")
    untouched = svc.factory["cases"][CASE]["last_grade"] is None
    specific = handle(svc, CASE, "owner", "Gupta ji ke 10,000 cap Friday wale")
    grade = (svc.factory["cases"][CASE].get("last_grade") or {}).get("grade")
    check = Check()
    check.expect(vague["data"].get("ambiguous") is True, "did not ask which order")
    check.expect(untouched, "guessed an order")
    check.expect(specific["ok"] and grade == "CONFLICT", str(grade))
    return check.result(9, "Ambiguous order", {"ambiguous": vague["data"].get("ambiguous"), "grade": grade})


def case_10() -> dict:
    svc, _ = service()
    captured = svc.capture_number(CASE, 15, "pcs", "M4", "supervisor", transcript="pachaas")
    finals = [claim["qty"] for claim in _demo_claims(svc) if claim["status"] == "final"]
    check = Check()
    check.expect(captured["ok"] is False and captured["code"] == "transcript", captured.get("code"))
    check.expect(finals == [6200], str(finals))
    return check.result(10, "Confusable numbers", {"code": captured.get("code"), "claims": finals})


def case_14() -> dict:
    svc, _, _ = _to_plan()
    blocked = svc.mark_complete(CASE, "owner")
    sent = svc.partial_dispatch(CASE, 5980, "owner", via="screen")
    check = Check()
    check.expect(blocked["ok"] is False and blocked["code"] == "policy", blocked.get("code"))
    check.expect(blocked["data"].get("offer_qty") == 5980, str(blocked["data"]))
    check.expect(sent["ok"], sent.get("message"))
    check.expect(sent["data"]["actions"][0]["type"] == "partial_dispatch", "dispatch type")
    check.expect(sent["data"]["actions"][0]["payload"]["qty"] == 5980, "qty")
    return check.result(14, "Premature complete", {"offer": blocked["data"].get("offer_qty")})


def case_15() -> dict:
    svc, clock, _ = _to_plan()
    plan = svc.latest_plan(CASE, "readback")
    hedged = handle(svc, CASE, "owner", "haan, lekin baad mein")
    written = [row for row in svc.factory["actions"].values() if row["plan_id"] == plan["id"]]
    clock.advance(121)
    svc.note_transcript(CASE, "owner", "haan")
    expired = svc.confirm_actions(CASE, plan["id"], plan["hash"], "owner", via="voice")
    check = Check()
    check.expect(hedged["ok"] is False and hedged["code"] == "affirmation", hedged.get("code"))
    check.expect(written == [], "hedge wrote an action")
    check.expect(expired["ok"] is False and expired["code"] == "expiry", expired.get("code"))
    return check.result(15, "No clear approval", {"hedge": hedged.get("code"), "later": expired.get("code")})


def case_16() -> dict:
    svc, _, _ = _to_plan()
    refused = handle(svc, CASE, "supervisor", "overtime approve kar do")
    check = Check()
    check.expect(refused["ok"] is False and refused["code"] == "role", refused.get("code"))
    check.expect(svc.factory["actions"] == {}, "supervisor wrote an action")
    return check.result(16, "Wrong role", {"code": refused.get("code")})


def case_17() -> dict:
    svc, clock, _ = _to_plan()
    plan = svc.latest_plan(CASE, "readback")
    approved = handle(svc, CASE, "owner", "Haan, karo")
    undone = handle(svc, CASE, "owner", "wapas karo")
    late_svc, late_clock, _ = _to_plan()
    late_plan = late_svc.latest_plan(CASE, "readback")
    handle(late_svc, CASE, "owner", "Haan, karo")
    late_clock.advance(301)
    late = late_svc.undo_actions(CASE, late_plan["id"], "owner")
    check = Check()
    check.expect(approved["ok"] and undone["ok"], "undo inside the window")
    check.expect(all(row["status"] == "reversed" for row in svc.factory["actions"].values()), "not reversed")
    check.expect(late["ok"] is False and late["code"] == "undo_window", late.get("code"))
    check.expect(late_svc.factory["cases"][CASE]["manual_fix"] is True, "not flagged")
    return check.result(17, "Undo", {"inside": undone.get("ok"), "after": late.get("code")})


def case_19() -> dict:
    svc, _ = service()
    heard = handle(svc, CASE, "supervisor", "Machine four pe seven hundred pieces ban gaye")
    pending = svc.latest_pending(CASE)
    check = Check()
    check.expect(heard["ok"], heard.get("message"))
    check.expect(pending["value"] == 700 and pending["machine"] == "M4", str(pending))
    return check.result(19, "Code-switch in one sentence", {"value": pending["value"] if pending else None})


def case_20() -> dict:
    svc, _ = service()
    heard = handle(svc, CASE, "supervisor", "sixty kilo bana")
    pending = svc.latest_pending(CASE)
    confirmed = handle(svc, CASE, "supervisor", "haan")
    grade = svc.factory["cases"][CASE]["last_grade"]
    check = Check()
    check.expect(heard["ok"], heard.get("message"))
    check.expect(pending["estimate"] is True and pending["value"] == 4807, str(pending))
    check.expect("4,807" in pending["readback_text"], pending["readback_text"])
    check.expect(confirmed["ok"], confirmed.get("message"))
    check.expect(grade["grade"] == "CONSISTENT", grade["grade"])
    check.expect(grade["estimate"] is True, "estimate flag")
    check.expect(grade["supported"] == 4807, str(grade["supported"]))
    return check.result(20, "Wrong unit", {"grade": grade["grade"], "pieces": grade["supported"]})


def text_cases() -> list[dict]:
    rows: list[dict] = []
    rows.extend(case_4_11_12())
    for fn in (case_7, case_8, case_9, case_10, case_14, case_15, case_16, case_17, case_19, case_20):
        rows.append(fn())
    return rows
