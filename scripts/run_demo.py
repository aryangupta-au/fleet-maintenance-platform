"""Seed an in-memory database with synthetic data and print the JSON report."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from fleet.db import FleetDB
from fleet.reporting import report_json
from fleet.seed import seed_demo

if __name__ == "__main__":
    db = FleetDB(":memory:")
    seed_demo(db)
    print(report_json(db, today="2025-12-25"))
