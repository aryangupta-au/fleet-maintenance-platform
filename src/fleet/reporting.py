from __future__ import annotations
import html, json
from .analytics import AnalyticsService
from .compliance import ComplianceService
from .utils import today_iso

def build_report(db, today=None, within_days=30):
    analytics, compliance = AnalyticsService(db), ComplianceService(db)
    return {"generated_for": today_iso(today), "data_note": "Synthetic/fictional sample data only.",
        "summary": analytics.fleet_summary(),
        "compliance": compliance.summary(today, within_days),
        "alerts": compliance.alerts(today, within_days),
        "most_expensive": analytics.most_expensive(),
        "highest_consumption": analytics.highest_consumption()}

def report_json(db, today=None, within_days=30):
    return json.dumps(build_report(db, today, within_days), indent=2)

def render_html(db, today=None, within_days=30):
    report = build_report(db, today, within_days)
    s = report["summary"]
    alert_rows = "".join(
        f"<tr><td>{html.escape(str(a['type']))}</td><td>{html.escape(str(a['label']))}</td>"
        f"<td>{html.escape(str(a['due_date']))}</td><td>{a['days_remaining']}</td>"
        f"<td>{html.escape(str(a['severity']))}</td></tr>" for a in report["alerts"]) or \
        "<tr><td colspan='5'>No alerts in window.</td></tr>"
    cost_rows = "".join(
        f"<tr><td>{html.escape(str(c['registration']))}</td><td>${c['fuel_cost']:.2f}</td>"
        f"<td>${c['maintenance_cost']:.2f}</td><td>${c['total_cost']:.2f}</td></tr>"
        for c in report["most_expensive"])
    return f"""<!DOCTYPE html><html lang="en-AU"><head><meta charset="utf-8">
<title>Fleet report {html.escape(report['generated_for'])}</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;color:#17202a}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ccd;padding:.4rem .7rem;text-align:left}}</style></head><body>
<h1>Fleet Maintenance Report</h1><p>{html.escape(report['data_note'])}</p>
<p>Vehicles: {s['vehicles']} (active {s['active']}) · Total cost: ${s['total_cost']:.2f} ·
Open defects: {s['open_defects']} · Open work orders: {s['open_work_orders']}</p>
<h2>Compliance alerts</h2><table><tr><th>Type</th><th>Label</th><th>Due</th><th>Days</th><th>Severity</th></tr>{alert_rows}</table>
<h2>Most expensive vehicles</h2><table><tr><th>Rego</th><th>Fuel</th><th>Maintenance</th><th>Total</th></tr>{cost_rows}</table>
</body></html>"""
