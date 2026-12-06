from datetime import datetime, timedelta, timezone

from core.gates import (
    check_action_key,
    check_affirmation,
    check_claim_dedupe,
    check_plan_expiry,
    check_plan_hash,
    check_policy_complete,
    check_policy_overtime,
    check_role,
    check_undo_window,
    canonical_hash,
)

NOW = datetime(2026, 12, 6, 4, 30, tzinfo=timezone.utc)


def test_affirmation_accepts_a_clear_yes_and_rejects_a_hedge() -> None:
    assert check_affirmation("Haan, karo")
    assert check_affirmation("theek hai")
    assert check_affirmation("yes")
    assert not check_affirmation("Haan, lekin kal dekhte hain")
    assert not check_affirmation("Suresh nahi, Imran ko lagao")
    assert not check_affirmation("")
    assert not check_affirmation("   ")


def test_role_gate() -> None:
    assert check_role("owner", "approve")
    assert not check_role("supervisor", "approve")
    assert not check_role("supervisor", "undo")
    assert not check_role("supervisor", "mark_complete")
    assert check_role("supervisor", "capture")


def test_hash_expiry_undo_and_dedupe() -> None:
    payload = [{"type": "overtime", "hours": 1}]
    digest = canonical_hash(payload)
    assert check_plan_hash(digest, digest)
    assert not check_plan_hash(digest, "other")
    assert not check_plan_hash("", digest)

    readback = NOW
    assert check_plan_expiry(readback, NOW + timedelta(seconds=120))
    assert not check_plan_expiry(readback, NOW + timedelta(seconds=121))

    written = NOW
    assert check_undo_window(written, NOW + timedelta(seconds=300))
    assert not check_undo_window(written, NOW + timedelta(seconds=301))

    assert check_claim_dedupe(NOW, NOW + timedelta(seconds=300)) is False
    assert check_claim_dedupe(NOW, NOW + timedelta(seconds=601)) is True
    assert check_claim_dedupe(None, NOW) is True
    assert check_action_key(False) is True
    assert check_action_key(True) is False


def test_policy() -> None:
    assert check_policy_complete(0)
    assert not check_policy_complete(220)
    assert check_policy_overtime(2, 2, False)
    assert not check_policy_overtime(3, 2, False)
    assert check_policy_overtime(3, 2, True)
