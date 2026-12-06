from agent.scenarios import text_cases
from agent.clock import FakeClock
from agent.service import PakkaService
from datetime import datetime, timezone
from store.seed import seed_factory


def test_text_path_cases() -> None:
    rows = text_cases()
    failed = [row for row in rows if not row["passed"]]
    assert not failed, failed
    assert {row["id"] for row in rows} >= {4, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 19, 20}


def test_wrong_hash_is_refused() -> None:
    from agent.scenarios import _to_plan, CASE
    svc, _, _ = _to_plan()
    plan = svc.latest_plan(CASE, "readback")
    svc.note_transcript(CASE, "owner", "haan karo")
    refused = svc.confirm_actions(CASE, plan["id"], "deadbeefdeadbeef", "owner", via="voice")
    assert refused["ok"] is False
    assert refused["code"] == "hash"
    assert svc.factory["actions"] == {}


def test_screen_approval_is_logged_without_a_spoken_yes() -> None:
    from agent.scenarios import _to_plan, CASE
    svc, _, _ = _to_plan()
    plan = svc.latest_plan(CASE, "readback")
    approved = svc.confirm_actions(CASE, plan["id"], plan["hash"], "owner", via="screen")
    assert approved["ok"] is True
    assert any(row["event"] == "approved" for row in svc.factory["audit"])


def test_attention_count_matches_the_list() -> None:
    clock = FakeClock(datetime(2026, 12, 6, 4, 30, tzinfo=timezone.utc))
    view = PakkaService(seed_factory(), clock).factory_view()
    assert view["machine_count"] == 10
    assert view["attention_count"] == len(view["attention"])
    assert {row["case_id"] for row in view["attention"]} == {"GUP-4471", "KUM-4468"}
    booked = next(machine for machine in view["machines"] if machine["id"] == "M4")
    assert booked["status"] == "booked"
    assert booked["booked_case"] == "KUM-4468"
    assert booked["hours"] == 9.5
    demo = next(row for row in view["orders"] if row["case_id"] == "GUP-4471")
    assert demo["reported"] == 6200
    assert demo["workflow"] == "Ready to check"
    assert view["open_orders"] == 10
    assert view["customers"] == 9
    assert view["grade_mix"]["NOT_CHECKED"] == 6
    assert view["grade_mix"]["CONFIRMED"] == 1
    assert view["grade_mix"]["CONFLICT"] == 1
    assert view["grade_mix"]["CONSISTENT"] == 1
    assert view["grade_mix"]["UNKNOWN"] == 1
    grades = {row["case_id"]: row["workflow"] for row in view["orders"]}
    assert grades["DES-4530"] == "Ready to dispatch"
    assert grades["BAN-4534"] == "Needs action"
    assert grades["NAI-4540"] == "Within limits"
    assert grades["PAT-4548"] == "Awaiting evidence"
    assert view["awaiting_approval"] == 0
    machine3 = next(machine for machine in view["machines"] if machine["id"] == "M3")
    assert machine3["hours"] == 11.0
    assert machine3["bar_pct"] == 100


def test_missing_run_stays_unknown_and_complete_is_blocked() -> None:
    svc = PakkaService(seed_factory())
    unknown = svc.verify("MEH-4502")
    assert unknown["data"]["grade"] == "UNKNOWN"
    assert "claims" in unknown["data"]["missing"]
    assert "material" in unknown["data"]["missing"]
    graded = svc.verify("GUP-4471")
    assert graded["data"]["unsupported"] > 0
    refused = svc.mark_complete("GUP-4471", "owner")
    assert refused["ok"] is False
    assert refused["code"] == "policy"
    assert refused["data"]["offer_qty"] == graded["data"]["supported"]
    role = svc.confirm_actions("GUP-4471", "none", "none", "supervisor")
    assert role["ok"] is False
    assert role["code"] == "role"


def test_implausible_count_is_not_confirmable() -> None:
    from agent.scenarios import service, CASE
    svc, _ = service()
    captured = svc.capture_number(CASE, 900, "pcs", "M4", "supervisor", transcript="nau sau machine four pe")
    assert captured["ok"] is False
    assert captured["code"] == "plausibility"
    pending = svc.latest_pending(CASE)
    refused = svc.confirm_number(CASE, pending["id"], "supervisor", via="screen")
    assert refused["ok"] is False
