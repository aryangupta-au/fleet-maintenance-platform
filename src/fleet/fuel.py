from __future__ import annotations
from .audit import log_audit
from .errors import ValidationError
from .utils import consumption_l_per_100km, cost_per_km, round_money
from .validation import validate_date, validate_non_negative, validate_positive
from .vehicles import VehicleService

class FuelService:
    def __init__(self, db): self.db = db; self.vehicles = VehicleService(db)
    def add_log(self, vehicle_id, logged_at, odometer_km, litres, price_per_litre, driver_id=None):
        vehicle = self.vehicles.get(vehicle_id)
        odometer_km = validate_non_negative(odometer_km,"odometer_km")
        litres = validate_positive(litres,"litres")
        price = validate_non_negative(price_per_litre,"price_per_litre")
        last = self.db.query_one("SELECT MAX(odometer_km) AS m FROM fuel_logs WHERE vehicle_id=?", (vehicle_id,))
        if last and last["m"] is not None and odometer_km <= last["m"]:
            raise ValidationError("fuel odometer must increase from the previous log")
        total = round_money(litres * price)
        cur = self.db.execute("""INSERT INTO fuel_logs(vehicle_id,driver_id,logged_at,odometer_km,litres,
            price_per_litre,total_cost) VALUES(?,?,?,?,?,?,?)""",
            (vehicle_id, driver_id, validate_date(logged_at,"logged_at").isoformat(),
             odometer_km, litres, price, total))
        if odometer_km > vehicle["odometer_km"]:
            self.db.execute("UPDATE vehicles SET odometer_km=? WHERE id=?", (odometer_km, vehicle_id))
        log_audit(self.db,"fuel_log",cur.lastrowid,"created",f"vehicle={vehicle_id}")
        return self.db.query_one("SELECT * FROM fuel_logs WHERE id=?", (cur.lastrowid,))
    def list_for_vehicle(self, vehicle_id):
        self.vehicles.get(vehicle_id)
        return self.db.query("SELECT * FROM fuel_logs WHERE vehicle_id=? ORDER BY odometer_km", (vehicle_id,))
    def consumption_between(self, vehicle_id):
        """Per-fill consumption: litres at a fill over distance since previous fill."""
        logs, out = self.list_for_vehicle(vehicle_id), []
        for prev, cur in zip(logs, logs[1:]):
            distance = cur["odometer_km"] - prev["odometer_km"]
            out.append({"fuel_log_id": cur["id"], "distance_km": distance,
                "litres": cur["litres"],
                "consumption_l_per_100km": consumption_l_per_100km(cur["litres"], distance),
                "cost_per_km": cost_per_km(cur["total_cost"], distance)})
        return out
    def summary(self, vehicle_id):
        logs = self.list_for_vehicle(vehicle_id)
        if not logs:
            return {"vehicle_id": vehicle_id, "fills": 0, "total_litres": 0, "total_cost": 0,
                    "distance_km": 0, "avg_consumption_l_per_100km": None, "cost_per_km": None}
        distance = logs[-1]["odometer_km"] - logs[0]["odometer_km"]
        # First fill establishes the baseline, so exclude it from consumption.
        litres_after_first = sum(l["litres"] for l in logs[1:])
        cost_after_first = sum(l["total_cost"] for l in logs[1:])
        return {"vehicle_id": vehicle_id, "fills": len(logs),
            "total_litres": round(sum(l["litres"] for l in logs), 2),
            "total_cost": round_money(sum(l["total_cost"] for l in logs)),
            "distance_km": distance,
            "avg_consumption_l_per_100km": consumption_l_per_100km(litres_after_first, distance) if distance > 0 else None,
            "cost_per_km": cost_per_km(cost_after_first, distance) if distance > 0 else None}
