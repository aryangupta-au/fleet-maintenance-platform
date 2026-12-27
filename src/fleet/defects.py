from __future__ import annotations
from .audit import log_audit
from .errors import NotFoundError, ValidationError
from .validation import SEVERITIES, require_text, validate_choice, validate_date
from .vehicles import VehicleService

class DefectService:
    def __init__(self, db): self.db = db; self.vehicles = VehicleService(db)
    def report(self, vehicle_id, reported_by, severity, description, reported_date):
        self.vehicles.get(vehicle_id)
        cur = self.db.execute("""INSERT INTO defects(vehicle_id,reported_by,severity,description,reported_date)
            VALUES(?,?,?,?,?)""", (vehicle_id, require_text(reported_by,"reported_by"),
            validate_choice(severity, SEVERITIES, "severity"),
            require_text(description,"description",500),
            validate_date(reported_date,"reported_date").isoformat()))
        row = self.get(cur.lastrowid)
        log_audit(self.db,"defect",row["id"],"reported",severity)
        return row
    def get(self, defect_id):
        row = self.db.query_one("SELECT * FROM defects WHERE id=?", (int(defect_id),))
        if not row: raise NotFoundError(f"defect {defect_id} not found")
        return row
    def list(self, status=None, vehicle_id=None, severity=None):
        sql, params = "SELECT * FROM defects WHERE 1=1", []
        for col, val in (("status",status),("vehicle_id",vehicle_id),("severity",severity)):
            if val is not None: sql += f" AND {col}=?"; params.append(val)
        return self.db.query(sql + " ORDER BY reported_date, id", params)
    def resolve(self, defect_id, resolved_date):
        row = self.get(defect_id)
        if row["status"] == "resolved": raise ValidationError("defect already resolved")
        self.db.execute("UPDATE defects SET status='resolved',resolved_date=? WHERE id=?",
                        (validate_date(resolved_date,"resolved_date").isoformat(), defect_id))
        log_audit(self.db,"defect",defect_id,"resolved",resolved_date)
        return self.get(defect_id)
    def open_critical(self, vehicle_id=None):
        return self.list(status="open", vehicle_id=vehicle_id, severity="critical")
    def is_roadworthy(self, vehicle_id):
        """Critical open defects mean the vehicle should not be dispatched (portfolio rule)."""
        self.vehicles.get(vehicle_id)
        return len(self.open_critical(vehicle_id)) == 0
