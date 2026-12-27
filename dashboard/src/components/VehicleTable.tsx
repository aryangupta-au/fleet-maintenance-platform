import type { Vehicle } from "../types";

export function VehicleTable({ vehicles }: { vehicles: Vehicle[] }) {
  if (!vehicles.length) return <p>No vehicles yet. Seed the synthetic demo data from the CLI.</p>;
  return (
    <table>
      <thead><tr><th>Rego</th><th>Vehicle</th><th>Status</th><th>Odometer</th><th>Depot</th><th>Rego expiry</th></tr></thead>
      <tbody>
        {vehicles.map((v) => (
          <tr key={v.id}>
            <td>{v.registration}</td><td>{v.year} {v.make} {v.model}</td>
            <td><span className={`badge badge-${v.status}`}>{v.status}</span></td>
            <td>{v.odometer_km.toLocaleString("en-AU")} km</td><td>{v.depot}</td><td>{v.rego_expiry}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
