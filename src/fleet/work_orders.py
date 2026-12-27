from __future__ import annotations
from .audit import log_audit
from .errors import NotFoundError, ValidationError
from .utils import parse_date, round_money
from .validation import PRIORITIES, require_text, validate_choice, validate_date, validate_non_negative
from .vehicles import VehicleService

TRANSITIONS = {"open": {"in_progress","cancelled"}, "in_progress": {"completed","cancelled"},
               "completed": set(), "cancelled": set()}

class WorkOrderService:
    def __init__(self, db): self.db = db; self.vehicles = VehicleService(db)
    @staticmethod
    def total_cost(row):
        return round_money(row["labour_hours"] * row["labour_rate"] + row["parts_cost"])
    def _decorate(self, row):
        return {**row, "total_cost": self.total_cost(row)} if row else row
    def create(self, vehicle_id, title, opened_date, priority="medium", description="",
               labour_hours=0, labour_rate=0, parts_cost=0, due_date=None):
        self.vehicles.get(vehicle_id)
        cur = self.db.execute("""INSERT INTO work_orders(vehicle_id,title,description,priority,
            labour_hours,labour_rate,parts_cost,opened_date,due_date) VALUES(?,?,?,?,?,?,?,?,?)""",
            (vehicle_id, require_text(title,"title"), description or "",
             validate_choice(priority, PRIORITIES, "priority"),
             validate_non_negative(labour_hours,"labour_hours"),
             validate_non_negative(labour_rate,"labour_rate"),
             validate_non_negative(parts_cost,"parts_cost"),
             validate_date(opened_date,"opened_date").isoformat(),
             validate_date(due_date,"due_date").isoformat() if due_date else None))
        row = self.get(cur.lastrowid)
        log_audit(self.db,"work_order",row["id"],"created",title)
        return row
    def get(self, work_order_id):
        row = self.db.query_one("SELECT * FROM work_orders WHERE id=?", (int(work_order_id),))
        if not row: raise NotFoundError(f"work order {work_order_id} not found")
        return self._decorate(row)
    def list(self, status=None, vehicle_id=None):
        sql, params = "SELECT * FROM work_orders WHERE 1=1", []
        if status: sql += " AND status=?"; params.append(status)
        if vehicle_id: sql += " AND vehicle_id=?"; params.append(vehicle_id)
        return [self._decorate(r) for r in self.db.query(sql + " ORDER BY opened_date, id", params)]
    def transition(self, work_order_id, new_status, on_date=None):
        row = self.get(work_order_id)
        if new_status not in TRANSITIONS[row["status"]]:
            raise ValidationError(f"cannot move work order from {row['status']} to {new_status}")
        completed = validate_date(on_date,"on_date").isoformat() if new_status == "completed" and on_date else row["completed_date"]
        if new_status == "completed" and not completed:
            from datetime import date; completed = date.today().isoformat()
        self.db.execute("UPDATE work_orders SET status=?,completed_date=? WHERE id=?",
                        (new_status, completed, work_order_id))
        log_audit(self.db,"work_order",work_order_id,"status_changed",new_status)
        return self.get(work_order_id)
    def start(self, wid): return self.transition(wid, "in_progress")
    def complete(self, wid, on_date=None):
        if self.get(wid)["status"] == "open": self.start(wid)
        return self.transition(wid, "completed", on_date)
    def cancel(self, wid): return self.transition(wid, "cancelled")
    def overdue(self, today=None):
        today = parse_date(today).isoformat() if today else __import__("datetime").date.today().isoformat()
        return [self._decorate(r) for r in self.db.query(
            """SELECT * FROM work_orders WHERE due_date IS NOT NULL AND due_date < ?
               AND status IN ('open','in_progress') ORDER BY due_date""", (today,))]
    def cost_for_vehicle(self, vehicle_id, include_cancelled=False):
        rows = [r for r in self.list(vehicle_id=vehicle_id) if include_cancelled or r["status"] != "cancelled"]
        return round_money(sum(r["total_cost"] for r in rows))
