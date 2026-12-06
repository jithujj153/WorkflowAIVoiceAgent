from core.plan import plan_recovery
from core.verify import Product

PRODUCT = Product(12, 0.04)


def _ops(*names: str, cap: int = 2) -> list[dict]:
    return [{"name": name, "ot_hours_today": 0, "ot_cap_h": cap} for name in names]


def test_case_4_recovery_and_case_18_material() -> None:
    plan = plan_recovery(10000, 5980, 8, 480, PRODUCT, 40, _ops("Suresh", "Imran"))
    assert plan["remaining"] == 4020
    assert plan["capacity"] == 3840
    assert plan["shortfall"] == 180
    assert plan["ot_hours"] == 1
    assert plan["margin"] == 300
    assert plan["overtime"] == [{"operator": "Suresh", "hours": 1}]
    assert plan["needs_exception"] is False
    assert plan["material_need_kg"] == 50.17
    assert plan["material_short_kg"] == 10.17
    assert plan["bags"] == 1


def test_case_13_splits_three_hours_across_the_cap() -> None:
    plan = plan_recovery(1440, 0, 0, 480, PRODUCT, 100, _ops("Suresh", "Imran"))
    assert plan["ot_hours"] == 3
    assert plan["overtime"] == [
        {"operator": "Suresh", "hours": 2},
        {"operator": "Imran", "hours": 1},
    ]
    assert plan["needs_exception"] is False


def test_one_operator_cannot_absorb_three_hours() -> None:
    plan = plan_recovery(1440, 0, 0, 480, PRODUCT, 100, _ops("Suresh"))
    assert plan["overtime"] == [{"operator": "Suresh", "hours": 2}]
    assert plan["needs_exception"] is True
