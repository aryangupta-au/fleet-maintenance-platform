import type { FleetSummary } from "../types";

// Dependency-free bar chart: fuel vs maintenance vs inventory value.
export function CostChart({ summary }: { summary: FleetSummary }) {
  const rows = [
    { label: "Fuel", value: summary.total_fuel_cost },
    { label: "Maintenance", value: summary.total_maintenance_cost },
    { label: "Parts inventory", value: summary.inventory_value },
  ];
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (
    <div aria-label="Cost breakdown">
      {rows.map((r) => (
        <div key={r.label} className="bar-row">
          <span>{r.label}</span>
          <div className="bar-track"><div className="bar-fill" style={{ width: `${(r.value / max) * 100}%` }} /></div>
          <span>${r.value.toFixed(2)}</span>
        </div>
      ))}
    </div>
  );
}
