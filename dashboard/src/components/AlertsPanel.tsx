import type { Alert } from "../types";

export function AlertsPanel({ alerts }: { alerts: Alert[] }) {
  if (!alerts.length) return <p>No compliance alerts in the selected window.</p>;
  return (
    <ul className="alerts">
      {alerts.map((a, i) => (
        <li key={`${a.type}-${a.entity_id}-${i}`} className={`alert alert-${a.severity}`}>
          <strong>{a.type}</strong> — {a.label}
          {a.service_type ? ` (${a.service_type})` : ""}: due {a.due_date}
          {" "}({a.days_remaining < 0 ? `${Math.abs(a.days_remaining)} days overdue` : `${a.days_remaining} days left`})
        </li>
      ))}
    </ul>
  );
}
