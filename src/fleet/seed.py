from __future__ import annotations
from .defects import DefectService
from .drivers import DriverService
from .fuel import FuelService
from .maintenance import MaintenanceService
from .parts import PartsService
from .vehicles import VehicleService
from .work_orders import WorkOrderService

def seed_demo(db):
    """Fictional/synthetic demo data. No real people, vehicles or businesses."""
    vehicles, drivers = VehicleService(db), DriverService(db)
    fuel, maint = FuelService(db), MaintenanceService(db)
    orders, parts, defects = WorkOrderService(db), PartsService(db), DefectService(db)
    v1 = vehicles.create("FLT101","Toyota","Hilux",2022,"ute",84500,"2026-02-14","2026-03-01","Melbourne Depot")
    v2 = vehicles.create("FLT202","Ford","Transit",2021,"van",112300,"2025-12-30","2026-01-20","Melbourne Depot")
    v3 = vehicles.create("FLT303","Isuzu","NPR",2020,"truck",168900,"2026-05-10","2026-05-10","Geelong Depot")
    d1 = drivers.create("Alex Sample","LIC1001","C","2026-01-15")
    drivers.create("Jamie Example","LIC1002","MR","2027-06-30")
    fuel.add_log(v1["id"],"2025-11-01",83000,62,1.89,d1["id"])
    fuel.add_log(v1["id"],"2025-11-20",83800,68,1.92,d1["id"])
    fuel.add_log(v1["id"],"2025-12-10",84500,55,1.87,d1["id"])
    fuel.add_log(v2["id"],"2025-11-05",111000,80,1.85)
    fuel.add_log(v2["id"],"2025-12-05",112300,105,1.90)
    maint.schedule(v1["id"],"Minor service",10000,180,80000,"2025-09-01")
    maint.schedule(v2["id"],"Major service",15000,365,100000,"2025-01-10")
    maint.schedule(v3["id"],"Brake inspection",20000,180,160000,"2025-08-15")
    orders.create(v2["id"],"Replace alternator","2025-12-18","high","Synthetic example job",3,120,450,"2025-12-28")
    orders.create(v1["id"],"Tyre rotation","2025-12-20","low","",1,110,0,"2026-01-10")
    parts.create("OIL-5W30","Engine oil 5W-30 (5L)",4,6,58.50)
    parts.create("FLT-OIL-01","Oil filter",22,10,18.90)
    parts.create("BRK-PAD-02","Brake pad set",2,4,96.00)
    defects.report(v2["id"],"Alex Sample","major","Synthetic defect: intermittent starting","2025-12-18")
    defects.report(v1["id"],"Jamie Example","minor","Synthetic defect: scuffed tray liner","2025-12-19")
    return {"vehicles": 3, "drivers": 2, "note": "Synthetic/fictional sample data only."}
