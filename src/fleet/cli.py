from __future__ import annotations
import argparse, json, sys
from .api import serve
from .compliance import ComplianceService
from .db import FleetDB
from .reporting import render_html, report_json
from .seed import seed_demo
from .vehicles import VehicleService

def build_parser():
    p = argparse.ArgumentParser(prog="fleet", description="Fleet Maintenance Platform CLI (synthetic demo data)")
    p.add_argument("--db", default="fleet.db", help="SQLite database path")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Create/initialise the database")
    sub.add_parser("seed", help="Load fictional sample data")
    sub.add_parser("list-vehicles", help="List vehicles as JSON")
    alerts = sub.add_parser("alerts", help="Show compliance alerts")
    alerts.add_argument("--today"); alerts.add_argument("--within", type=int, default=30)
    report = sub.add_parser("report", help="Print a JSON or HTML report")
    report.add_argument("--today"); report.add_argument("--format", choices=["json","html"], default="json")
    add = sub.add_parser("add-vehicle", help="Add a vehicle")
    add.add_argument("registration"); add.add_argument("make"); add.add_argument("model")
    add.add_argument("year", type=int); add.add_argument("--type", dest="vehicle_type", default="ute")
    add.add_argument("--odometer-km", type=float, default=0)
    add.add_argument("--rego-expiry", required=True); add.add_argument("--insurance-expiry", required=True)
    add.add_argument("--depot", default="Main Depot")
    server = sub.add_parser("serve", help="Run the REST API")
    server.add_argument("--host", default="127.0.0.1"); server.add_argument("--port", type=int, default=8000)
    return p

def main(argv=None, out=None):
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    db = FleetDB(args.db)
    try:
        if args.command == "init": result = {"status":"initialised","db":args.db}
        elif args.command == "seed": result = seed_demo(db)
        elif args.command == "list-vehicles": result = {"vehicles": VehicleService(db).list()}
        elif args.command == "alerts": result = {"alerts": ComplianceService(db).alerts(args.today, args.within)}
        elif args.command == "add-vehicle":
            result = VehicleService(db).create(args.registration,args.make,args.model,args.year,
                args.vehicle_type,args.odometer_km,args.rego_expiry,args.insurance_expiry,args.depot)
        elif args.command == "report":
            print(render_html(db,args.today) if args.format=="html" else report_json(db,args.today), file=out)
            return 0
        elif args.command == "serve":
            serve(db,args.host,args.port); return 0
        else: raise AssertionError(args.command)
        print(json.dumps(result, indent=2), file=out)
        return 0
    finally:
        if args.command != "serve": db.close()

if __name__ == "__main__":
    raise SystemExit(main())
