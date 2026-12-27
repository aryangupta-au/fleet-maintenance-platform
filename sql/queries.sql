-- Reporting queries (SQLite). All data synthetic/fictional.
-- 1. Vehicles with rego expiring in the next 30 days
SELECT registration, rego_expiry FROM vehicles
WHERE status != 'retired' AND rego_expiry <= date('now', '+30 days') ORDER BY rego_expiry;
-- 2. Fuel cost and litres per vehicle
SELECT v.registration, COUNT(*) AS fills, SUM(f.litres) AS litres, SUM(f.total_cost) AS fuel_cost
FROM fuel_logs f JOIN vehicles v ON v.id = f.vehicle_id GROUP BY v.registration ORDER BY fuel_cost DESC;
-- 3. Maintenance cost per vehicle (excluding cancelled work)
SELECT v.registration, SUM(w.labour_hours * w.labour_rate + w.parts_cost) AS maintenance_cost
FROM work_orders w JOIN vehicles v ON v.id = w.vehicle_id
WHERE w.status != 'cancelled' GROUP BY v.registration ORDER BY maintenance_cost DESC;
-- 4. Parts at or below reorder level
SELECT sku, name, quantity_on_hand, reorder_level FROM parts
WHERE quantity_on_hand <= reorder_level ORDER BY sku;
-- 5. Open critical defects (vehicle should not be dispatched)
SELECT v.registration, d.description, d.reported_date FROM defects d
JOIN vehicles v ON v.id = d.vehicle_id
WHERE d.status = 'open' AND d.severity = 'critical' ORDER BY d.reported_date;
-- 6. Service schedules due by date or kilometres
SELECT v.registration, m.service_type, m.next_due_km, v.odometer_km, m.next_due_date
FROM maintenance_schedules m JOIN vehicles v ON v.id = m.vehicle_id
WHERE m.next_due_km <= v.odometer_km + 1000 OR m.next_due_date <= date('now', '+30 days')
ORDER BY m.next_due_date;
-- 7. Driver licences expiring soon
SELECT full_name, licence_class, licence_expiry FROM drivers
WHERE licence_expiry <= date('now', '+30 days') ORDER BY licence_expiry;
-- 8. Recent audit trail
SELECT entity, entity_id, action, details, created_at FROM audit_log ORDER BY id DESC LIMIT 50;
