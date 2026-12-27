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

from fleet.errors import ConflictError, NotFoundError, ValidationError
from fleet.audit import list_audit

class VehicleTests(FleetTestCase):
    def test_create_normalises_registration(self):
        v = self.make_vehicle(" flt-101 ")
        self.assertEqual(v["registration"], "FLT101")
    def test_duplicate_registration_conflicts(self):
        self.make_vehicle()
        with self.assertRaises(ConflictError): self.make_vehicle()
    def test_invalid_registration_rejected(self):
        with self.assertRaises(ValidationError): self.make_vehicle("!!")
    def test_invalid_vehicle_type_rejected(self):
        with self.assertRaises(ValidationError): self.make_vehicle(vehicle_type="spaceship")
    def test_get_missing_raises(self):
        with self.assertRaises(NotFoundError): self.vehicles.get(999)
    def test_list_filter_by_status(self):
        self.make_vehicle(); v2 = self.make_vehicle("FLT202")
        self.vehicles.set_status(v2["id"], "maintenance")
        self.assertEqual(len(self.vehicles.list(status="active")), 1)
        self.assertEqual(len(self.vehicles.list(status="maintenance")), 1)
    def test_search_matches_model(self):
        self.make_vehicle(); self.make_vehicle("FLT202", make="Ford", model="Transit")
        self.assertEqual([v["registration"] for v in self.vehicles.search("Transit")], ["FLT202"])
    def test_odometer_cannot_go_backwards(self):
        v = self.make_vehicle()
        with self.assertRaises(ValidationError): self.vehicles.update_odometer(v["id"], 100)
    def test_odometer_update(self):
        v = self.make_vehicle()
        self.assertEqual(self.vehicles.update_odometer(v["id"], 81000)["odometer_km"], 81000)
    def test_retire(self):
        v = self.make_vehicle()
        self.assertEqual(self.vehicles.retire(v["id"])["status"], "retired")
    def test_create_writes_audit(self):
        self.make_vehicle()
        self.assertTrue(any(a["action"] == "created" for a in list_audit(self.db, "vehicle")))

class DriverTests(FleetTestCase):
    def test_create_and_list(self):
        self.drivers.create("Alex Sample", "LIC1", "C", "2027-01-01")
        self.assertEqual(len(self.drivers.list()), 1)
    def test_duplicate_licence_conflicts(self):
        self.drivers.create("Alex Sample", "LIC1", "C", "2027-01-01")
        with self.assertRaises(ConflictError):
            self.drivers.create("Other Person", "LIC1", "C", "2027-01-01")
    def test_invalid_licence_class(self):
        with self.assertRaises(ValueError):
            self.drivers.create("Alex Sample", "LIC1", "ZZ", "2027-01-01")
    def test_licence_expired_status(self):
        d = self.drivers.create("Alex Sample", "LIC1", "C", "2025-01-01")
        s = self.drivers.licence_status(d["id"], today="2025-12-25")
        self.assertEqual(s["status"], "expired"); self.assertFalse(self.drivers.can_drive(d["id"], "2025-12-25"))
    def test_licence_expiring_soon(self):
        d = self.drivers.create("Alex Sample", "LIC1", "C", "2026-01-10")
        self.assertEqual(self.drivers.licence_status(d["id"], today="2025-12-25")["status"], "expiring_soon")
    def test_licence_valid_and_expiring_list(self):
        self.drivers.create("Alex Sample", "LIC1", "C", "2026-01-10")
        self.drivers.create("Jamie Example", "LIC2", "MR", "2028-01-01")
        expiring = self.drivers.expiring(today="2025-12-25", within_days=30)
        self.assertEqual([e["full_name"] for e in expiring], ["Alex Sample"])

if __name__ == "__main__":
    unittest.main()
