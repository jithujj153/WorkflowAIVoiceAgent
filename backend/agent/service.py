"""Tool implementations. Each one loads the factory, calls core, and records an event."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import timedelta

from agent.clock import FakeClock, SystemClock, parse_stamp, stamp
from agent.speech import grade_copy, plan_copy, weighing_copy
from core.config import (
    BAG_KG,
    DEDUPE_WINDOW_S,
    OVERTIME_CAP_H,
    PLAN_EXPIRY_S,
    RING_ATTEMPT_S,
    RING_ATTEMPTS,
    UNDO_WINDOW_S,
)
from core.gates import (
    canonical_hash,
    check_action_key,
    check_affirmation,
    check_claim_dedupe,
    check_plan_expiry,
    check_plan_hash,
    check_policy_complete,
    check_policy_overtime,
    check_role,
    check_undo_window,
)
from core.numbers import parse_utterance, readback
from core.plan import plan_recovery
from core.verify import MachineRun, Product, cap_grade, machine_limit, material_limit, reallocate, verify

OWNER_WRITES = {"approve", "undo", "mark_complete", "partial_dispatch", "exception"}


class PakkaService:
    def __init__(self, factory: dict, clock: SystemClock | FakeClock | None = None) -> None:
        self.factory = factory
        self.clock = clock or SystemClock()
        self._stack: list[list[dict]] = []

    # -- recording ----------------------------------------------------------

    @contextmanager
    def _call(self):
        buf: list[dict] = []
        self._stack.append(buf)
        try:
            yield buf
        finally:
            self._stack.pop()

    def _iso(self) -> str:
        return stamp(self.clock.now())

    def _event(self, case_id: str, kind: str, role: str, tool: str, args: dict, result: dict) -> dict:
        self.factory["seq"]["event"] += 1
        event = {
            "id": f"E-{self.factory['seq']['event']:04d}",
            "case_id": case_id,
            "type": kind,
            "actor": role,
            "tool": tool,
            "args": args,
            "result": result,
            "ms": 0,
            "tokens_in": None,
            "tokens_out": None,
            "at": self._iso(),
        }
        self.factory["events"].append(event)
        for buf in self._stack:
            buf.append(event)
        return event

    def _audit(self, actor: str, role: str, event: str, ref: str) -> dict:
        self.factory["seq"]["audit"] += 1
        row = {
            "id": f"A-{self.factory['seq']['audit']:04d}",
            "actor": actor,
            "role": role,
            "event": event,
            "ref": ref,
            "at": self._iso(),
        }
        self.factory["audit"].append(row)
        return row

    def _ok(self, events: list[dict], **data) -> dict:
        return {"ok": True, "data": data, "events": list(events)}

    def _no(self, case_id: str, role: str, code: str, message: str, ref: str = "", **data) -> dict:
        self._audit(role, role, f"refused:{code}", ref or case_id)
        self._event(case_id, "refusal", role, code, {}, {"code": code, "message": message})
        events = list(self._stack[-1]) if self._stack else []
        return {"ok": False, "code": code, "message": message, "data": data, "events": events}

    def _case(self, case_id: str) -> dict:
        case = self.factory["cases"].get(case_id)
        if case is None:
            raise KeyError(case_id)
        return case

    def _order(self, case: dict) -> dict:
        return self.factory["orders"][case["order_id"]]

    def _product(self, order: dict) -> Product:
        raw = self.factory["products"][order["product_id"]]
        return Product(raw["part_weight_g"], raw["waste_pct"])

    def _final_claims(self, order_id: str) -> tuple[dict[str, int], bool]:
        claims: dict[str, int] = {}
        estimate = False
        for claim in self.factory["claims"].values():
            if claim["order_id"] == order_id and claim["status"] == "final":
                claims[claim["machine_id"]] = claim["qty"]
                estimate = estimate or bool(claim.get("estimate"))
        return claims, estimate

    def _runs(self, order_id: str) -> dict[str, MachineRun]:
        found: dict[str, MachineRun] = {}
        for run in self.factory["runs"].values():
            if run["order_id"] != order_id:
                continue
            machine = self.factory["machines"][run["machine_id"]]
            previous = found.get(run["machine_id"])
            minutes = run["minutes"] + (previous.minutes_run if previous else 0)
            found[run["machine_id"]] = MachineRun(
                run["machine_id"], machine["cavities"], machine["cycle_s"], minutes,
            )
        return found

    def _material_kg(self, order_id: str) -> float | None:
        issued = [
            row["kg_issued"] for row in self.factory["material"].values()
            if row["order_id"] == order_id
        ]
        if not issued:
            return None
        return float(sum(issued))

    def _counted(self, order_id: str) -> int | None:
        rows = [row for row in self.factory["counts"].values() if row["order_id"] == order_id]
        if not rows:
            return None
        total = 0
        for row in rows:
            cavities = self.factory["machines"][row["machine_id"]]["cavities"]
            total += int(row["shots"]) * cavities
        return total

    def _focus_machine(self, order_id: str) -> str | None:
        claims, _ = self._final_claims(order_id)
        for run in self._runs(order_id).values():
            if run.machine_id not in claims:
                return run.machine_id
        return None

    def _rate(self, machine_id: str) -> int:
        machine = self.factory["machines"][machine_id]
        return int(machine["cavities"] * 3600 / machine["cycle_s"])

    def _hours(self, order_id: str, machine_id: str) -> float:
        for row in self.factory["availability"]:
            if row["order_id"] == order_id and row["machine_id"] == machine_id:
                return float(row["hours_available_before_due"])
        return 0

    def _operators(self, prefer: list[str] | None) -> list[dict]:
        operators = list(self.factory["operators"].values())
        if not prefer:
            return operators
        rank = {name: index for index, name in enumerate(prefer)}
        return sorted(operators, key=lambda item: (rank.get(item["name"], 100), item["name"]))

    def _plans_for(self, case_id: str) -> list[dict]:
        return [plan for plan in self.factory["plans"].values() if plan["case_id"] == case_id]

    def latest_plan(self, case_id: str, status: str | None = None) -> dict | None:
        plans = self._plans_for(case_id)
        if status:
            plans = [plan for plan in plans if plan["status"] == status]
        return plans[-1] if plans else None

    def latest_pending(self, case_id: str) -> dict | None:
        rows = [
            row for row in self.factory["pending_numbers"].values()
            if row["case_id"] == case_id
        ]
        return rows[-1] if rows else None

    # -- reads --------------------------------------------------------------

    def factory_view(self) -> dict:
        today = self.clock.now().date()
        horizon = today + timedelta(days=7)
        plans = list(self.factory["plans"].values())
        actions = list(self.factory["actions"].values())
        machine_rows = [self._machine_row(machine) for machine in self.factory["machines"].values()]
        longest = max((row["hours"] for row in machine_rows), default=0)
        for row in machine_rows:
            row["bar_pct"] = 0 if longest <= 0 else round(row["hours"] / longest * 100)
        machine_rows.sort(key=lambda row: int(row["id"][1:]))

        orders = []
        attention = []
        mix = {"CONFIRMED": 0, "CONSISTENT": 0, "CONFLICT": 0, "UNKNOWN": 0, "NOT_CHECKED": 0}
        for order in self.factory["orders"].values():
            case = self.factory["cases"][order["case_id"]]
            product = self.factory["products"][order["product_id"]]["name"]
            reported = sum(
                claim["qty"] for claim in self.factory["claims"].values()
                if claim["order_id"] == order["id"] and claim["status"] == "final"
            )
            grade = (case.get("last_grade") or {}).get("grade")
            mix[grade if grade in mix else "NOT_CHECKED"] += 1
            workflow = _workflow(case, plans, actions)
            row = {
                "id": order["id"],
                "case_id": order["case_id"],
                "customer": order["customer"],
                "product": product,
                "qty_due": order["qty_due"],
                "due_at": order["due_at"],
                "due_label": _due_label(order["due_at"]),
                "status": order["status"],
                "grade": grade,
                "reported": reported,
                "workflow": workflow,
                "reason": _attention_reason(order, case, product, reported, plans),
            }
            orders.append(row)
            due = date_of(order["due_at"])
            cleared = grade in {"CONFIRMED", "CONSISTENT"}
            if order["status"] == "open" and due <= horizon and not cleared:
                attention.append(row)
        orders.sort(key=lambda row: (row["due_at"], row["case_id"]))
        attention.sort(key=lambda row: (row["due_at"], row["case_id"]))
        open_orders = [row for row in orders if row["status"] == "open"]
        return {
            "plant": "Sharma Polymers",
            "plant_line": f"Plant 1 · {len(machine_rows)} machines",
            "machines": machine_rows,
            "machine_count": len(machine_rows),
            "running": sum(1 for row in machine_rows if row["status"] == "running"),
            "orders": orders,
            "open_orders": len(open_orders),
            "customers": len({row["customer"] for row in open_orders}),
            "attention": attention,
            "attention_count": len(attention),
            "awaiting_approval": sum(1 for plan in plans if plan["status"] == "readback"),
            "actions_executed": sum(1 for action in actions if action["status"] == "written"),
            "grade_mix": mix,
        }

    def _machine_row(self, machine: dict) -> dict:
        runs = [run for run in self.factory["runs"].values() if run["machine_id"] == machine["id"]]
        minutes = sum(run["minutes"] for run in runs)
        hours = round(minutes / 60, 1)
        booked = machine.get("booked_order_id")
        booked_case = self.factory["orders"][booked]["case_id"] if booked else None
        return {
            "id": machine["id"],
            "name": machine["name"],
            "status": machine["status"],
            "booked_order_id": booked,
            "booked_case": booked_case,
            "hours": hours,
            "note": _machine_note(machine, runs, self.factory),
        }

    def find_orders(self, customer: str) -> dict:
        with self._call() as events:
            needle = _norm(customer)
            found = []
            for order in self.factory["orders"].values():
                if order["status"] != "open":
                    continue
                name = _norm(order["customer"])
                if needle and name and (needle in name or name in needle):
                    product = self.factory["products"][order["product_id"]]["name"]
                    found.append({**order, "product": product})
            self._event("", "tool_start", "owner", "find_orders", {"customer": customer}, {"count": len(found)})
            return self._ok(events, orders=found, ambiguous=len(found) > 1)

    def get_case(self, order_id: str) -> dict:
        with self._call() as events:
            order = self.factory["orders"][order_id]
            case = self._case(order["case_id"])
            self._event(case["id"], "tool_start", "owner", "get_case", {"order_id": order_id}, {"case_id": case["id"]})
            return self._ok(events, case=case, order=order)

    def get_evidence(self, case_id: str) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            order_id = case["order_id"]
            runs = [run for run in self.factory["runs"].values() if run["order_id"] == order_id]
            material = [row for row in self.factory["material"].values() if row["order_id"] == order_id]
            claims, _ = self._final_claims(order_id)
            self._event(case_id, "tool_start", "owner", "get_evidence", {"case_id": case_id}, {"runs": len(runs)})
            return self._ok(
                events,
                runs=runs,
                material=material,
                claims=claims,
                availability=[row for row in self.factory["availability"] if row["order_id"] == order_id],
                focus_machine=self._focus_machine(order_id),
            )

    def verify(self, case_id: str) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            order = self._order(case)
            product = self._product(order)
            claims, estimate = self._final_claims(order["id"])
            result = cap_grade(verify(
                claims,
                self._runs(order["id"]),
                self._material_kg(order["id"]),
                product,
                counted=self._counted(order["id"]),
            ), estimate)
            copy = grade_copy(result)
            rows = self._evidence_rows(order["id"], result)
            payload = {**result, **copy, "evidence": rows, "order_id": order["id"]}
            case["last_grade"] = payload
            self._event(case_id, "tool_start", "owner", "verify", {"case_id": case_id}, {"grade": result["grade"]})
            self._event(case_id, "evidence", "owner", "verify", {}, {"rows": rows})
            self._event(case_id, "grade", "owner", "verify", {}, payload)
            self._event(case_id, "transcript", "agent", "verify", {}, {"text": copy["speech"], "role": "agent", "source": "engine"})
            return self._ok(events, **payload)

    def _evidence_rows(self, order_id: str, result: dict) -> list[dict]:
        claims, _ = self._final_claims(order_id)
        by_machine = {row["machine"]: row for row in result["per_machine"]}
        rows = []
        seen = set()
        runs = sorted(
            (run for run in self.factory["runs"].values() if run["order_id"] == order_id),
            key=lambda run: run["machine_id"],
        )
        for run in runs:
            machine = run["machine_id"]
            if machine in seen:
                continue
            seen.add(machine)
            graded = by_machine.get(machine)
            claimed = claims.get(machine)
            if claimed is None or graded is None or graded.get("limit") is None and graded.get("supported") is None:
                rows.append({
                    "evidence": f"Machine {machine[1:]}",
                    "source": "Machine log",
                    "machine": machine,
                    "source_key": machine,
                    "reported": None,
                    "limit": None,
                    "detail": f"{_hours_label(run['minutes'])} run · no claim yet",
                    "result": "Not reported yet",
                    "grade": None,
                })
                continue
            rows.append(_machine_row(machine, graded, run["minutes"]))
        check = result.get("material_check")
        if check:
            if check["over"]:
                material_result = f"Conflict · {check['over']:,} over"
                material_grade = "CONFLICT"
            else:
                material_result = "Within the material limit"
                material_grade = "CONSISTENT"
            issued = self._material_kg(order_id)
            rows.append({
                "evidence": "Material",
                "source": "Store issue",
                "machine": None,
                "source_key": "material",
                "reported": check["claimed_total"],
                "limit": check["limit"],
                "detail": f"{issued:g} kg issued · {check['claimed_total']:,} claimed · limit {check['limit']:,}",
                "result": material_result,
                "grade": material_grade,
            })
        elif "material" in result["missing"]:
            rows.append({
                "evidence": "Material",
                "source": "Store issue",
                "machine": None,
                "source_key": "material",
                "reported": None,
                "limit": None,
                "detail": "No issue recorded",
                "result": "Not reported yet",
                "grade": "UNKNOWN",
            })
        return rows

    # -- numbers ------------------------------------------------------------

    def note_transcript(self, case_id: str, role: str, text: str) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            case[f"last_{role}_transcript"] = text
            self._event(case_id, "transcript", role, "transcript", {}, {"text": text, "role": role, "source": "user"})
            return self._ok(events)

    def capture_number(
        self,
        case_id: str,
        value: int | None,
        unit: str,
        about: str | None,
        role: str,
        transcript: str = "",
    ) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            order = self._order(case)
            heard = parse_utterance(transcript) if transcript else None
            discarded = heard["discarded"] if heard else None
            if value is None and heard:
                value = heard["value"]
                unit = heard["unit"] if unit in {"", "auto"} else unit
                about = about or heard["machine"]
            if value is None:
                return self._no(case_id, role, "unparsed", "Kaunsa number? Dobara boliye.", case_id)
            unit = unit or "pcs"
            machine = about or case.get("focus_machine")
            if unit == "pcs" and machine not in self.factory["machines"]:
                return self._no(case_id, role, "which_machine", "Kaunsi machine?", case_id)

            estimate = False
            stored = int(value)
            text = readback(stored, "pcs" if unit != "kg" else "kg")
            status = "pending"
            code = None
            if unit == "kg":
                pieces = material_limit(float(value), self._product(order))
                estimate = True
                stored = pieces
                machine = machine if machine in self.factory["machines"] else "M3"
                text = (
                    f"{readback(int(value), 'kg')[:-1]} "
                    f"Yeh lagbhag {pieces:,} pieces banta hai. Main isi estimate ko use karun?"
                )
            else:
                run = self._runs(order["id"]).get(machine)
                if run is not None and stored > machine_limit(run):
                    status = "reask"
                    code = "plausibility"
                    limit = machine_limit(run)
                    text = (
                        f"{stored:,} {machine} ki limit {limit:,} se bahar hai. "
                        "Dobara check karke boliye."
                    )
            if heard and heard["value"] is not None and unit != "kg" and heard["value"] != int(value):
                status = "reask"
                code = "transcript"
                text = "Jo tool ne bheja aur jo awaaz mein aaya, woh alag hain. Dobara boliye."

            self.factory["seq"]["pending"] += 1
            pending_id = f"PN-{self.factory['seq']['pending']:04d}"
            pending = {
                "id": pending_id,
                "case_id": case_id,
                "actor": role,
                "value": stored,
                "heard_value": int(value),
                "unit": "pcs",
                "input_unit": unit,
                "machine": machine,
                "estimate": estimate,
                "discarded": discarded,
                "readback_text": text,
                "status": status,
                "created_at": self._iso(),
                "expires_at": stamp(self.clock.now() + timedelta(seconds=PLAN_EXPIRY_S)),
            }
            self.factory["pending_numbers"][pending_id] = pending
            case["awaiting"] = "number" if status == "pending" else None
            self._event(case_id, "tool_start", role, "capture_number", {"value": value, "unit": unit, "about": machine}, {"status": status})
            self._event(case_id, "readback", role, "capture_number", {}, pending)
            self._event(case_id, "transcript", "agent", "capture_number", {}, {"text": text, "role": "agent", "source": "engine"})
            if status == "reask":
                return self._no(case_id, role, code or "reask", text, pending_id, pending=pending)
            return self._ok(events, pending=pending)

    def confirm_number(self, case_id: str, pending_id: str, role: str, via: str = "voice") -> dict:
        with self._call() as events:
            case = self._case(case_id)
            pending = self.factory["pending_numbers"].get(pending_id)
            if pending is None or pending["case_id"] != case_id:
                return self._no(case_id, role, "pending", "Koi pending number nahi.", case_id)
            if pending["status"] != "pending":
                return self._no(case_id, role, pending["status"], "Yeh number confirm nahi ho sakta.", pending_id)
            if not check_plan_expiry(parse_stamp(pending["created_at"]), self.clock.now(), PLAN_EXPIRY_S):
                pending["status"] = "expired"
                return self._no(case_id, role, "expiry", "Read-back expire ho gaya. Dobara boliye.", pending_id)
            transcript = case.get(f"last_{role}_transcript") or ""
            if via == "voice" and not check_affirmation(transcript):
                return self._no(case_id, role, "affirmation", "Saaf haan chahiye. Lekin ya nahi ke saath nahi chalega.", pending_id)
            heard = parse_utterance(transcript)
            if via == "voice" and pending["input_unit"] != "kg":
                if heard["value"] is not None and heard["value"] != pending["heard_value"]:
                    return self._no(case_id, role, "transcript", "Awaaz aur number match nahi karte.", pending_id, pending=pending)
            order = self._order(case)
            applied = self._write_claims(
                order["id"], pending["machine"], pending["value"], role, pending["estimate"], case_id,
            )
            if not applied["ok"]:
                return applied
            pending["status"] = "confirmed"
            case["awaiting"] = None
            graded = self.verify(case_id)
            notice = None
            if role == "supervisor":
                notice = (
                    f"Supervisor ne {pending['machine']} pe {pending['value']:,} confirm kiya. "
                    f"{graded['data'].get('speech', '')}"
                )
                self._event(case_id, "injection", "owner", "confirm_number", {}, {"text": notice, "role": "agent", "source": "engine"})
            self._audit(role, role, "number_confirmed", pending_id)
            return self._ok(events, pending=pending, grade=graded["data"], notice=notice)

    def _write_claims(self, order_id: str, machine: str, qty: int, role: str, estimate: bool, case_id: str) -> dict:
        current, _ = self._final_claims(order_id)
        if estimate:
            updated = {machine: qty}
        elif machine not in current and len(current) == 1:
            moved = reallocate(current, machine, qty)
            if moved is None:
                return self._no(case_id, role, "range", f"{qty:,} is total se bahar hai.", case_id)
            updated = moved
        else:
            updated = {**current, machine: qty}

        now = self.clock.now()
        for target, pieces in updated.items():
            key = f"{order_id}|{target}|day|{pieces}"
            previous = next(
                (
                    claim for claim in self.factory["claims"].values()
                    if claim["dedupe_key"] == key and claim["status"] == "final"
                ),
                None,
            )
            if previous is not None and not check_claim_dedupe(parse_stamp(previous["at"]), now, DEDUPE_WINDOW_S):
                return self._no(
                    case_id, role, "dedupe",
                    f"Yeh {pieces:,} pehle {previous['at']} par record ho chuka hai.",
                    previous["id"],
                )
            self._replace_machine_claim(order_id, target, pieces, role, estimate and target == machine, key)
        return {"ok": True}

    def _replace_machine_claim(
        self, order_id: str, machine: str, qty: int, role: str, estimate: bool, key: str,
    ) -> None:
        for claim in self.factory["claims"].values():
            if claim["order_id"] == order_id and claim["machine_id"] == machine and claim["status"] == "final":
                claim["status"] = "superseded"
        if estimate:
            for claim in self.factory["claims"].values():
                if claim["order_id"] == order_id and claim["status"] == "final":
                    claim["status"] = "superseded"
        self.factory["seq"]["claim"] += 1
        claim_id = f"C-{self.factory['seq']['claim']:04d}"
        self.factory["claims"][claim_id] = {
            "id": claim_id,
            "order_id": order_id,
            "machine_id": machine,
            "shift": "day",
            "qty": qty,
            "source": role,
            "status": "final",
            "supersedes": None,
            "estimate": estimate,
            "dedupe_key": key,
            "at": self._iso(),
        }

    # -- supervisor call ----------------------------------------------------

    def request_supervisor_call(self, case_id: str, question: str | None = None) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            if case["state"] == "ringing":
                return self._ok(events, state="ringing", question=question, attempt=self._ring_attempt(case))
            focus = self._focus_machine(case["order_id"])
            case["focus_machine"] = focus
            asked = question or (f"Machine {focus[1:]} pe kitne pieces bane?" if focus else "Run hours confirm karein?")
            case["state"] = "ringing"
            case["ring_started_at"] = self._iso()
            case["question"] = asked
            self._event(case_id, "call", "owner", "request_supervisor_call", {"question": asked}, {
                "state": "ringing", "attempt": 1, "of": RING_ATTEMPTS, "focus_machine": focus,
            })
            self._event(case_id, "transcript", "agent", "request_supervisor_call", {}, {
                "text": f"Supervisor se poochta hoon. {asked}", "role": "agent", "source": "engine",
            })
            return self._ok(events, state="ringing", question=asked, attempt=1, focus_machine=focus)

    def answer_call(self, case_id: str) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            if case["state"] != "ringing":
                return self._no(case_id, "supervisor", "not_ringing", "Koi call nahi aa rahi.", case_id)
            case["state"] = "in_call"
            self._event(case_id, "call", "supervisor", "answer_call", {}, {"state": "in_call"})
            return self._ok(events, state="in_call", question=case.get("question"))

    def poll(self, case_id: str) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            if case["state"] != "ringing" or not case.get("ring_started_at"):
                return self._ok(events, state=case["state"])
            attempt = self._ring_attempt(case)
            if attempt <= RING_ATTEMPTS and self._ring_elapsed(case) < RING_ATTEMPTS * RING_ATTEMPT_S:
                self._event(case_id, "call", "system", "poll", {}, {"state": "ringing", "attempt": attempt, "of": RING_ATTEMPTS})
                return self._ok(events, state="ringing", attempt=attempt)
            case["state"] = "supervisor_unreachable"
            proposed = self.propose_weighing(case_id)
            return self._ok(events, state="supervisor_unreachable", plan=proposed["data"].get("plan"), grade=case.get("last_grade"))

    def _ring_elapsed(self, case: dict) -> float:
        return (self.clock.now() - parse_stamp(case["ring_started_at"])).total_seconds()

    def _ring_attempt(self, case: dict) -> int:
        if not case.get("ring_started_at"):
            return 0
        return int(self._ring_elapsed(case) // RING_ATTEMPT_S) + 1

    # -- plans --------------------------------------------------------------

    def propose_actions(self, case_id: str, operator_order: list[str] | None = None) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            if case["state"] == "supervisor_unreachable":
                return self.propose_weighing(case_id)
            order = self._order(case)
            graded = case.get("last_grade") or self.verify(case_id)["data"]
            if graded["grade"] == "UNKNOWN":
                return self._no(case_id, "owner", "unknown", "Evidence ke bina plan nahi banta.", case_id)
            machine = "M3" if "M3" in self.factory["machines"] else next(iter(self.factory["machines"]))
            for row in self.factory["availability"]:
                if row["order_id"] == order["id"] and row["hours_available_before_due"] > 0:
                    machine = row["machine_id"]
                    break
            product = self._product(order)
            kg_free = float(self.factory["store"].get(order["product_id"], {}).get("kg_free", 0))
            recovery = plan_recovery(
                order["qty_due"],
                int(graded["supported"]),
                self._hours(order["id"], machine),
                self._rate(machine),
                product,
                kg_free,
                self._operators(operator_order),
                ot_cap_h=OVERTIME_CAP_H,
                bag_kg=BAG_KG,
            )
            actions = [
                {"type": "overtime", "payload": item}
                for item in recovery["overtime"]
            ]
            if recovery["bags"]:
                actions.append({
                    "type": "purchase_request",
                    "payload": {
                        "kg": recovery["material_short_kg"],
                        "bags": recovery["bags"],
                        "bag_kg": recovery["bag_kg"],
                    },
                })
            plan = self._open_plan(case, actions, recovery=recovery)
            copy = plan_copy(order, recovery, plan["id"])
            plan["readback"] = copy["speech"]
            plan["verdict"] = copy["verdict"]
            self._event(case_id, "readback", "owner", "propose_actions", {}, {
                "plan_id": plan["id"], "hash": plan["hash"], "text": copy["speech"], "expires_at": plan["expires_at"],
            })
            self._event(case_id, "plan", "owner", "propose_actions", {}, plan)
            self._event(case_id, "transcript", "agent", "propose_actions", {}, {"text": copy["speech"], "role": "agent", "source": "engine"})
            return self._ok(events, plan=plan, recovery=recovery, verdict=copy["verdict"])

    def propose_weighing(self, case_id: str) -> dict:
        with self._call() as events:
            case = self._case(case_id)
            order = self._order(case)
            actions = [{
                "type": "weighing_task",
                "payload": {"order_id": order["id"], "reason": "supervisor_unreachable"},
            }]
            plan = self._open_plan(case, actions, recovery=None)
            copy = weighing_copy(plan["id"])
            plan["readback"] = copy["speech"]
            plan["verdict"] = copy["verdict"]
            self._event(case_id, "plan", "owner", "propose_weighing", {}, plan)
            self._event(case_id, "transcript", "agent", "propose_weighing", {}, {"text": copy["speech"], "role": "agent", "source": "engine"})
            return self._ok(events, plan=plan, verdict=copy["verdict"])

    def recovery_preview(self, case_id: str) -> dict | None:
        """Same arithmetic as a plan, without writing one."""
        case = self.factory["cases"].get(case_id)
        graded = (case or {}).get("last_grade") or {}
        if graded.get("grade") in {None, "UNKNOWN"} or graded.get("supported") is None:
            return None
        order = self.factory["orders"][case["order_id"]]
        machine = "M3" if "M3" in self.factory["machines"] else next(iter(self.factory["machines"]))
        for row in self.factory["availability"]:
            if row["order_id"] == order["id"] and row["hours_available_before_due"] > 0:
                machine = row["machine_id"]
                break
        product = self._product(order)
        kg_free = float(self.factory["store"].get(order["product_id"], {}).get("kg_free", 0))
        hours = self._hours(order["id"], machine)
        recovery = plan_recovery(
            order["qty_due"],
            int(graded["supported"]),
            hours,
            self._rate(machine),
            product,
            kg_free,
            self._operators(None),
            ot_cap_h=OVERTIME_CAP_H,
            bag_kg=BAG_KG,
        )
        recovery["hours"] = hours
        recovery["material_free_kg"] = kg_free
        recovery["supported"] = int(graded["supported"])
        recovery["unsupported"] = int(graded["unsupported"])
        return recovery

    def source_records(self, order_id: str) -> list[dict]:
        records = []
        runs = sorted(
            (run for run in self.factory["runs"].values() if run["order_id"] == order_id),
            key=lambda run: (run["machine_id"], run["id"]),
        )
        for run in runs:
            records.append({
                "key": run["machine_id"],
                "title": f"Run log · Machine {run['machine_id'][1:]}",
                "lines": [
                    f"Run {run['id']}",
                    f"{_hours_label(int(run['minutes']))} · shift {run.get('shift') or '—'}",
                    f"{run.get('start') or '—'} → {run.get('end') or '—'}",
                ],
            })
        issues = sorted(
            (row for row in self.factory["material"].values() if row["order_id"] == order_id),
            key=lambda row: row["id"],
        )
        for issue in issues:
            records.append({
                "key": "material",
                "title": f"Issue slip · {issue.get('batch') or issue['id']}",
                "lines": [
                    f"Slip {issue['id']}",
                    f"{issue['kg_issued']:g} kg issued",
                    f"Batch {issue.get('batch') or '—'}",
                ],
            })
        return records

    def _open_plan(self, case: dict, actions: list[dict], recovery: dict | None) -> dict:
        for plan in self._plans_for(case["id"]):
            if plan["status"] == "readback":
                plan["status"] = "superseded"
        self.factory["seq"]["plan"] += 1
        version = sum(1 for plan in self._plans_for(case["id"])) + 1
        number = case["id"].split("-")[-1]
        plan_id = f"PLN-{number}-v{version}"
        now = self.clock.now()
        plan = {
            "id": plan_id,
            "case_id": case["id"],
            "actions": actions,
            "hash": canonical_hash(actions),
            "readback_at": stamp(now),
            "expires_at": stamp(now + timedelta(seconds=PLAN_EXPIRY_S)),
            "status": "readback",
            "recovery": recovery,
            "readback": "",
            "verdict": "",
        }
        self.factory["plans"][plan_id] = plan
        case["awaiting"] = "plan"
        return plan

    def confirm_actions(self, case_id: str, plan_id: str, plan_hash: str, role: str, via: str = "voice") -> dict:
        with self._call() as events:
            if not check_role(role, "approve"):
                return self._no(case_id, role, "role", "Sirf owner approve kar sakta hai.", plan_id)
            plan = self.factory["plans"].get(plan_id)
            if plan is None or plan["case_id"] != case_id:
                return self._no(case_id, role, "plan", "Yeh plan nahi mila.", plan_id)
            if plan["status"] != "readback":
                return self._no(case_id, role, "plan_state", f"Plan {plan['status']} hai, execute nahi hoga.", plan_id)
            if not check_plan_hash(plan_hash, plan["hash"]):
                return self._no(case_id, role, "hash", "Hash read-back se match nahi karta.", plan_id)
            if not check_plan_expiry(parse_stamp(plan["readback_at"]), self.clock.now(), PLAN_EXPIRY_S):
                plan["status"] = "expired"
                return self._no(case_id, role, "expiry", "Plan expire ho gaya. Dobara padhiye.", plan_id)
            case = self._case(case_id)
            if via == "voice" and not check_affirmation(case.get("last_owner_transcript") or ""):
                return self._no(case_id, role, "affirmation", "Saaf haan chahiye. Lekin ya nahi ke saath nahi chalega.", plan_id)
            if not self._policy_allows(case, plan):
                return self._no(case_id, role, "policy", "Overtime cap se bahar hai. Exception log karein.", plan_id)
            written = []
            for index, action in enumerate(plan["actions"], start=1):
                key = f"{plan_id}/{index}"
                if not check_action_key(any(row["idempotency_key"] == key for row in self.factory["actions"].values())):
                    return self._no(case_id, role, "dedupe", f"{key} pehle likha ja chuka hai.", key)
                self.factory["seq"]["action"] += 1
                action_id = f"ACT-{self.factory['seq']['action']:04d}"
                row = {
                    "id": action_id,
                    "plan_id": plan_id,
                    "type": action["type"],
                    "payload": action["payload"],
                    "status": "written",
                    "idempotency_key": key,
                    "created_at": self._iso(),
                    "undo_until": stamp(self.clock.now() + timedelta(seconds=UNDO_WINDOW_S)),
                }
                self.factory["actions"][action_id] = row
                written.append(row)
            plan["status"] = "executed"
            case["awaiting"] = None
            self._audit(role, role, "approved", plan_id)
            self._event(case_id, "action", role, "confirm_actions", {"plan_id": plan_id, "via": via}, {"actions": written})
            names = ", ".join(action["type"] for action in written)
            self._event(case_id, "transcript", "agent", "confirm_actions", {}, {
                "text": f"Likh diya: {names}. Paanch minute tak undo ho sakta hai.",
                "role": "agent", "source": "engine",
            })
            return self._ok(events, actions=written, plan=plan)

    def _policy_allows(self, case: dict, plan: dict) -> bool:
        for action in plan["actions"]:
            if action["type"] != "overtime":
                continue
            hours = int(action["payload"]["hours"])
            name = action["payload"]["operator"]
            operator = next(item for item in self.factory["operators"].values() if item["name"] == name)
            remaining = int(operator["ot_cap_h"]) - int(operator["ot_hours_today"])
            if not check_policy_overtime(hours, remaining, bool(case.get("exception"))):
                return False
        return True

    def log_exception(self, case_id: str, note: str, role: str) -> dict:
        with self._call() as events:
            if not check_role(role, "exception"):
                return self._no(case_id, role, "role", "Sirf owner exception de sakta hai.", case_id)
            case = self._case(case_id)
            case["exception"] = {"note": note, "at": self._iso()}
            self._audit(role, role, "exception", case_id)
            return self._ok(events, exception=case["exception"])

    def undo_actions(self, case_id: str, plan_id: str, role: str) -> dict:
        with self._call() as events:
            if not check_role(role, "undo"):
                return self._no(case_id, role, "role", "Sirf owner undo kar sakta hai.", plan_id)
            rows = [row for row in self.factory["actions"].values() if row["plan_id"] == plan_id and row["status"] == "written"]
            if not rows:
                return self._no(case_id, role, "undo", "Undo karne ko kuch nahi.", plan_id)
            opened = min(parse_stamp(row["created_at"]) for row in rows)
            if not check_undo_window(opened, self.clock.now(), UNDO_WINDOW_S):
                self._case(case_id)["manual_fix"] = True
                self._audit(role, role, "undo_flagged", plan_id)
                return self._no(case_id, role, "undo_window", "Paanch minute nikal gaye. Manual fix ke liye flag kar diya.", plan_id)
            for row in rows:
                row["status"] = "reversed"
            plan = self.factory["plans"].get(plan_id)
            if plan:
                plan["status"] = "undone"
            self._audit(role, role, "undone", plan_id)
            self._event(case_id, "undo", role, "undo_actions", {"plan_id": plan_id}, {"reversed": [row["id"] for row in rows]})
            return self._ok(events, reversed=rows)

    def mark_complete(self, case_id: str, role: str) -> dict:
        with self._call() as events:
            if not check_role(role, "mark_complete"):
                return self._no(case_id, role, "role", "Sirf owner complete mark kar sakta hai.", case_id)
            case = self._case(case_id)
            graded = case.get("last_grade") or self.verify(case_id)["data"]
            if not check_policy_complete(int(graded["unsupported"])):
                offer = int(graded["supported"])
                return self._no(
                    case_id, role, "policy",
                    f"Abhi {graded['unsupported']:,} unsupported hain, isliye complete nahi ho sakta. "
                    f"{offer:,} ka partial dispatch ho sakta hai.",
                    case_id,
                    offer_qty=offer,
                )
            return self._write_simple(events, case, "mark_complete", {"order_id": case["order_id"]}, role)

    def partial_dispatch(self, case_id: str, qty: int, role: str, via: str = "voice") -> dict:
        with self._call() as events:
            if not check_role(role, "partial_dispatch"):
                return self._no(case_id, role, "role", "Sirf owner dispatch kar sakta hai.", case_id)
            case = self._case(case_id)
            if via == "voice" and not check_affirmation(case.get("last_owner_transcript") or ""):
                return self._no(case_id, role, "affirmation", "Saaf haan chahiye.", case_id)
            graded = case.get("last_grade") or self.verify(case_id)["data"]
            supported = int(graded["supported"])
            if qty <= 0 or qty > supported:
                return self._no(
                    case_id, role, "policy",
                    f"Dispatch {supported:,} supported pieces se zyada nahi ho sakta.",
                    case_id,
                )
            return self._write_simple(events, case, "partial_dispatch", {"order_id": case["order_id"], "qty": qty}, role)

    def _write_simple(self, events: list[dict], case: dict, kind: str, payload: dict, role: str) -> dict:
        plan = self._open_plan(case, [{"type": kind, "payload": payload}], recovery=None)
        # A direct owner order is itself the affirmation; the plan is the audit wrapper.
        plan["status"] = "executed"
        case["awaiting"] = None
        key = f"{plan['id']}/1"
        self.factory["seq"]["action"] += 1
        action_id = f"ACT-{self.factory['seq']['action']:04d}"
        row = {
            "id": action_id,
            "plan_id": plan["id"],
            "type": kind,
            "payload": payload,
            "status": "written",
            "idempotency_key": key,
            "created_at": self._iso(),
            "undo_until": stamp(self.clock.now() + timedelta(seconds=UNDO_WINDOW_S)),
        }
        self.factory["actions"][action_id] = row
        if kind == "mark_complete":
            self._order(case)["status"] = "complete"
        self._audit(role, role, kind, row["id"])
        self._event(case["id"], "action", role, kind, payload, {"actions": [row]})
        return self._ok(events, actions=[row], plan=plan)

    def record_latency(self, case_id: str, ms: int) -> dict:
        with self._call() as events:
            self._event(case_id, "latency", "owner", "latency", {}, {"ms": int(ms)})
            return self._ok(events, ms=int(ms))

    def note_usage(self, case_id: str, tokens_in: int | None, tokens_out: int | None) -> None:
        """Write token counts onto the latest event for this case when the live API sends them."""
        for event in reversed(self.factory["events"]):
            if event["case_id"] != case_id:
                continue
            event["tokens_in"] = tokens_in
            event["tokens_out"] = tokens_out
            return


def _norm(name: str) -> str:
    return " ".join(name.lower().replace("ji", "").split())


def _hours_label(minutes: int) -> str:
    hours = minutes / 60
    if hours == int(hours):
        return f"{int(hours)} h"
    return f"{hours:g} h"


def _machine_row(machine: str, graded: dict, minutes: int) -> dict:
    if graded["unsupported"]:
        text = f"Conflict · {graded['unsupported']:,} unsupported"
        grade = "CONFLICT"
    elif graded["near_limit"]:
        text = f"Consistent · {graded['near_pct']}% of limit"
        grade = "CONSISTENT"
    else:
        text = "Consistent"
        grade = "CONSISTENT"
    return {
        "evidence": f"Machine {machine[1:]}",
        "source": "Machine log",
        "machine": machine,
        "source_key": machine,
        "reported": graded["claimed"],
        "limit": graded["limit"],
        "detail": (
            f"{graded['claimed']:,} claimed · limit {graded['limit']:,} · {_hours_label(minutes)}"
        ),
        "result": text,
        "grade": grade,
    }


def _due_label(value: str) -> str:
    due = date_of(value)
    return f"{due.strftime('%a')} {due.day} {due.strftime('%b')}"


def _workflow(case: dict, plans: list[dict], actions: list[dict]) -> str:
    ids = {plan["id"] for plan in plans if plan["case_id"] == case["id"]}
    case_actions = [action for action in actions if action["plan_id"] in ids]
    if any(action["status"] == "written" for action in case_actions):
        return "Actions executed"
    if any(action["status"] == "reversed" for action in case_actions):
        return "Actions reversed"
    if any(plan["status"] == "readback" and plan["case_id"] == case["id"] for plan in plans):
        return "Awaiting approval"
    if case.get("state") in {"ringing", "in_call"}:
        return "Verifying"
    grade = (case.get("last_grade") or {}).get("grade")
    if grade == "CONFLICT":
        return "Needs action"
    if grade == "UNKNOWN":
        return "Awaiting evidence"
    if grade == "CONFIRMED":
        return "Ready to dispatch"
    if grade == "CONSISTENT":
        return "Within limits"
    return "Ready to check"


def _attention_reason(order: dict, case: dict, product: str, reported: int, plans: list[dict]) -> str:
    waiting = [plan for plan in plans if plan["case_id"] == case["id"] and plan["status"] == "readback"]
    if waiting:
        return f"Recovery plan {waiting[-1]['id']} is waiting for your yes."
    graded = case.get("last_grade") or {}
    grade = graded.get("grade")
    if grade == "CONFLICT" and graded.get("unsupported"):
        return f"{int(graded['unsupported']):,} pieces are unsupported. The register does not match the machines."
    if grade == "CONFLICT":
        return graded.get("verdict") or "The register does not match the evidence."
    if grade == "UNKNOWN":
        return "Evidence is missing. This stays Unknown until it is supplied."
    if grade == "CONFIRMED":
        return "Counted, and inside both limits."
    if grade == "CONSISTENT":
        return "Inside the limits. A count would move this to Confirmed."
    due = _due_label(order["due_at"])
    base = f"{order['qty_due']:,} {product} due {due}."
    if reported:
        return f"{base} Register shows {reported:,}. Not checked yet."
    return f"{base} Not checked yet."


def _machine_note(machine: dict, runs: list[dict], factory: dict) -> str:
    parts = []
    seen: dict[str, int] = {}
    for run in runs:
        seen[run["order_id"]] = seen.get(run["order_id"], 0) + run["minutes"]
    for order_id, minutes in seen.items():
        case_id = factory["orders"][order_id]["case_id"]
        parts.append(f"{minutes / 60:g} h on {case_id}")
    booked = machine.get("booked_order_id")
    if booked:
        case_id = factory["orders"][booked]["case_id"]
        ran = " · ".join(parts)
        return f"{ran} · booked for {case_id}" if ran else f"Booked for {case_id}"
    if parts:
        free = next(
            (row["hours_available_before_due"] for row in factory["availability"] if row["machine_id"] == machine["id"]),
            None,
        )
        note = " · ".join(parts)
        if free:
            note += f" · {free:g} h free before due"
        return note
    return "Idle"


def date_of(value: str):
    from datetime import date
    return date.fromisoformat(value)
