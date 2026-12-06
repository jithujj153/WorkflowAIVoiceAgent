import json

from store.seed import MemoryStore, seed_factory


def _dump(factory: dict) -> str:
    return json.dumps(factory, sort_keys=True)


def test_seed_shape_and_the_machine_4_story() -> None:
    factory = seed_factory()
    assert len(factory["machines"]) == 10
    assert len(factory["orders"]) == 10
    assert len(factory["operators"]) == 3
    gupta = [order for order in factory["orders"].values() if order["customer"] == "Gupta ji"]
    assert len(gupta) == 2

    demo = factory["orders"]["O-1042"]
    assert demo["qty_due"] == 10000
    assert demo["due_at"] == "2026-12-11"
    assert factory["machines"]["M4"]["status"] == "booked"
    assert factory["machines"]["M4"]["booked_order_id"] == "O-1033"
    claim = factory["claims"]["C-REG-1042"]
    assert claim["qty"] == 6200
    assert claim["machine_id"] == "M3"
    assert factory["material"]["MAT-1042"]["kg_issued"] == 75
    assert factory["store"]["P-CAP"]["kg_free"] == 40
    hours = {row["machine_id"]: row["hours_available_before_due"] for row in factory["availability"]}
    assert hours == {"M3": 8, "M4": 0}
    assert factory["runs"]["R-M3-1042"]["minutes"] == 660
    assert factory["runs"]["R-M4-1042"]["minutes"] == 90


def test_reset_twice_is_identical_and_guests_do_not_share_state() -> None:
    store = MemoryStore()
    first = _dump(store.reset("guest-a"))
    store.get("guest-a")["claims"]["C-REG-1042"]["qty"] = 1
    second = _dump(store.reset("guest-a"))
    third = _dump(store.reset("guest-a"))
    assert first == second == third

    other = store.get("guest-b")
    assert other["claims"]["C-REG-1042"]["qty"] == 6200
    store.reset("guest-a")
    assert store.get("guest-b")["claims"]["C-REG-1042"]["qty"] == 6200
