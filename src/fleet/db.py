from __future__ import annotations
import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS vehicles(
 id INTEGER PRIMARY KEY, registration TEXT UNIQUE NOT NULL, make TEXT NOT NULL,
 model TEXT NOT NULL, year INTEGER NOT NULL, vehicle_type TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'active', odometer_km REAL NOT NULL DEFAULT 0,
 rego_expiry TEXT NOT NULL, insurance_expiry TEXT NOT NULL, depot TEXT NOT NULL DEFAULT 'Main Depot');
CREATE TABLE IF NOT EXISTS drivers(
 id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, licence_number TEXT UNIQUE NOT NULL,
 licence_class TEXT NOT NULL, licence_expiry TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active');
CREATE TABLE IF NOT EXISTS fuel_logs(
 id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
 driver_id INTEGER REFERENCES drivers(id), logged_at TEXT NOT NULL,
 odometer_km REAL NOT NULL, litres REAL NOT NULL, price_per_litre REAL NOT NULL, total_cost REAL NOT NULL);
CREATE TABLE IF NOT EXISTS maintenance_schedules(
 id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
 service_type TEXT NOT NULL, interval_km REAL NOT NULL, interval_days INTEGER NOT NULL,
 last_done_km REAL NOT NULL, last_done_date TEXT NOT NULL,
 next_due_km REAL NOT NULL, next_due_date TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS work_orders(
 id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
 title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', priority TEXT NOT NULL DEFAULT 'medium',
 status TEXT NOT NULL DEFAULT 'open', labour_hours REAL NOT NULL DEFAULT 0,
 labour_rate REAL NOT NULL DEFAULT 0, parts_cost REAL NOT NULL DEFAULT 0,
 opened_date TEXT NOT NULL, due_date TEXT, completed_date TEXT);
CREATE TABLE IF NOT EXISTS parts(
 id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
 quantity_on_hand INTEGER NOT NULL DEFAULT 0, reorder_level INTEGER NOT NULL DEFAULT 0,
 unit_cost REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS defects(
 id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
 reported_by TEXT NOT NULL, severity TEXT NOT NULL, description TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'open', reported_date TEXT NOT NULL, resolved_date TEXT);
CREATE TABLE IF NOT EXISTS audit_log(
 id INTEGER PRIMARY KEY, entity TEXT NOT NULL, entity_id INTEGER, action TEXT NOT NULL,
 details TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_fuel_vehicle ON fuel_logs(vehicle_id, odometer_km);
CREATE INDEX IF NOT EXISTS idx_wo_vehicle ON work_orders(vehicle_id, status);
CREATE INDEX IF NOT EXISTS idx_defect_vehicle ON defects(vehicle_id, status);
"""

class FleetDB:
    """Thin SQLite wrapper. Use ':memory:' in tests, a file path in real local runs."""
    def __init__(self, path=":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.initialise()
    def initialise(self):
        self.conn.executescript(SCHEMA); self.conn.commit()
    def execute(self, sql, params=()):
        cur = self.conn.execute(sql, params); self.conn.commit(); return cur
    def query(self, sql, params=()):
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]
    def query_one(self, sql, params=()):
        row = self.conn.execute(sql, params).fetchone()
        return dict(row) if row else None
    def close(self):
        self.conn.close()
    def __enter__(self): return self
    def __exit__(self, *exc): self.close()
