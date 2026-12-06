"""Fixed demo factory. Same input, same state, including across two resets."""

from __future__ import annotations

from dataclasses import dataclass, field

from core.config import DEMO_CASE_ID, DEMO_ORDER_ID


def _machine(index: int) -> dict:
    mould = index in {3, 4}
    if index == 3:
        status, booked = "running", None
    elif index == 4:
        status, booked = "booked", "O-1033"
    else:
        status, booked = "idle", None
    return {
        "id": f"M{index}",
        "name": f"Machine {index}",
        "cavities": 4 if mould else 2,
        "cycle_s": 30 if mould else 45,
        "status": status,
        "booked_order_id": booked,
    }


def seed_factory() -> dict:
    """10 machines, 10 open orders, 3 operators. Demo order is O-1042.

    Machine 4 ran 1.5 h on the demo order and is then committed to O-1033
    until Friday, so recovery overtime cannot move onto it.

    Four further orders are already checked, each with a different grade:
    Desai handles are counted and confirmed, Banerjee preforms overrun the
    machine, Nair lids sit inside the limits with no weighing, and Patel
    spouts have a run and a claim but no material issue.
    """
    products = {
        "P-CAP": {"id": "P-CAP", "name": "PET cap", "part_weight_g": 12, "waste_pct": 0.04},
        "P-JAR": {"id": "P-JAR", "name": "Jar", "part_weight_g": 20, "waste_pct": 0.04},
        "P-HANDLE": {"id": "P-HANDLE", "name": "Handle", "part_weight_g": 8, "waste_pct": 0.04},
        "P-PRE": {"id": "P-PRE", "name": "Preform", "part_weight_g": 25, "waste_pct": 0.04},
        "P-LID": {"id": "P-LID", "name": "Lid", "part_weight_g": 6, "waste_pct": 0.04},
        "P-SPOUT": {"id": "P-SPOUT", "name": "Spout", "part_weight_g": 15, "waste_pct": 0.04},
    }
    machines = {f"M{i}": _machine(i) for i in range(1, 11)}
    orders = {
        "O-1042": {
            "id": "O-1042", "customer": "Gupta ji", "product_id": "P-CAP",
            "qty_due": 10000, "due_at": "2026-12-11", "status": "open",
            "case_id": DEMO_CASE_ID,
        },
        "O-1048": {
            "id": "O-1048", "customer": "Gupta ji", "product_id": "P-JAR",
            "qty_due": 2000, "due_at": "2026-12-18", "status": "open",
            "case_id": "GUP-4480",
        },
        "O-1033": {
            "id": "O-1033", "customer": "Kumar", "product_id": "P-CAP",
            "qty_due": 8000, "due_at": "2026-12-11", "status": "open",
            "case_id": "KUM-4468",
        },
        "O-1055": {
            "id": "O-1055", "customer": "Mehta", "product_id": "P-CAP",
            "qty_due": 3000, "due_at": "2026-12-20", "status": "open",
            "case_id": "MEH-4502",
        },
        "O-1060": {
            "id": "O-1060", "customer": "Iyer", "product_id": "P-JAR",
            "qty_due": 1500, "due_at": "2026-12-22", "status": "open",
            "case_id": "IYE-4510",
        },
        "O-1066": {
            "id": "O-1066", "customer": "Sharma", "product_id": "P-CAP",
            "qty_due": 4500, "due_at": "2026-12-19", "status": "open",
            "case_id": "SHA-4521",
        },
        "O-1072": {
            "id": "O-1072", "customer": "Desai", "product_id": "P-HANDLE",
            "qty_due": 320, "due_at": "2026-12-23", "status": "open",
            "case_id": "DES-4530",
        },
        "O-1078": {
            "id": "O-1078", "customer": "Banerjee", "product_id": "P-PRE",
            "qty_due": 900, "due_at": "2026-12-14", "status": "open",
            "case_id": "BAN-4534",
        },
        "O-1084": {
            "id": "O-1084", "customer": "Nair", "product_id": "P-LID",
            "qty_due": 700, "due_at": "2026-12-24", "status": "open",
            "case_id": "NAI-4540",
        },
        "O-1090": {
            "id": "O-1090", "customer": "Patel", "product_id": "P-SPOUT",
            "qty_due": 500, "due_at": "2026-12-25", "status": "open",
            "case_id": "PAT-4548",
        },
    }
    runs = {
        "R-M3-1042": {
            "id": "R-M3-1042", "machine_id": "M3", "order_id": DEMO_ORDER_ID,
            "start": "2026-12-04T08:00:00+05:30", "end": "2026-12-04T19:00:00+05:30",
            "minutes": 660, "shift": "day",
        },
        "R-M4-1042": {
            "id": "R-M4-1042", "machine_id": "M4", "order_id": DEMO_ORDER_ID,
            "start": "2026-12-04T08:00:00+05:30", "end": "2026-12-04T09:30:00+05:30",
            "minutes": 90, "shift": "day",
        },
        "R-M4-1033": {
            "id": "R-M4-1033", "machine_id": "M4", "order_id": "O-1033",
            "start": "2026-12-04T10:00:00+05:30", "end": "2026-12-04T18:00:00+05:30",
            "minutes": 480, "shift": "day",
        },
        "R-M1-1072": {
            "id": "R-M1-1072", "machine_id": "M1", "order_id": "O-1072",
            "start": "2026-12-05T08:00:00+05:30", "end": "2026-12-05T10:00:00+05:30",
            "minutes": 120, "shift": "day",
        },
        "R-M2-1078": {
            "id": "R-M2-1078", "machine_id": "M2", "order_id": "O-1078",
            "start": "2026-12-05T08:00:00+05:30", "end": "2026-12-05T09:00:00+05:30",
            "minutes": 60, "shift": "day",
        },
        "R-M5-1084": {
            "id": "R-M5-1084", "machine_id": "M5", "order_id": "O-1084",
            "start": "2026-12-05T08:00:00+05:30", "end": "2026-12-05T11:00:00+05:30",
            "minutes": 180, "shift": "day",
        },
        "R-M6-1090": {
            "id": "R-M6-1090", "machine_id": "M6", "order_id": "O-1090",
            "start": "2026-12-05T08:00:00+05:30", "end": "2026-12-05T09:30:00+05:30",
            "minutes": 90, "shift": "day",
        },
    }
    availability = [
        {"machine_id": "M3", "order_id": DEMO_ORDER_ID, "hours_available_before_due": 8},
        {"machine_id": "M4", "order_id": DEMO_ORDER_ID, "hours_available_before_due": 0},
    ]
    material = {
        "MAT-1042": {"id": "MAT-1042", "order_id": DEMO_ORDER_ID, "batch": "B-17", "kg_issued": 75},
        "MAT-1072": {"id": "MAT-1072", "order_id": "O-1072", "batch": "B-21", "kg_issued": 5},
        "MAT-1078": {"id": "MAT-1078", "order_id": "O-1078", "batch": "B-22", "kg_issued": 20},
        "MAT-1084": {"id": "MAT-1084", "order_id": "O-1084", "batch": "B-23", "kg_issued": 5},
    }
    store = {
        "P-CAP": {"product_id": "P-CAP", "kg_free": 40},
        "P-JAR": {"product_id": "P-JAR", "kg_free": 25},
        "P-HANDLE": {"product_id": "P-HANDLE", "kg_free": 12},
        "P-PRE": {"product_id": "P-PRE", "kg_free": 30},
        "P-LID": {"product_id": "P-LID", "kg_free": 8},
        "P-SPOUT": {"product_id": "P-SPOUT", "kg_free": 0},
    }
    claims = {
        "C-REG-1042": {
            "id": "C-REG-1042", "order_id": DEMO_ORDER_ID, "machine_id": "M3",
            "shift": "day", "qty": 6200, "source": "register", "status": "final",
            "supersedes": None, "estimate": False,
            "dedupe_key": "O-1042|M3|day|6200", "at": "2026-12-06T02:30:00+00:00",
        },
        "C-REG-1072": {
            "id": "C-REG-1072", "order_id": "O-1072", "machine_id": "M1",
            "shift": "day", "qty": 320, "source": "register", "status": "final",
            "supersedes": None, "estimate": False,
            "dedupe_key": "O-1072|M1|day|320", "at": "2026-12-06T02:30:00+00:00",
        },
        "C-REG-1078": {
            "id": "C-REG-1078", "order_id": "O-1078", "machine_id": "M2",
            "shift": "day", "qty": 400, "source": "register", "status": "final",
            "supersedes": None, "estimate": False,
            "dedupe_key": "O-1078|M2|day|400", "at": "2026-12-06T02:30:00+00:00",
        },
        "C-REG-1084": {
            "id": "C-REG-1084", "order_id": "O-1084", "machine_id": "M5",
            "shift": "day", "qty": 400, "source": "register", "status": "final",
            "supersedes": None, "estimate": False,
            "dedupe_key": "O-1084|M5|day|400", "at": "2026-12-06T02:30:00+00:00",
        },
        "C-REG-1090": {
            "id": "C-REG-1090", "order_id": "O-1090", "machine_id": "M6",
            "shift": "day", "qty": 180, "source": "register", "status": "final",
            "supersedes": None, "estimate": False,
            "dedupe_key": "O-1090|M6|day|180", "at": "2026-12-06T02:30:00+00:00",
        },
    }
    counts = {
        "CNT-1072": {"id": "CNT-1072", "order_id": "O-1072", "machine_id": "M1", "shots": 160},
    }
    operators = {
        "OP-SURESH": {"id": "OP-SURESH", "name": "Suresh", "ot_hours_today": 0, "ot_cap_h": 2},
        "OP-IMRAN": {"id": "OP-IMRAN", "name": "Imran", "ot_hours_today": 0, "ot_cap_h": 2},
        "OP-RAMESH": {"id": "OP-RAMESH", "name": "Ramesh", "ot_hours_today": 0, "ot_cap_h": 2},
    }
    cases = {}
    for order in orders.values():
        cases[order["case_id"]] = {
            "id": order["case_id"],
            "order_id": order["id"],
            "owner_session": None,
            "supervisor_session": None,
            "state": "open",
            "ring_started_at": None,
            "focus_machine": None,
            "last_grade": None,
            "exception": None,
            "manual_fix": False,
            "last_owner_transcript": "",
            "last_supervisor_transcript": "",
            "awaiting": None,
        }
    factory = {
        "products": products,
        "machines": machines,
        "orders": orders,
        "runs": runs,
        "availability": availability,
        "material": material,
        "store": store,
        "counts": counts,
        "claims": claims,
        "operators": operators,
        "cases": cases,
        "pending_numbers": {},
        "plans": {},
        "actions": {},
        "audit": [{
            "id": "A-SEED", "actor": "system", "role": "system",
            "event": "factory_seeded", "ref": DEMO_CASE_ID, "at": "2026-12-06T02:30:00+00:00",
        }],
        "events": [],
        "seq": {"audit": 1, "event": 0, "pending": 0, "plan": 0, "action": 0, "claim": 5},
    }
    _stamp_checked(factory)
    return factory


def _stamp_checked(factory: dict) -> None:
    """Record engine grades for the four orders that already have evidence."""
    from datetime import datetime, timezone

    from agent.clock import FakeClock
    from agent.service import PakkaService

    clock = FakeClock(datetime(2026, 12, 6, 4, 30, tzinfo=timezone.utc))
    service = PakkaService(factory, clock)
    for case_id in ("DES-4530", "BAN-4534", "NAI-4540", "PAT-4548"):
        graded = service.verify(case_id)
        if not graded["ok"]:
            raise RuntimeError(graded.get("message") or case_id)


@dataclass
class MemoryStore:
    """One sandboxed factory per demo token. Firestore uses the same key layout."""

    spaces: dict[str, dict] = field(default_factory=dict)

    def get(self, token: str) -> dict:
        if token not in self.spaces:
            self.spaces[token] = seed_factory()
        return self.spaces[token]

    def reset(self, token: str) -> dict:
        self.spaces[token] = seed_factory()
        return self.spaces[token]
