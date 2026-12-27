from __future__ import annotations
from .audit import log_audit
from .errors import NotFoundError
from .utils import add_days, days_remaining, parse_date
from .validation import require_text, validate_date, validate_non_negative, validate_positive
from .vehicles import VehicleService

class MaintenanceService:
    def __init__(self, db): self.db = db; self.vehicles = VehicleService(db)
    def schedule(self, vehicle_id, service_type, interval_km, interval_days, last_done_km, last_done_date):
        self.vehicles.get(vehicle_id)
        interval_km = validate_positive(interval_km,"interval_km")
        interval_days = int(validate_positive(interval_days,"interval_days"))
        last_done_km = validate_non_negative(last_done_km,"last_done_km")
        last_done_date = validate_date(last_done_date,"last_done_date")
        cur = self.db.execute("""INSERT INTO maintenance_schedules(vehicle_id,service_type,interval_km,
            interval_days,last_done_km,last_done_date,next_due_km,next_due_date) VALUES(?,?,?,?,?,?,?,?)""",
            (vehicle_id, require_text(service_type,"service_type"), interval_km, interval_days,
             last_done_km, last_done_date.isoformat(), last_done_km + interval_km,
             add_days(last_done_date, interval_days).isoformat()))
        row = self.get(cur.lastrowid)
        log_audit(self.db,"maintenance",row["id"],"scheduled",service_type)
        return row
    def get(self, schedule_id):
        row = self.db.query_one("SELECT * FROM maintenance_schedules WHERE id=?", (int(schedule_id),))
        if not row: raise NotFoundError(f"maintenance schedule {schedule_id} not found")
        return row
    def list_for_vehicle(self, vehicle_id):
        return self.db.query("SELECT * FROM maintenance_schedules WHERE vehicle_id=? ORDER BY next_due_date", (vehicle_id,))
    def due_status(self, schedule, today=None, warn_km=1000, warn_days=30):
        if isinstance(schedule, int): schedule = self.get(schedule)
        vehicle = self.vehicles.get(schedule["vehicle_id"])
        km_remaining = round(schedule["next_due_km"] - vehicle["odometer_km"], 2)
        day_remaining = days_remaining(schedule["next_due_date"], today)
        if km_remaining <= 0 or day_remaining < 0: status = "overdue"
        elif km_remaining <= warn_km or day_remaining <= warn_days: status = "due_soon"
        else: status = "ok"
        return {**schedule, "registration": vehicle["registration"], "km_remaining": km_remaining,
                "days_remaining": day_remaining, "status": status}
    def list_due(self, today=None, include_ok=False):
        rows = self.db.query("SELECT * FROM maintenance_schedules ORDER BY next_due_date")
        out = [self.due_status(r, today) for r in rows]
        return out if include_ok else [r for r in out if r["status"] != "ok"]
    def complete(self, schedule_id, done_km, done_date):
        schedule = self.get(schedule_id)
        done_km = validate_non_negative(done_km,"done_km")
        done_date = validate_date(done_date,"done_date")
        self.db.execute("""UPDATE maintenance_schedules SET last_done_km=?,last_done_date=?,
            next_due_km=?,next_due_date=? WHERE id=?""",
            (done_km, done_date.isoformat(), done_km + schedule["interval_km"],
             add_days(done_date, schedule["interval_days"]).isoformat(), schedule_id))
        log_audit(self.db,"maintenance",schedule_id,"completed",done_date.isoformat())
        return self.get(schedule_id)
