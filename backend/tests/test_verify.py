"""Engine cases. No network. These are the Phase 2 gate."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.verify import MachineRun, Product, machine_limit, material_limit, reallocate, verify

CASES = json.loads((Path(__file__).parent / "cases.json").read_text())
PRODUCT = Product(**CASES["product"])
MOULD = CASES["mould"]


def _runs(minutes: dict[str, float]) -> dict[str, MachineRun]:
    return {
        machine: MachineRun(machine, MOULD["cavities"], MOULD["cycle_s"], mins)
        for machine, mins in minutes.items()
    }


def _check(result: dict, expect: dict) -> None:
    for key in ("grade", "supported", "unsupported", "material_limit", "material_unsupported"):
        if key in expect:
            assert result[key] == expect[key], key
    if "limit" in expect:
        assert result["per_machine"][0]["limit"] == expect["limit"]
    if "near_limit" in expect:
        assert result["per_machine"][0]["near_limit"] is expect["near_limit"]
    if "near_pct" in expect:
        assert result["per_machine"][0]["near_pct"] == expect["near_pct"]
    if "material_over" in expect:
        assert result["material_check"]["over"] == expect["material_over"]
    if "missing" in expect:
        for item in expect["missing"]:
            assert item in result["missing"]
    if expect.get("m4_near_limit"):
        row = next(item for item in result["per_machine"] if item["machine"] == "M4")
        assert row["near_limit"] is True
        assert row["near_pct"] == expect["m4_near_pct"]
        assert row["limit"] == expect["m4_limit"]


@pytest.mark.parametrize("case", CASES["cases"], ids=lambda case: str(case["id"]))
def test_engine_cases(case: dict) -> None:
    result = verify(
        case["claims"],
        _runs(case["minutes"]),
        case["material_kg"],
        PRODUCT,
        counted=case["counted"],
    )
    _check(result, case["expect"])


def test_pooling_would_hide_a_conflict() -> None:
    """5,900 on M3 alone. M4's 720 must not be added in to save it."""
    runs = _runs({"M3": 660, "M4": 90})
    assert machine_limit(runs["M3"]) == 5280
    assert machine_limit(runs["M4"]) == 720
    result = verify({"M3": 5900}, runs, 75, PRODUCT)
    assert result["grade"] == "CONFLICT"
    assert result["unsupported"] == 620
    assert result["per_machine"][0]["limit"] == 5280


def test_counted_above_the_machine_limit_is_conflict_not_confirmed() -> None:
    result = verify({"M3": 6200}, _runs({"M3": 660}), 75, PRODUCT, counted=6200)
    assert result["grade"] == "CONFLICT"
    assert result["grade"] != "CONFIRMED"
    assert result["unsupported"] == 920


def test_over_count_outside_tolerance_is_conflict() -> None:
    result = verify({"M3": 4000}, _runs({"M3": 540}), 60, PRODUCT, counted=4005)
    assert result["grade"] == "CONFLICT"
    assert result["unsupported"] == 5


def test_missing_evidence_is_not_treated_as_zero() -> None:
    no_run = verify({"M3": 4000}, {}, 75, PRODUCT)
    no_material = verify({"M3": 4000}, _runs({"M3": 540}), None, PRODUCT)
    neither = verify({"M3": 4000}, {}, None, PRODUCT)
    assert no_run["grade"] == "UNKNOWN"
    assert no_material["grade"] == "UNKNOWN"
    assert neither["grade"] == "UNKNOWN"
    assert "CONFLICT" not in {no_run["grade"], no_material["grade"], neither["grade"]}


def test_material_limits() -> None:
    assert material_limit(75, PRODUCT) == 6009
    assert material_limit(60, PRODUCT) == 4807
    assert material_limit(55, PRODUCT) == 4407


def test_reallocate_moves_the_register_total() -> None:
    moved = reallocate({"M3": 6200}, "M4", 700)
    assert moved == {"M4": 700, "M3": 5500}
    assert reallocate({"M3": 6200}, "M4", 7000) is None
