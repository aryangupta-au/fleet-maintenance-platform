from __future__ import annotations
from .drivers import DriverService
from .maintenance import MaintenanceService
from .utils import days_remaining
from .vehicles import VehicleService

class ComplianceService:
    """Rego, insurance, service-due and driver licence alerts."""
    def __init__(self, db):
        self.db = db; self.vehicles = VehicleService(db)
        self.drivers = DriverService(db); self.maintenance = MaintenanceService(db)
    def alerts(self, today=None, within_days=30):
        alerts = []
        for v in self.vehicles.list():
            if v["status"] == "retired": continue
            for kind, field in (("rego","rego_expiry"),("insurance","insurance_expiry")):
                remaining = days_remaining(v[field], today)
                if remaining <= within_days:
                    alerts.append({"type": kind, "entity": "vehicle", "entity_id": v["id"],
                        "label": v["registration"], "due_date": v[field],
                        "days_remaining": remaining,
                        "severity": "critical" if remaining < 0 else "warning"})
        for item in self.maintenance.list_due(today=today):
            alerts.append({"type": "service", "entity": "vehicle", "entity_id": item["vehicle_id"],
                "label": item["registration"], "service_type": item["service_type"],
                "due_date": item["next_due_date"], "days_remaining": item["days_remaining"],
                "km_remaining": item["km_remaining"],
                "severity": "critical" if item["status"] == "overdue" else "warning"})
        for d in self.drivers.expiring(today=today, within_days=within_days):
            alerts.append({"type": "licence", "entity": "driver", "entity_id": d["driver_id"],
                "label": d["full_name"], "due_date": d["licence_expiry"],
                "days_remaining": d["days_remaining"],
                "severity": "critical" if d["status"] == "expired" else "warning"})
        return sorted(alerts, key=lambda a: (a["days_remaining"], a["type"], str(a["label"])))
    def summary(self, today=None, within_days=30):
        alerts = self.alerts(today, within_days)
        return {"total": len(alerts),
                "critical": sum(1 for a in alerts if a["severity"] == "critical"),
                "warning": sum(1 for a in alerts if a["severity"] == "warning"),
                "by_type": {t: sum(1 for a in alerts if a["type"] == t)
                            for t in sorted({a["type"] for a in alerts})}}
