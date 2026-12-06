"""Server gates. A tool may ask; these functions decide."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime

OWNER_ACTIONS = {"approve", "undo", "mark_complete", "partial_dispatch", "exception"}

NEG = {"nahi", "nahin", "na", "lekin", "but", "ruko", "wait", "mat", "no"}
AFF = {"haan", "han", "ha", "yes", "theek", "thik", "karo", "kar", "ok", "okay", "chalo", "done"}


def check_role(role: str, action: str) -> bool:
    if action in OWNER_ACTIONS:
        return role == "owner"
    return role in {"owner", "supervisor"}


def canonical_hash(payload: object) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def check_plan_hash(sent: str, actual: str) -> bool:
    return bool(sent) and sent == actual


def _seconds(start: datetime, now: datetime) -> float:
    return (now - start).total_seconds()


def check_plan_expiry(readback_at: datetime, now: datetime, expiry_s: int = 120) -> bool:
    return _seconds(readback_at, now) <= expiry_s


def check_undo_window(written_at: datetime, now: datetime, window_s: int = 300) -> bool:
    return _seconds(written_at, now) <= window_s


def check_claim_dedupe(previous_at: datetime | None, now: datetime, window_s: int = 600) -> bool:
    """True when the write is allowed."""
    if previous_at is None:
        return True
    return _seconds(previous_at, now) > window_s


def check_action_key(already_written: bool) -> bool:
    return not already_written


def check_policy_overtime(assigned_hours: int, cap_remaining: int, has_exception: bool) -> bool:
    return assigned_hours <= cap_remaining or has_exception


def check_policy_complete(unsupported: int) -> bool:
    return unsupported <= 0


def check_affirmation(transcript: str) -> bool:
    words = set(re.findall(r"[a-z]+", (transcript or "").lower()))
    return bool(words & AFF) and not (words & NEG)


def check_count_agreement(transcript: str, value: int, parsed: int | None) -> bool:
    """The spoken number and the value passed to the tool must be the same number."""
    if parsed is None:
        return False
    return parsed == value
