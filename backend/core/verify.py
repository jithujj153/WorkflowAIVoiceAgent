"""Pure verification. No model, no I/O. Piece counts stay integers."""

from __future__ import annotations

from dataclasses import dataclass
from math import floor


@dataclass(frozen=True)
class Product:
    part_weight_g: float
    waste_pct: float

    @property
    def grams_per_part(self) -> float:
        return self.part_weight_g * (1 + self.waste_pct)

    @property
    def milligrams_per_part(self) -> int:
        return round(self.grams_per_part * 1000)


@dataclass(frozen=True)
class MachineRun:
    machine_id: str
    cavities: int
    cycle_s: float
    minutes_run: float


def machine_limit(run: MachineRun) -> int:
    cycles = floor(run.minutes_run * 60 / run.cycle_s)
    return cycles * run.cavities


def material_limit(kg: float, product: Product) -> int:
    """Whole caps one kilogram-mass can make. Integer division, no float floor error."""
    milligrams = int(round(kg * 1000)) * 1000
    return milligrams // product.milligrams_per_part


def verify(
    claims: dict[str, int],
    runs: dict[str, MachineRun],
    material_kg: float | None,
    product: Product,
    counted: int | None = None,
    near: float = 0.97,
    count_tol: int = 0,
) -> dict:
    """Grade one order.

    Priority: a broken limit is Conflict, even when other evidence is missing.
    Otherwise missing evidence is Unknown, and it is never treated as zero.
    Otherwise a count within tolerance is Confirmed. Otherwise Consistent.
    An over-count outside tolerance is also Conflict. It does not add pieces
    on top of a machine or material gap that is already in the split.
    """
    missing: list[str] = []
    rows: list[dict] = []
    if not claims:
        missing.append("claims")

    supported_by_machine = 0
    unverified = 0
    machine_unsupported = 0
    for machine, claimed in claims.items():
        run = runs.get(machine)
        if run is None:
            missing.append(f"run:{machine}")
            unverified += claimed
            supported_by_machine += claimed
            rows.append({
                "machine": machine,
                "claimed": claimed,
                "limit": None,
                "supported": None,
                "unsupported": None,
                "near_limit": False,
                "near_pct": None,
            })
            continue
        limit = machine_limit(run)
        supported = min(claimed, limit)
        supported_by_machine += supported
        machine_unsupported += claimed - supported
        near_limit = limit > 0 and near * limit < claimed <= limit
        near_pct = round(1000 * claimed / limit) / 10 if limit else None
        rows.append({
            "machine": machine,
            "claimed": claimed,
            "limit": limit,
            "supported": supported,
            "unsupported": claimed - supported,
            "near_limit": near_limit,
            "near_pct": near_pct,
        })

    material_limit_pcs = None
    material_unsupported = None
    material_check = None
    if material_kg is None:
        missing.append("material")
    else:
        material_limit_pcs = material_limit(material_kg, product)
        material_unsupported = max(0, supported_by_machine - material_limit_pcs)
        claimed_total = sum(claims.values())
        material_check = {
            "claimed_total": claimed_total,
            "limit": material_limit_pcs,
            "over": max(0, claimed_total - material_limit_pcs),
        }

    after_material = supported_by_machine - (material_unsupported or 0)
    if counted is None:
        count_unsupported = 0
    else:
        count_unsupported = max(0, after_material - counted - count_tol)
    supported = after_material - count_unsupported
    unsupported = machine_unsupported + (material_unsupported or 0) + count_unsupported

    over_count = 0
    if counted is not None:
        over_count = max(0, counted - after_material - count_tol)

    if unsupported > 0:
        grade = "CONFLICT"
    elif over_count > 0:
        grade = "CONFLICT"
        unsupported = over_count
    elif missing:
        grade = "UNKNOWN"
    elif counted is not None:
        grade = "CONFIRMED"
    else:
        grade = "CONSISTENT"

    return {
        "grade": grade,
        "per_machine": rows,
        "supported": supported - unverified,
        "unverified": unverified,
        "unsupported": unsupported,
        "material_limit": material_limit_pcs,
        "material_unsupported": material_unsupported,
        "material_check": material_check,
        "count_unsupported": count_unsupported,
        "missing": missing,
    }


def cap_grade(result: dict, estimate: bool) -> dict:
    """An estimate converted from another unit is never Confirmed."""
    if estimate and result["grade"] == "CONFIRMED":
        return {**result, "grade": "CONSISTENT", "estimate": True}
    return {**result, "estimate": estimate}


def reallocate(claims: dict[str, int], machine: str, qty: int) -> dict[str, int] | None:
    """Move `qty` of an existing total onto `machine`. The model does not subtract.

    Used when the register booked every piece on one machine and the supervisor
    says some of those pieces were made on another. Returns None when `qty`
    is outside the current total.
    """
    if qty < 0:
        return None
    total = sum(claims.values())
    if qty > total:
        return None
    others = {key: value for key, value in claims.items() if key != machine}
    updated = {machine: qty}
    rest = total - qty
    if rest:
        if not others:
            return None
        host = max(others, key=others.get)
        updated[host] = rest
    return {key: value for key, value in updated.items() if value}
