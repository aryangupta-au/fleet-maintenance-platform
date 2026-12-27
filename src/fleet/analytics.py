from __future__ import annotations
from .defects import DefectService
from .fuel import FuelService
from .parts import PartsService
from .utils import cost_per_km, round_money
from .vehicles import VehicleService
from .work_orders import WorkOrderService

class AnalyticsService:
    def __init__(self, db):
        self.db = db; self.vehicles = VehicleService(db); self.fuel = FuelService(db)
        self.work_orders = WorkOrderService(db); self.parts = PartsService(db); self.defects = DefectService(db)
    def vehicle_costs(self, vehicle_id):
        vehicle = self.vehicles.get(vehicle_id)
        fuel = self.fuel.summary(vehicle_id)
        maintenance = self.work_orders.cost_for_vehicle(vehicle_id)
        total = round_money(fuel["total_cost"] + maintenance)
        distance = fuel["distance_km"]
        return {"vehicle_id": vehicle_id, "registration": vehicle["registration"],
            "fuel_cost": fuel["total_cost"], "maintenance_cost": maintenance,
            "total_cost": total, "distance_km": distance,
            "cost_per_km": cost_per_km(total, distance) if distance else None,
            "avg_consumption_l_per_100km": fuel["avg_consumption_l_per_100km"],
            "open_defects": len(self.defects.list(status="open", vehicle_id=vehicle_id))}
    def fleet_summary(self):
        vehicles = self.vehicles.list()
        costs = [self.vehicle_costs(v["id"]) for v in vehicles]
        return {"vehicles": len(vehicles),
            "active": sum(1 for v in vehicles if v["status"] == "active"),
            "in_maintenance": sum(1 for v in vehicles if v["status"] == "maintenance"),
            "retired": sum(1 for v in vehicles if v["status"] == "retired"),
            "total_fuel_cost": round_money(sum(c["fuel_cost"] for c in costs)),
            "total_maintenance_cost": round_money(sum(c["maintenance_cost"] for c in costs)),
            "total_cost": round_money(sum(c["total_cost"] for c in costs)),
            "inventory_value": self.parts.inventory_value(),
            "low_stock_parts": len(self.parts.low_stock()),
            "open_defects": len(self.defects.list(status="open")),
            "open_work_orders": len([w for w in self.work_orders.list() if w["status"] in ("open","in_progress")])}
    def most_expensive(self, limit=5):
        costs = [self.vehicle_costs(v["id"]) for v in self.vehicles.list()]
        return sorted(costs, key=lambda c: c["total_cost"], reverse=True)[:int(limit)]
    def highest_consumption(self, limit=5):
        costs = [c for c in (self.vehicle_costs(v["id"]) for v in self.vehicles.list())
                 if c["avg_consumption_l_per_100km"] is not None]
        return sorted(costs, key=lambda c: c["avg_consumption_l_per_100km"], reverse=True)[:int(limit)]
