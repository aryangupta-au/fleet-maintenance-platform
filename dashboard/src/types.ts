export interface Vehicle {
  id: number; registration: string; make: string; model: string; year: number;
  vehicle_type: string; status: "active" | "maintenance" | "retired";
  odometer_km: number; rego_expiry: string; insurance_expiry: string; depot: string;
}
export interface Alert {
  type: "rego" | "insurance" | "service" | "licence"; entity: string; entity_id: number;
  label: string; due_date: string; days_remaining: number; severity: "critical" | "warning";
  service_type?: string; km_remaining?: number;
}
export interface FleetSummary {
  vehicles: number; active: number; in_maintenance: number; retired: number;
  total_fuel_cost: number; total_maintenance_cost: number; total_cost: number;
  inventory_value: number; low_stock_parts: number; open_defects: number; open_work_orders: number;
}
