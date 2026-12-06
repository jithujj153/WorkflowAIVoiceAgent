"""Recovery arithmetic. The model reads this result and does not recompute it."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from math import ceil, floor

from core.verify import Product


def _kg(grams: Decimal) -> float:
    quantized = (grams / Decimal(1000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(quantized)


def plan_recovery(
    qty_due: int,
    supported: int,
    hours_available: float,
    rate_per_hour: int,
    product: Product,
    kg_free: float,
    operators: list[dict],
    ot_cap_h: int = 2,
    bag_kg: int = 25,
) -> dict:
    remaining = max(0, qty_due - supported)
    capacity = floor(hours_available * rate_per_hour)
    shortfall = max(0, remaining - capacity)
    ot_hours = ceil(shortfall / rate_per_hour) if rate_per_hour and shortfall else 0

    assigned: list[dict] = []
    left = ot_hours
    for operator in operators:
        room = max(0, ot_cap_h - int(operator.get("ot_hours_today", 0)))
        take = min(left, room)
        if take:
            assigned.append({"operator": operator["name"], "hours": take})
            left -= take

    grams = Decimal(remaining) * Decimal(product.milligrams_per_part) / Decimal(1000)
    need_kg = _kg(grams)
    short_kg = _kg(max(Decimal(0), grams - Decimal(str(kg_free)) * Decimal(1000)))
    bags = ceil(short_kg / bag_kg) if short_kg else 0
    margin = capacity + ot_hours * rate_per_hour - remaining

    return {
        "remaining": remaining,
        "capacity": capacity,
        "shortfall": shortfall,
        "ot_hours": ot_hours,
        "margin": margin,
        "overtime": assigned,
        "needs_exception": left > 0,
        "material_need_kg": need_kg,
        "material_short_kg": short_kg,
        "bags": bags,
        "bag_kg": bag_kg,
    }
