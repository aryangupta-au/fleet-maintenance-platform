from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Optional

@dataclass
class Vehicle:
    id: int; registration: str; make: str; model: str; year: int
    vehicle_type: str; status: str; odometer_km: float
    rego_expiry: str; insurance_expiry: str; depot: str
    def to_dict(self): return asdict(self)

@dataclass
class Driver:
    id: int; full_name: str; licence_number: str; licence_class: str
    licence_expiry: str; status: str = "active"
    def to_dict(self): return asdict(self)

@dataclass
class FuelLog:
    id: int; vehicle_id: int; logged_at: str; odometer_km: float
    litres: float; price_per_litre: float; total_cost: float
    driver_id: Optional[int] = None
    def to_dict(self): return asdict(self)

@dataclass
class WorkOrder:
    id: int; vehicle_id: int; title: str; priority: str; status: str
    labour_hours: float; labour_rate: float; parts_cost: float
    opened_date: str; due_date: Optional[str] = None; completed_date: Optional[str] = None
    @property
    def total_cost(self): return round(self.labour_hours * self.labour_rate + self.parts_cost, 2)
    def to_dict(self):
        d = asdict(self); d["total_cost"] = self.total_cost; return d

@dataclass
class Part:
    id: int; sku: str; name: str; quantity_on_hand: int; reorder_level: int; unit_cost: float
    @property
    def needs_reorder(self): return self.quantity_on_hand <= self.reorder_level
    def to_dict(self):
        d = asdict(self); d["needs_reorder"] = self.needs_reorder; return d
