from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from .analytics import AnalyticsService
from .compliance import ComplianceService
from .defects import DefectService
from .drivers import DriverService
from .errors import ConflictError, NotFoundError, ValidationError
from .fuel import FuelService
from .parts import PartsService
from .reporting import build_report
from .vehicles import VehicleService
from .work_orders import WorkOrderService

class FleetAPI:
    """Framework-free REST routing. handle() is testable without opening a socket."""
    def __init__(self, db):
        self.db = db; self.vehicles = VehicleService(db); self.drivers = DriverService(db)
        self.fuel = FuelService(db); self.orders = WorkOrderService(db)
        self.parts = PartsService(db); self.defects = DefectService(db)
        self.analytics = AnalyticsService(db); self.compliance = ComplianceService(db)
    def handle(self, method, path, body=None):
        body = body or {}
        parsed = urlparse(path); route = parsed.path.rstrip("/") or "/"
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        try:
            if method == "GET" and route == "/health":
                return 200, {"status": "ok", "service": "fleet-maintenance-platform"}
            if method == "GET" and route == "/api/vehicles":
                return 200, {"vehicles": self.vehicles.list(query.get("status"), query.get("depot"))}
            if method == "POST" and route == "/api/vehicles":
                return 201, self.vehicles.create(**body)
            if method == "GET" and route.startswith("/api/vehicles/"):
                return 200, self.vehicles.get(int(route.rsplit("/",1)[1]))
            if method == "GET" and route == "/api/drivers":
                return 200, {"drivers": self.drivers.list()}
            if method == "POST" and route == "/api/drivers":
                return 201, self.drivers.create(**body)
            if method == "POST" and route == "/api/fuel":
                return 201, self.fuel.add_log(**body)
            if method == "GET" and route == "/api/alerts":
                return 200, {"alerts": self.compliance.alerts(query.get("today"), int(query.get("within",30)))}
            if method == "GET" and route == "/api/analytics":
                return 200, self.analytics.fleet_summary()
            if method == "GET" and route == "/api/parts/low-stock":
                return 200, {"parts": self.parts.reorder_suggestions()}
            if method == "POST" and route == "/api/defects":
                return 201, self.defects.report(**body)
            if method == "POST" and route == "/api/work-orders":
                return 201, self.orders.create(**body)
            if method == "GET" and route == "/api/report":
                return 200, build_report(self.db, query.get("today"))
            return 404, {"error": "route not found"}
        except NotFoundError as exc: return 404, {"error": str(exc)}
        except ConflictError as exc: return 409, {"error": str(exc)}
        except (ValidationError, ValueError, TypeError, KeyError) as exc: return 400, {"error": str(exc)}

def make_handler(api):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, payload):
            data = json.dumps(payload).encode()
            self.send_response(status); self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        def do_GET(self): self._send(*api.handle("GET", self.path))
        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try: body = json.loads(raw or b"{}")
            except json.JSONDecodeError: return self._send(400, {"error":"invalid JSON"})
            self._send(*api.handle("POST", self.path, body))
        def log_message(self, *args): pass
    return Handler

def serve(db, host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), make_handler(FleetAPI(db)))
    print(f"Fleet API listening on http://{host}:{port}")
    server.serve_forever()
