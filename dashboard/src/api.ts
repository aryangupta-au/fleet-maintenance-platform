import type { Alert, FleetSummary, Vehicle } from "./types";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Request failed: ${response.status} ${path}`);
  return (await response.json()) as T;
}
export const fetchVehicles = () =>
  getJson<{ vehicles: Vehicle[] }>("/api/vehicles").then((d) => d.vehicles);
export const fetchAlerts = (withinDays = 30) =>
  getJson<{ alerts: Alert[] }>(`/api/alerts?within=${withinDays}`).then((d) => d.alerts);
export const fetchSummary = () => getJson<FleetSummary>("/api/analytics");
