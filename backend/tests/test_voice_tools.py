"""Live tools stay on the driver, and one spoken sentence is applied once."""

from datetime import datetime, timezone

from agent.clock import FakeClock
from agent.service import PakkaService
from live.tools import Heard, apply_spoken, owner_tools, speech_of, supervisor_tools
from store.seed import seed_factory

LINE = "Gupta ji ke 10,000 cap Friday jayenge? Pakka batao."


def _service() -> PakkaService:
    return PakkaService(seed_factory(), FakeClock(datetime(2026, 12, 6, 4, 30, tzinfo=timezone.utc)))


def test_one_spoken_sentence_is_applied_once() -> None:
    svc = _service()
    first = apply_spoken(svc, "GUP-4471", "owner", LINE)
    assert first is not None
    assert "5,280" in speech_of(first)
    assert svc.factory["cases"]["GUP-4471"]["state"] == "ringing"
    events = len(svc.factory["events"])
    assert apply_spoken(svc, "GUP-4471", "owner", LINE) is None
    assert len(svc.factory["events"]) == events
    assert svc.factory["cases"]["GUP-4471"]["last_grade"]["grade"] == "CONFLICT"


def test_a_second_tool_does_not_run_the_check_again() -> None:
    svc = _service()
    heard = Heard()
    heard.text = LINE
    seen: list[dict] = []
    tools = owner_tools(svc, "GUP-4471", heard, seen.append)
    verify = next(tool for tool in tools if tool.name == "verify_order")
    propose = next(tool for tool in tools if tool.name == "propose_actions")
    verify.func()
    events = len(svc.factory["events"])
    propose.func()
    assert len(seen) == 1
    assert len(svc.factory["events"]) == events
    assert svc.factory["cases"]["GUP-4471"]["state"] == "ringing"


def test_confirm_without_a_yes_does_not_write() -> None:
    svc = _service()
    tools = owner_tools(svc, "GUP-4471", Heard(), lambda result: None)
    confirm = next(tool for tool in tools if tool.name == "confirm_actions")
    out = confirm.func()
    assert out["code"] == "affirmation"
    assert svc.factory["actions"] == {}


def test_supervisor_tools_exclude_approval() -> None:
    svc = _service()
    tools = supervisor_tools(svc, "GUP-4471", Heard())
    names = {tool.name for tool in tools}
    assert names == {"get_case", "get_evidence", "capture_number", "confirm_number"}
    pending = len(svc.factory["pending_numbers"])
    next(tool for tool in tools if tool.name == "capture_number").func(value=700, unit="pcs", machine="M4")
    assert len(svc.factory["pending_numbers"]) == pending


def test_live_call_ignores_its_own_readback() -> None:
    from live.session import LiveCall

    call = LiveCall()
    call.echo = "700, saat sau, sahi?"
    assert call.is_echo("700, saat sau, sahi?")
    assert call.is_echo("Say this sentence to the owner and add nothing: 700, saat sau, sahi?")
    assert not call.is_echo("haan")
    assert not call.is_echo("nau sau machine four pe nahi, saat sau")


def test_readback_echo_does_not_ask_for_the_number_again() -> None:
    svc = _service()
    apply_spoken(svc, "GUP-4471", "owner", LINE)
    svc.answer_call("GUP-4471")
    apply_spoken(svc, "GUP-4471", "supervisor", "nau sau machine four pe nahi, saat sau")
    pending = len(svc.factory["pending_numbers"])
    echo = apply_spoken(svc, "GUP-4471", "supervisor", "700, saat sau, sahi?")
    wrapped = apply_spoken(
        svc,
        "GUP-4471",
        "supervisor",
        "Say this sentence to the owner and add nothing: 700, saat sau, sahi?",
    )
    assert echo is not None and speech_of(echo) == ""
    assert wrapped is not None and speech_of(wrapped) == ""
    assert len(svc.factory["pending_numbers"]) == pending
    confirmed = apply_spoken(svc, "GUP-4471", "supervisor", "haan")
    assert confirmed is not None
    assert any(event["type"] == "injection" for event in confirmed["events"])


def test_a_confirmed_supervisor_number_injects_for_the_owner() -> None:
    svc = _service()
    apply_spoken(svc, "GUP-4471", "owner", LINE)
    svc.answer_call("GUP-4471")
    apply_spoken(svc, "GUP-4471", "supervisor", "nau sau machine four pe nahi, saat sau")
    confirmed = apply_spoken(svc, "GUP-4471", "supervisor", "haan")
    assert confirmed is not None
    assert any(event["type"] == "injection" for event in confirmed["events"])


def test_usage_lands_on_the_latest_event() -> None:
    svc = _service()
    svc._event("GUP-4471", "grade", "owner", "verify", {}, {"grade": "CONFLICT"})
    svc.note_usage("GUP-4471", 11, 7)
    assert svc.factory["events"][-1]["tokens_in"] == 11
    assert svc.factory["events"][-1]["tokens_out"] == 7
