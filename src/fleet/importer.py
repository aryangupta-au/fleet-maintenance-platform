from __future__ import annotations
import csv, io
from .fuel import FuelService
from .vehicles import VehicleService

def _rows(text):
    if isinstance(text, bytes): text = text.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))

def import_vehicles_csv(db, text):
    """Import vehicles; bad rows are quarantined with reasons instead of aborting."""
    service, imported, quarantined = VehicleService(db), [], []
    for index, row in enumerate(_rows(text), start=2):
        try:
            imported.append(service.create(
                registration=row["registration"], make=row["make"], model=row["model"],
                year=int(row["year"]), vehicle_type=(row.get("vehicle_type") or "ute"),
                odometer_km=float(row.get("odometer_km") or 0),
                rego_expiry=row["rego_expiry"], insurance_expiry=row["insurance_expiry"],
                depot=(row.get("depot") or "Main Depot")))
        except Exception as exc:
            quarantined.append({"row": index, "data": row, "error": str(exc)})
    return {"imported": imported, "quarantined": quarantined,
            "imported_count": len(imported), "quarantined_count": len(quarantined)}

def import_fuel_csv(db, text):
    vehicles, fuel, imported, quarantined = VehicleService(db), FuelService(db), [], []
    for index, row in enumerate(_rows(text), start=2):
        try:
            vehicle = vehicles.get_by_registration(row["registration"])
            imported.append(fuel.add_log(vehicle["id"], row["logged_at"], float(row["odometer_km"]),
                                         float(row["litres"]), float(row["price_per_litre"])))
        except Exception as exc:
            quarantined.append({"row": index, "data": row, "error": str(exc)})
    return {"imported": imported, "quarantined": quarantined,
            "imported_count": len(imported), "quarantined_count": len(quarantined)}
