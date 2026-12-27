import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from fleet.db import FleetDB
from fleet.vehicles import VehicleService
from fleet.drivers import DriverService

class FleetTestCase(unittest.TestCase):
    def setUp(self):
        self.db = FleetDB(":memory:")
        self.vehicles = VehicleService(self.db)
        self.drivers = DriverService(self.db)
    def make_vehicle(self, rego="FLT101", **kw):
        defaults = dict(make="Toyota", model="Hilux", year=2022, odometer_km=80000,
                        rego_expiry="2026-06-01", insurance_expiry="2026-06-01")
        defaults.update(kw)
        return self.vehicles.create(rego, **defaults)
    def tearDown(self):
        self.db.close()

from fleet.analytics import AnalyticsService
from fleet.compliance import ComplianceService
from fleet.fuel import FuelService
from fleet.importer import import_fuel_csv, import_vehicles_csv
from fleet.maintenance import MaintenanceService
from fleet.work_orders import WorkOrderService

class ComplianceTests(FleetTestCase):
    def test_rego_and_insurance_alerts(self):
        self.make_vehicle(rego_expiry="2026-01-05", insurance_expiry="2025-12-20")
        alerts = ComplianceService(self.db).alerts(today="2025-12-25", within_days=30)
        by_type = {a["type"]: a for a in alerts}
        self.assertEqual(by_type["rego"]["severity"], "warning")
        self.assertEqual(by_type["insurance"]["severity"], "critical")
    def test_retired_vehicle_no_alerts(self):
        v = self.make_vehicle(rego_expiry="2025-01-01", insurance_expiry="2025-01-01")
        self.vehicles.retire(v["id"])
        self.assertEqual(ComplianceService(self.db).alerts(today="2025-12-25"), [])
    def test_service_and_licence_alerts(self):
        v = self.make_vehicle()
        MaintenanceService(self.db).schedule(v["id"], "Minor service", 10000, 30, 80000, "2025-11-01")
        self.drivers.create("Alex Sample", "LIC1", "C", "2026-01-05")
        types = {a["type"] for a in ComplianceService(self.db).alerts(today="2025-12-25")}
        self.assertIn("service", types); self.assertIn("licence", types)
    def test_summary_counts(self):
        self.make_vehicle(rego_expiry="2025-12-01", insurance_expiry="2026-06-01")
        s = ComplianceService(self.db).summary(today="2025-12-25")
        self.assertEqual(s["critical"], 1); self.assertEqual(s["total"], 1)
    def test_alerts_sorted_by_days_remaining(self):
        self.make_vehicle("FLT101", rego_expiry="2026-01-20", insurance_expiry="2026-06-01")
        self.make_vehicle("FLT202", rego_expiry="2025-12-28", insurance_expiry="2026-06-01")
        alerts = ComplianceService(self.db).alerts(today="2025-12-25")
        self.assertEqual(alerts[0]["label"], "FLT202")

class AnalyticsTests(FleetTestCase):
    def setUp(self):
        super().setUp(); self.analytics = AnalyticsService(self.db)
        self.v = self.make_vehicle()
        fuel = FuelService(self.db)
        fuel.add_log(self.v["id"], "2025-11-01", 80000, 60, 2.00)
        fuel.add_log(self.v["id"], "2025-11-20", 81000, 80, 2.00)
        WorkOrderService(self.db).create(self.v["id"], "Service", "2025-12-01", parts_cost=220)
    def test_vehicle_costs_total_and_per_km(self):
        c = self.analytics.vehicle_costs(self.v["id"])
        self.assertEqual(c["fuel_cost"], 280.00); self.assertEqual(c["maintenance_cost"], 220.00)
        self.assertEqual(c["total_cost"], 500.00); self.assertEqual(c["cost_per_km"], 0.5)
    def test_fleet_summary(self):
        s = self.analytics.fleet_summary()
        self.assertEqual(s["vehicles"], 1); self.assertEqual(s["active"], 1)
        self.assertEqual(s["total_cost"], 500.00); self.assertEqual(s["open_work_orders"], 1)
    def test_most_expensive_ordering(self):
        v2 = self.make_vehicle("FLT202")
        WorkOrderService(self.db).create(v2["id"], "Engine", "2025-12-01", parts_cost=5000)
        self.assertEqual(self.analytics.most_expensive()[0]["registration"], "FLT202")
    def test_highest_consumption(self):
        rows = self.analytics.highest_consumption()
        self.assertEqual(rows[0]["avg_consumption_l_per_100km"], 8.0)

class ImportTests(FleetTestCase):
    VEHICLES = ("registration,make,model,year,vehicle_type,odometer_km,rego_expiry,insurance_expiry,depot\n"
        "FLT101,Toyota,Hilux,2022,ute,84500,2026-02-14,2026-03-01,Melbourne Depot\n"
        "BAD!,Unknown,Unknown,nope,ute,0,2026-01-01,2026-01-01,Nowhere\n"
        "FLT101,Toyota,Hilux,2022,ute,1,2026-02-14,2026-03-01,Duplicate Depot\n")
    def test_vehicle_import_quarantines_bad_and_duplicate_rows(self):
        result = import_vehicles_csv(self.db, self.VEHICLES)
        self.assertEqual(result["imported_count"], 1)
        self.assertEqual(result["quarantined_count"], 2)
        self.assertTrue(all(q["error"] for q in result["quarantined"]))
    def test_fuel_import_by_registration(self):
        import_vehicles_csv(self.db, self.VEHICLES)
        text = ("registration,logged_at,odometer_km,litres,price_per_litre\n"
                "FLT101,2025-11-01,85000,60,1.90\n"
                "NOPE99,2025-11-01,1000,60,1.90\n")
        result = import_fuel_csv(self.db, text)
        self.assertEqual(result["imported_count"], 1)
        self.assertEqual(result["quarantined_count"], 1)
    def test_import_empty_csv(self):
        result = import_vehicles_csv(self.db, "registration,make,model,year,rego_expiry,insurance_expiry\n")
        self.assertEqual(result["imported_count"], 0); self.assertEqual(result["quarantined_count"], 0)

if __name__ == "__main__":
    unittest.main()
