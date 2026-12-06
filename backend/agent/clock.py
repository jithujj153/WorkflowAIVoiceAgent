"""Clocks so expiry, undo, and ring timeouts can be tested without sleeping."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self._now = start

    def now(self) -> datetime:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += timedelta(seconds=seconds)


def stamp(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat()


def parse_stamp(value: str) -> datetime:
    return datetime.fromisoformat(value)
