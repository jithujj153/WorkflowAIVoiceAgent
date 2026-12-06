"""Fixed phrases built from engine output. The model is not asked to do the arithmetic."""

from __future__ import annotations

from datetime import date


def grade_copy(result: dict) -> dict:
    supported = f"{result['supported']:,}"
    unsupported = f"{result['unsupported']:,}"
    grade = result["grade"]
    if grade == "UNKNOWN":
        missing = ", ".join(result["missing"]) or "evidence"
        return {
            "verdict": "Not pakka yet — evidence is missing",
            "split": None,
            "speech": f"Abhi Unknown hai. {missing} nahi mila, isliye main maan ke nahi chal raha.",
        }
    if grade == "CONFIRMED":
        return {
            "verdict": "Pakka — the count matches",
            "split": f"{supported} confirmed",
            "speech": f"Count match ho gaya. {supported} pieces confirmed hain.",
        }
    if grade == "CONSISTENT":
        return {
            "verdict": "Consistent with the evidence",
            "split": f"{supported} supported",
            "speech": f"Evidence se {supported} consistent hai. Koi conflict nahi.",
        }
    return {
        "verdict": f"Not pakka — {unsupported} unsupported",
        "split": f"{supported} supported, {unsupported} unsupported",
        "speech": (
            f"{supported} supported hain, {unsupported} ka hisaab nahi."
        ),
    }


def explain(result: dict | None, recovery: dict | None) -> str:
    """One English sentence for the verdict band. Numbers come from the engine."""
    if not result or not result.get("grade"):
        return "Not checked yet. Pakka reads the machine log and the issue slip before it answers."
    if result["grade"] == "UNKNOWN":
        missing = ", ".join(result.get("missing") or []) or "evidence"
        return f"Unknown. {missing} is missing, so it is not treated as zero."
    supported = f"{int(result['supported']):,}"
    if result["grade"] != "CONFLICT":
        return f"{supported} pieces are supported by the evidence on record."
    unsupported = int(result.get("unsupported") or 0)
    text = f"{supported} pieces are supported. {unsupported:,} are not."
    if recovery and recovery.get("shortfall"):
        hours = recovery.get("hours")
        hours_bit = f" in {hours:g} h" if isinstance(hours, (int, float)) else ""
        text += (
            f" {int(recovery['remaining']):,} still to make and "
            f"{int(recovery['capacity']):,} possible{hours_bit}, "
            f"so the shortfall is {int(recovery['shortfall']):,}."
        )
    return text


def plan_copy(order: dict, recovery: dict, plan_id: str) -> dict:
    day = date.fromisoformat(order["due_at"]).strftime("%A")
    overtime = recovery["overtime"]
    if overtime:
        who = ", ".join(f"{item['operator']} se {item['hours']} ghanta overtime" for item in overtime)
    else:
        who = "overtime nahi chahiye"
    bag = ""
    if recovery["bags"]:
        bag = (
            f" Material {recovery['material_short_kg']} kg kam hai, "
            f"isliye {recovery['bags']} bag ({recovery['bag_kg']} kg)."
        )
    speech = (
        f"{recovery['remaining']:,} baaki hain. "
        f"{recovery['capacity']:,} ban sakte hain, {recovery['shortfall']:,} kam. "
        f"{who}.{bag} Plan {plan_id}. Haan karein?"
    )
    if recovery["shortfall"]:
        verdict = f"{day}: not pakka — {recovery['shortfall']:,} short"
    else:
        verdict = f"{day}: capacity covers the remainder"
    return {"verdict": verdict, "speech": speech}


def weighing_copy(plan_id: str) -> dict:
    return {
        "verdict": "Not pakka yet — evidence is missing",
        "speech": (
            f"Supervisor nahi uthe. Grade Unknown hi rahega. "
            f"Ek weighing task propose kiya hai, plan {plan_id}. Haan karein?"
        ),
    }


def ambiguous_copy(orders: list[dict]) -> str:
    bits = [f"{order['case_id']} ({order['product']}, due {order['due_at']})" for order in orders]
    return "Do se zyada match hain. Kaunsa order? " + "; ".join(bits) if len(orders) > 2 else (
        "Do orders hain. Kaunsa? " + "; ".join(bits)
    )
