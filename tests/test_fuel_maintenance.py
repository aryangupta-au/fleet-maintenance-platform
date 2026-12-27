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

from fleet.errors import ValidationError
from fleet.fuel import FuelService
from fleet.maintenance import MaintenanceService
from fleet.utils import consumption_l_per_100km

class FuelTests(FleetTestCase):
    def setUp(self):
        super().setUp(); self.fuel = FuelService(self.db); self.v = self.make_vehicle()
    def test_add_log_computes_total_and_updates_odometer(self):
        log = self.fuel.add_log(self.v["id"], "2025-11-01", 81000, 50, 2.00)
        self.assertEqual(log["total_cost"], 100.00)
        self.assertEqual(self.vehicles.get(self.v["id"])["odometer_km"], 81000)
    def test_odometer_must_increase(self):
        self.fuel.add_log(self.v["id"], "2025-11-01", 81000, 50, 2.00)
        with self.assertRaises(ValidationError):
            self.fuel.add_log(self.v["id"], "2025-11-02", 81000, 50, 2.00)
    def test_negative_litres_rejected(self):
        with self.assertRaises(ValidationError):
            self.fuel.add_log(self.v["id"], "2025-11-01", 81000, -5, 2.00)
    def test_consumption_between_fills(self):
        self.fuel.add_log(self.v["id"], "2025-11-01", 80000, 60, 1.90)
        self.fuel.add_log(self.v["id"], "2025-11-20", 80800, 64, 1.90)
        rows = self.fuel.consumption_between(self.v["id"])
        self.assertEqual(rows[0]["consumption_l_per_100km"], 8.0)  # 64L / 800km
    def test_summary_excludes_first_fill_from_consumption(self):
        self.fuel.add_log(self.v["id"], "2025-11-01", 80000, 60, 2.00)
        self.fuel.add_log(self.v["id"], "2025-11-20", 81000, 80, 2.00)
        s = self.fuel.summary(self.v["id"])
        self.assertEqual(s["avg_consumption_l_per_100km"], 8.0)
        self.assertEqual(s["cost_per_km"], 0.16)
        self.assertEqual(s["total_cost"], 280.00)
    def test_summary_empty(self):
        s = self.fuel.summary(self.v["id"])
        self.assertEqual(s["fills"], 0); self.assertIsNone(s["avg_consumption_l_per_100km"])
    def test_consumption_util_rejects_zero_distance(self):
        with self.assertRaises(ValueError): consumption_l_per_100km(10, 0)

class MaintenanceTests(FleetTestCase):
    def setUp(self):
        super().setUp(); self.maint = MaintenanceService(self.db); self.v = self.make_vehicle()
    def test_schedule_computes_next_due(self):
        s = self.maint.schedule(self.v["id"], "Minor service", 10000, 180, 80000, "2025-09-01")
        self.assertEqual(s["next_due_km"], 90000)
        self.assertEqual(s["next_due_date"], "2026-02-28")
    def test_due_soon_by_km(self):
        s = self.maint.schedule(self.v["id"], "Minor service", 10000, 365, 71000, "2025-09-01")
        status = self.maint.due_status(s["id"], today="2025-12-25")
        self.assertEqual(status["km_remaining"], 1000); self.assertEqual(status["status"], "due_soon")
    def test_overdue_by_date(self):
        s = self.maint.schedule(self.v["id"], "Minor service", 50000, 30, 80000, "2025-09-01")
        self.assertEqual(self.maint.due_status(s["id"], today="2025-12-25")["status"], "overdue")
    def test_ok_status_excluded_from_due_list(self):
        self.maint.schedule(self.v["id"], "Minor service", 10000, 180, 80000, "2025-12-01")
        self.assertEqual(self.maint.list_due(today="2025-12-25"), [])
        self.assertEqual(len(self.maint.list_due(today="2025-12-25", include_ok=True)), 1)
    def test_complete_rolls_schedule_forward(self):
        s = self.maint.schedule(self.v["id"], "Minor service", 10000, 180, 70000, "2025-01-01")
        done = self.maint.complete(s["id"], 80500, "2025-12-20")
        self.assertEqual(done["next_due_km"], 90500)
        self.assertEqual(self.maint.due_status(s["id"], today="2025-12-25")["status"], "ok")
    def test_invalid_interval_rejected(self):
        with self.assertRaises(ValidationError):
            self.maint.schedule(self.v["id"], "Minor service", 0, 180, 80000, "2025-09-01")

if __name__ == "__main__":
    unittest.main()
