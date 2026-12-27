-- Fleet Maintenance Platform schema (SQLite dialect; portable to PostgreSQL with
-- SERIAL/identity and timestamptz substitutions). Sample data is synthetic.
PRAGMA foreign_keys = ON;
CREATE TABLE vehicles (
  id INTEGER PRIMARY KEY, registration TEXT UNIQUE NOT NULL, make TEXT NOT NULL,
  model TEXT NOT NULL, year INTEGER NOT NULL CHECK (year BETWEEN 1980 AND 2100),
  vehicle_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active'
    CHECK (status IN ('active','maintenance','retired')),
  odometer_km REAL NOT NULL DEFAULT 0 CHECK (odometer_km >= 0),
  rego_expiry TEXT NOT NULL, insurance_expiry TEXT NOT NULL,
  depot TEXT NOT NULL DEFAULT 'Main Depot');
CREATE TABLE drivers (
  id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, licence_number TEXT UNIQUE NOT NULL,
  licence_class TEXT NOT NULL, licence_expiry TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active');
CREATE TABLE fuel_logs (
  id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
  driver_id INTEGER REFERENCES drivers(id), logged_at TEXT NOT NULL,
  odometer_km REAL NOT NULL, litres REAL NOT NULL CHECK (litres > 0),
  price_per_litre REAL NOT NULL, total_cost REAL NOT NULL);
CREATE TABLE maintenance_schedules (
  id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
  service_type TEXT NOT NULL, interval_km REAL NOT NULL, interval_days INTEGER NOT NULL,
  last_done_km REAL NOT NULL, last_done_date TEXT NOT NULL,
  next_due_km REAL NOT NULL, next_due_date TEXT NOT NULL);
CREATE TABLE work_orders (
  id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
  title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', priority TEXT NOT NULL DEFAULT 'medium',
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','in_progress','completed','cancelled')),
  labour_hours REAL NOT NULL DEFAULT 0, labour_rate REAL NOT NULL DEFAULT 0,
  parts_cost REAL NOT NULL DEFAULT 0, opened_date TEXT NOT NULL,
  due_date TEXT, completed_date TEXT);
CREATE TABLE parts (
  id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  quantity_on_hand INTEGER NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
  reorder_level INTEGER NOT NULL DEFAULT 0, unit_cost REAL NOT NULL DEFAULT 0);
CREATE TABLE defects (
  id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
  reported_by TEXT NOT NULL, severity TEXT NOT NULL CHECK (severity IN ('minor','major','critical')),
  description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
  reported_date TEXT NOT NULL, resolved_date TEXT);
CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY, entity TEXT NOT NULL, entity_id INTEGER,
  action TEXT NOT NULL, details TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX idx_fuel_vehicle ON fuel_logs(vehicle_id, odometer_km);
CREATE INDEX idx_work_orders_vehicle ON work_orders(vehicle_id, status);
CREATE INDEX idx_defects_open ON defects(status, severity);
