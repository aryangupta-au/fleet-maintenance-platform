import { useEffect, useState } from "react";
import { fetchAlerts, fetchSummary, fetchVehicles } from "./api";
import { AlertsPanel } from "./components/AlertsPanel";
import { CostChart } from "./components/CostChart";
import { VehicleTable } from "./components/VehicleTable";
import type { Alert, FleetSummary, Vehicle } from "./types";

export default function App() {
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [summary, setSummary] = useState<FleetSummary | null>(null);
  const [error, setError] = useState<string>("");

  useEffect(() => {
    Promise.all([fetchVehicles(), fetchAlerts(), fetchSummary()])
      .then(([v, a, s]) => { setVehicles(v); setAlerts(a); setSummary(s); })
      .catch((e: Error) => setError(`Could not reach the fleet API. Is it running on :8000? (${e.message})`));
  }, []);

  return (
    <main>
      <header>
        <h1>Fleet Maintenance Platform</h1>
        <p>Vehicles, servicing, compliance and running costs. Demo data is synthetic/fictional.</p>
      </header>
      {error && <p role="alert" className="alert alert-critical">{error}</p>}
      {summary && (
        <section className="cards">
          <div className="card"><strong>{summary.active}</strong><span>Active vehicles</span></div>
          <div className="card"><strong>{summary.open_work_orders}</strong><span>Open work orders</span></div>
          <div className="card"><strong>{summary.open_defects}</strong><span>Open defects</span></div>
          <div className="card"><strong>${summary.total_cost.toFixed(2)}</strong><span>Total running cost</span></div>
        </section>
      )}
      <section><h2>Compliance alerts</h2><AlertsPanel alerts={alerts} /></section>
      <section><h2>Vehicles</h2><VehicleTable vehicles={vehicles} /></section>
      {summary && <section><h2>Cost breakdown</h2><CostChart summary={summary} /></section>}
    </main>
  );
}
