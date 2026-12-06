"""Results the evaluation page is allowed to show. Voice cells stay empty."""

from __future__ import annotations

import json
from pathlib import Path

from agent.scenarios import text_cases
from core.plan import plan_recovery
from core.verify import MachineRun, Product, verify

CASES_PATH = Path(__file__).resolve().parents[1] / "tests" / "cases.json"

NAMES = {
    1: "Clean, confirmed",
    2: "Normal, consistent",
    3: "Suspiciously tight",
    4: "Main demo",
    5: "Material conflict",
    6: "Missing evidence",
    7: "Supervisor unreachable",
    8: "Duplicate report",
    9: "Ambiguous order",
    10: "Confusable numbers",
    11: "Mid-sentence correction",
    12: "Owner changes the plan",
    13: "Out-of-policy overtime",
    14: "Premature complete",
    15: "No clear approval",
    16: "Wrong role",
    17: "Undo",
    18: "Material shortfall",
    19: "Code-switch",
    20: "Wrong unit",
}

EXPECTED = {
    1: "Confirmed. 4,000 counted, inside both limits.",
    2: "Consistent. Limit 4,080, no counter.",
    3: "Consistent, near the limit (99.3%).",
    4: "Conflict. 5,980 supported, 220 unsupported, material over by 191.",
    5: "Conflict. 193 pieces past the material limit.",
    6: "Unknown when the run or the material is missing. Not Conflict.",
    7: "Stays Unknown. A weighing task is proposed and not written.",
    8: "The same count is refused inside 10 minutes.",
    9: "Two Gupta orders. The agent asks which one.",
    10: "A captured value that disagrees with the transcript is not stored.",
    11: "The sentence ends on 700, and 900 is discarded.",
    12: "Plan v1 is superseded and never executes.",
    13: "3 hours splits into Suresh 2 h and Imran 1 h.",
    14: "Complete is blocked. Partial dispatch of 5,980 is offered.",
    15: "A hedged yes writes nothing. The plan expires after 120 s.",
    16: "The supervisor cannot approve.",
    17: "Undo works inside 5 minutes and is flagged after that.",
    18: "Short 10.17 kg, so one 25 kg bag.",
    19: "A mixed sentence still captures 700 on Machine 4.",
    20: "60 kg is about 4,807 pieces, graded at most Consistent.",
}


def _engine_rows() -> dict[int, dict]:
    payload = json.loads(CASES_PATH.read_text())
    product = Product(**payload["product"])
    mould = payload["mould"]
    grouped: dict[int, dict] = {}
    for case in payload["cases"]:
        runs = {
            machine: MachineRun(machine, mould["cavities"], mould["cycle_s"], minutes)
            for machine, minutes in case["minutes"].items()
        }
        result = verify(case["claims"], runs, case["material_kg"], product, counted=case["counted"])
        expect = case["expect"]
        ok = True
        detail = []
        for key in ("grade", "supported", "unsupported", "material_limit", "material_unsupported"):
            if key in expect and result.get(key) != expect[key]:
                ok = False
                detail.append(f"{key}={result.get(key)}")
        if "material_over" in expect and (result.get("material_check") or {}).get("over") != expect["material_over"]:
            ok = False
            detail.append("material over")
        if "missing" in expect and any(item not in result["missing"] for item in expect["missing"]):
            ok = False
            detail.append("missing")
        case_id = int(case.get("report_as", case["id"]))
        slot = grouped.setdefault(case_id, {"passed": True, "observed": [], "detail": []})
        slot["passed"] = slot["passed"] and ok
        slot["detail"].extend(detail)
        slot["observed"].append({
            "stage": case["id"],
            "grade": result["grade"],
            "supported": result["supported"],
            "unsupported": result["unsupported"],
        })
    return grouped


def _plan_rows() -> dict[int, dict]:
    product = Product(12, 0.04)
    operators = [
        {"name": "Suresh", "ot_hours_today": 0},
        {"name": "Imran", "ot_hours_today": 0},
    ]
    recovery = plan_recovery(10000, 5980, 8, 480, product, 40, operators)
    split = plan_recovery(1440, 0, 0, 480, product, 100, operators)
    material_ok = (
        recovery["material_need_kg"] == 50.17
        and recovery["material_short_kg"] == 10.17
        and recovery["bags"] == 1
        and recovery["shortfall"] == 180
        and recovery["margin"] == 300
    )
    split_ok = split["overtime"] == [
        {"operator": "Suresh", "hours": 2},
        {"operator": "Imran", "hours": 1},
    ] and split["needs_exception"] is False
    return {
        13: {
            "passed": split_ok,
            "observed": split["overtime"],
            "detail": [] if split_ok else ["split"],
        },
        18: {
            "passed": material_ok,
            "observed": {
                "need_kg": recovery["material_need_kg"],
                "short_kg": recovery["material_short_kg"],
                "bags": recovery["bags"],
            },
            "detail": [] if material_ok else ["material"],
        },
    }


def verification_report() -> dict:
    engine = _engine_rows()
    engine.update(_plan_rows())
    try:
        text = {row["id"]: row for row in text_cases()}
    except Exception as exc:  # a broken scenario is a failed result, not a 500
        text = {0: {"passed": False, "detail": str(exc), "observed": None}}
    rows = []
    for case_id in range(1, 21):
        engine_row = engine.get(case_id)
        text_row = text.get(case_id)
        rows.append({
            "id": case_id,
            "name": NAMES[case_id],
            "expected": EXPECTED[case_id],
            "engine": None if engine_row is None else {
                "passed": engine_row["passed"],
                "observed": engine_row["observed"],
                "detail": "; ".join(engine_row["detail"]),
            },
            "text": None if text_row is None else {
                "passed": text_row["passed"],
                "observed": text_row.get("observed"),
                "detail": text_row.get("detail") or "",
            },
            "voice": "not_run",
        })
    engine_rows = [row for row in rows if row["engine"]]
    text_rows = [row for row in rows if row["text"]]
    return {
        "cases": rows,
        "engine_passed": sum(1 for row in engine_rows if row["engine"]["passed"]),
        "engine_total": len(engine_rows),
        "text_passed": sum(1 for row in text_rows if row["text"]["passed"]),
        "text_total": len(text_rows),
        "voice": "not_run",
        "headline": "Engine and text path are measured. Voice runs are not, so this is not a voice score.",
        "benchmark": {
            "recorded": False,
            "utterances": 0,
            "disclosure": (
                "The 50 test utterances have not been recorded, so every cell is empty. "
                "Tuning lines are a separate list of 15 and are not part of this table."
            ),
            "conditions": ["Clean", "15 dB SNR", "5 dB SNR", "0 dB SNR"],
            "columns": [
                "first_pass_exact",
                "after_one_correction",
                "reask_rate",
                "wrong_values_committed",
                "median_ms",
                "p95_ms",
            ],
        },
        "latency": {"p50": None, "p95": None, "n": 0},
        "cost_inr": None,
        "cost_note": "No token usage has been measured, so there is no cost per check.",
    }
