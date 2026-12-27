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

from fleet.defects import DefectService
from fleet.errors import ConflictError, ValidationError
from fleet.parts import PartsService
from fleet.work_orders import WorkOrderService

class WorkOrderTests(FleetTestCase):
    def setUp(self):
        super().setUp(); self.orders = WorkOrderService(self.db); self.v = self.make_vehicle()
    def test_total_cost_labour_plus_parts(self):
        wo = self.orders.create(self.v["id"], "Alternator", "2025-12-18", labour_hours=3, labour_rate=120, parts_cost=450)
        self.assertEqual(wo["total_cost"], 810.00)
    def test_lifecycle_open_to_completed(self):
        wo = self.orders.create(self.v["id"], "Service", "2025-12-18")
        self.assertEqual(self.orders.start(wo["id"])["status"], "in_progress")
        done = self.orders.complete(wo["id"], "2025-12-20")
        self.assertEqual(done["status"], "completed"); self.assertEqual(done["completed_date"], "2025-12-20")
    def test_complete_from_open_auto_starts(self):
        wo = self.orders.create(self.v["id"], "Service", "2025-12-18")
        self.assertEqual(self.orders.complete(wo["id"], "2025-12-20")["status"], "completed")
    def test_illegal_transition_rejected(self):
        wo = self.orders.create(self.v["id"], "Service", "2025-12-18")
        self.orders.cancel(wo["id"])
        with self.assertRaises(ValidationError): self.orders.start(wo["id"])
    def test_overdue_lists_only_open_past_due(self):
        self.orders.create(self.v["id"], "Late job", "2025-12-01", due_date="2025-12-10")
        done = self.orders.create(self.v["id"], "Done job", "2025-12-01", due_date="2025-12-10")
        self.orders.complete(done["id"], "2025-12-09")
        self.assertEqual([w["title"] for w in self.orders.overdue("2025-12-25")], ["Late job"])
    def test_cost_for_vehicle_excludes_cancelled(self):
        self.orders.create(self.v["id"], "A", "2025-12-01", parts_cost=100)
        wo = self.orders.create(self.v["id"], "B", "2025-12-01", parts_cost=999)
        self.orders.cancel(wo["id"])
        self.assertEqual(self.orders.cost_for_vehicle(self.v["id"]), 100.00)
    def test_invalid_priority_rejected(self):
        with self.assertRaises(ValidationError):
            self.orders.create(self.v["id"], "A", "2025-12-01", priority="whenever")

class PartsTests(FleetTestCase):
    def setUp(self):
        super().setUp(); self.parts = PartsService(self.db)
    def test_low_stock_and_reorder_suggestion(self):
        self.parts.create("OIL-1", "Engine oil", quantity_on_hand=2, reorder_level=6, unit_cost=50)
        self.parts.create("FLT-1", "Oil filter", quantity_on_hand=20, reorder_level=5, unit_cost=10)
        self.assertEqual([p["sku"] for p in self.parts.low_stock()], ["OIL-1"])
        suggestion = self.parts.reorder_suggestions()[0]
        self.assertEqual(suggestion["suggested_order_qty"], 16)
        self.assertEqual(suggestion["estimated_cost"], 800.00)
    def test_stock_cannot_go_negative(self):
        p = self.parts.create("OIL-1", "Engine oil", quantity_on_hand=1, reorder_level=0, unit_cost=50)
        with self.assertRaises(ValidationError): self.parts.use_part(p["id"], 5)
    def test_receive_and_use(self):
        p = self.parts.create("OIL-1", "Engine oil", quantity_on_hand=5, reorder_level=1, unit_cost=50)
        self.assertEqual(self.parts.receive(p["id"], 5)["quantity_on_hand"], 10)
        self.assertEqual(self.parts.use_part(p["id"], 3)["quantity_on_hand"], 7)
    def test_duplicate_sku_conflicts(self):
        self.parts.create("OIL-1", "Engine oil")
        with self.assertRaises(ConflictError): self.parts.create("oil-1", "Other oil")
    def test_inventory_value(self):
        self.parts.create("OIL-1", "Engine oil", quantity_on_hand=4, unit_cost=50)
        self.parts.create("FLT-1", "Oil filter", quantity_on_hand=10, unit_cost=10)
        self.assertEqual(self.parts.inventory_value(), 300.00)

class DefectTests(FleetTestCase):
    def setUp(self):
        super().setUp(); self.defects = DefectService(self.db); self.v = self.make_vehicle()
    def test_critical_defect_blocks_roadworthy(self):
        self.defects.report(self.v["id"], "Alex Sample", "critical", "Brake failure (synthetic)", "2025-12-20")
        self.assertFalse(self.defects.is_roadworthy(self.v["id"]))
    def test_minor_defect_still_roadworthy(self):
        self.defects.report(self.v["id"], "Alex Sample", "minor", "Scuffed liner", "2025-12-20")
        self.assertTrue(self.defects.is_roadworthy(self.v["id"]))
    def test_resolve_restores_roadworthy(self):
        d = self.defects.report(self.v["id"], "Alex Sample", "critical", "Brake failure (synthetic)", "2025-12-20")
        self.defects.resolve(d["id"], "2025-12-22")
        self.assertTrue(self.defects.is_roadworthy(self.v["id"]))
    def test_double_resolve_rejected(self):
        d = self.defects.report(self.v["id"], "Alex Sample", "minor", "Scuff", "2025-12-20")
        self.defects.resolve(d["id"], "2025-12-22")
        with self.assertRaises(ValidationError): self.defects.resolve(d["id"], "2025-12-23")
    def test_invalid_severity_rejected(self):
        with self.assertRaises(ValidationError):
            self.defects.report(self.v["id"], "Alex Sample", "scary", "x", "2025-12-20")

if __name__ == "__main__":
    unittest.main()
