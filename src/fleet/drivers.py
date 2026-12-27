from __future__ import annotations
from .audit import log_audit
from .errors import ConflictError, NotFoundError
from .utils import days_remaining, parse_date
from .validation import LICENCE_CLASSES, require_text, validate_date

class DriverService:
    def __init__(self, db): self.db = db
    def create(self, full_name, licence_number, licence_class="C", licence_expiry="2099-01-01"):
        licence_number = require_text(licence_number,"licence_number",50).upper()
        licence_class = require_text(licence_class,"licence_class",10).upper()
        if licence_class not in LICENCE_CLASSES:
            raise ValueError(f"licence_class must be one of {sorted(LICENCE_CLASSES)}")
        if self.db.query_one("SELECT id FROM drivers WHERE licence_number=?", (licence_number,)):
            raise ConflictError("licence_number already exists")
        cur = self.db.execute("""INSERT INTO drivers(full_name,licence_number,licence_class,licence_expiry)
            VALUES(?,?,?,?)""", (require_text(full_name,"full_name"), licence_number, licence_class,
            validate_date(licence_expiry,"licence_expiry").isoformat()))
        driver = self.get(cur.lastrowid)
        log_audit(self.db,"driver",driver["id"],"created",driver["full_name"])
        return driver
    def get(self, driver_id):
        row = self.db.query_one("SELECT * FROM drivers WHERE id=?", (int(driver_id),))
        if not row: raise NotFoundError(f"driver {driver_id} not found")
        return row
    def list(self): return self.db.query("SELECT * FROM drivers ORDER BY full_name")
    def licence_status(self, driver, today=None, warn_days=30):
        if isinstance(driver, int): driver = self.get(driver)
        remaining = days_remaining(driver["licence_expiry"], today)
        status = "expired" if remaining < 0 else "expiring_soon" if remaining <= warn_days else "valid"
        return {"driver_id": driver["id"], "full_name": driver["full_name"],
                "licence_expiry": driver["licence_expiry"], "days_remaining": remaining, "status": status}
    def expiring(self, today=None, within_days=30):
        return [s for s in (self.licence_status(d, today, within_days) for d in self.list())
                if s["days_remaining"] <= within_days]
    def can_drive(self, driver_id, today=None):
        return self.licence_status(driver_id, today)["status"] != "expired"
