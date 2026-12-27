from __future__ import annotations
from .audit import log_audit
from .errors import ConflictError, NotFoundError, ValidationError
from .validation import (VEHICLE_STATUSES, VEHICLE_TYPES, normalise_registration,
    require_text, validate_choice, validate_date, validate_non_negative, validate_year)

class VehicleService:
    def __init__(self, db): self.db = db
    def create(self, registration, make, model, year, vehicle_type="ute",
               odometer_km=0, rego_expiry="2099-01-01", insurance_expiry="2099-01-01",
               depot="Main Depot", status="active"):
        rego = normalise_registration(registration)
        if self.get_by_registration(rego, raise_missing=False):
            raise ConflictError(f"registration {rego} already exists")
        values = (rego, require_text(make,"make"), require_text(model,"model"), validate_year(year),
            validate_choice(vehicle_type, VEHICLE_TYPES, "vehicle_type"),
            validate_choice(status, VEHICLE_STATUSES, "status"),
            validate_non_negative(odometer_km,"odometer_km"),
            validate_date(rego_expiry,"rego_expiry").isoformat(),
            validate_date(insurance_expiry,"insurance_expiry").isoformat(),
            require_text(depot,"depot"))
        cur = self.db.execute("""INSERT INTO vehicles(registration,make,model,year,vehicle_type,status,
            odometer_km,rego_expiry,insurance_expiry,depot) VALUES(?,?,?,?,?,?,?,?,?,?)""", values)
        vehicle = self.get(cur.lastrowid)
        log_audit(self.db,"vehicle",vehicle["id"],"created",rego)
        return vehicle
    def get(self, vehicle_id):
        row = self.db.query_one("SELECT * FROM vehicles WHERE id=?", (int(vehicle_id),))
        if not row: raise NotFoundError(f"vehicle {vehicle_id} not found")
        return row
    def get_by_registration(self, registration, raise_missing=True):
        row = self.db.query_one("SELECT * FROM vehicles WHERE registration=?",
                                (normalise_registration(registration),))
        if not row and raise_missing: raise NotFoundError(f"vehicle {registration} not found")
        return row
    def list(self, status=None, depot=None):
        sql, params = "SELECT * FROM vehicles WHERE 1=1", []
        if status:
            sql += " AND status=?"; params.append(validate_choice(status, VEHICLE_STATUSES, "status"))
        if depot:
            sql += " AND depot=?"; params.append(depot)
        return self.db.query(sql + " ORDER BY registration", params)
    def search(self, term):
        like = f"%{require_text(term,'term')}%"
        return self.db.query("""SELECT * FROM vehicles WHERE registration LIKE ? OR make LIKE ?
            OR model LIKE ? OR depot LIKE ? ORDER BY registration""", (like,like,like,like))
    def update_odometer(self, vehicle_id, odometer_km):
        vehicle = self.get(vehicle_id)
        odometer_km = validate_non_negative(odometer_km,"odometer_km")
        if odometer_km < vehicle["odometer_km"]:
            raise ValidationError("odometer cannot go backwards")
        self.db.execute("UPDATE vehicles SET odometer_km=? WHERE id=?", (odometer_km, vehicle_id))
        log_audit(self.db,"vehicle",vehicle_id,"odometer_updated",odometer_km)
        return self.get(vehicle_id)
    def set_status(self, vehicle_id, status):
        self.get(vehicle_id)
        status = validate_choice(status, VEHICLE_STATUSES, "status")
        self.db.execute("UPDATE vehicles SET status=? WHERE id=?", (status, vehicle_id))
        log_audit(self.db,"vehicle",vehicle_id,"status_changed",status)
        return self.get(vehicle_id)
    def retire(self, vehicle_id): return self.set_status(vehicle_id, "retired")
