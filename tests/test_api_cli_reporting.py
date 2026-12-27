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

import io, json, pathlib, tempfile
from fleet.api import FleetAPI
from fleet.cli import main as cli_main
from fleet.reporting import build_report, render_html, report_json
from fleet.seed import seed_demo

class ApiTests(FleetTestCase):
    def setUp(self):
        super().setUp(); self.api = FleetAPI(self.db)
    def test_health(self):
        status, body = self.api.handle("GET", "/health")
        self.assertEqual(status, 200); self.assertEqual(body["status"], "ok")
    def test_create_and_fetch_vehicle(self):
        status, body = self.api.handle("POST", "/api/vehicles", {
            "registration":"FLT101","make":"Toyota","model":"Hilux","year":2022,
            "rego_expiry":"2026-06-01","insurance_expiry":"2026-06-01"})
        self.assertEqual(status, 201)
        status, fetched = self.api.handle("GET", f"/api/vehicles/{body['id']}")
        self.assertEqual(status, 200); self.assertEqual(fetched["registration"], "FLT101")
    def test_duplicate_returns_409(self):
        payload = {"registration":"FLT101","make":"Toyota","model":"Hilux","year":2022,
                   "rego_expiry":"2026-06-01","insurance_expiry":"2026-06-01"}
        self.api.handle("POST", "/api/vehicles", payload)
        self.assertEqual(self.api.handle("POST", "/api/vehicles", payload)[0], 409)
    def test_validation_returns_400_and_missing_404(self):
        self.assertEqual(self.api.handle("POST", "/api/vehicles", {"registration":"!!"})[0], 400)
        self.assertEqual(self.api.handle("GET", "/api/vehicles/999")[0], 404)
        self.assertEqual(self.api.handle("GET", "/nope")[0], 404)
    def test_alerts_and_analytics_endpoints(self):
        seed_demo(self.db)
        status, body = self.api.handle("GET", "/api/alerts?today=2025-12-25&within=30")
        self.assertEqual(status, 200); self.assertTrue(body["alerts"])
        status, summary = self.api.handle("GET", "/api/analytics")
        self.assertEqual(summary["vehicles"], 3)
    def test_low_stock_endpoint(self):
        seed_demo(self.db)
        status, body = self.api.handle("GET", "/api/parts/low-stock")
        self.assertEqual(status, 200)
        self.assertEqual({p["sku"] for p in body["parts"]}, {"OIL-5W30", "BRK-PAD-02"})

class ReportingTests(FleetTestCase):
    def test_seed_and_report(self):
        seed_demo(self.db)
        report = build_report(self.db, today="2025-12-25")
        self.assertEqual(report["summary"]["vehicles"], 3)
        self.assertIn("Synthetic", report["data_note"])
        self.assertTrue(report["alerts"])
    def test_report_json_is_valid(self):
        seed_demo(self.db)
        parsed = json.loads(report_json(self.db, today="2025-12-25"))
        self.assertEqual(parsed["generated_for"], "2025-12-25")
    def test_html_report_escapes_and_contains_tables(self):
        self.make_vehicle(make="<script>alert(1)</script>")
        page = render_html(self.db, today="2025-12-25")
        self.assertIn("Fleet Maintenance Report", page)
        self.assertNotIn("<script>alert(1)</script>", page)

class CliTests(unittest.TestCase):
    def test_seed_list_alerts_report_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(pathlib.Path(tmp) / "fleet.db")
            out = io.StringIO()
            self.assertEqual(cli_main(["--db", db_path, "seed"], out=out), 0)
            out = io.StringIO()
            self.assertEqual(cli_main(["--db", db_path, "list-vehicles"], out=out), 0)
            self.assertEqual(len(json.loads(out.getvalue())["vehicles"]), 3)
            out = io.StringIO()
            self.assertEqual(cli_main(["--db", db_path, "alerts", "--today", "2025-12-25"], out=out), 0)
            self.assertTrue(json.loads(out.getvalue())["alerts"])
            out = io.StringIO()
            self.assertEqual(cli_main(["--db", db_path, "report", "--today", "2025-12-25"], out=out), 0)
            self.assertEqual(json.loads(out.getvalue())["summary"]["vehicles"], 3)
    def test_add_vehicle_via_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(pathlib.Path(tmp) / "fleet.db")
            out = io.StringIO()
            code = cli_main(["--db", db_path, "add-vehicle", "FLT777", "Toyota", "Corolla", "2023",
                             "--rego-expiry", "2026-06-01", "--insurance-expiry", "2026-06-01"], out=out)
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out.getvalue())["registration"], "FLT777")

if __name__ == "__main__":
    unittest.main()
