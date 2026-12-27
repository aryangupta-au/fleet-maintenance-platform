# REST API

Base URL (local): `http://127.0.0.1:8000`. JSON in, JSON out. No auth in this
portfolio build — do not expose it publicly as-is.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/api/vehicles?status=active&depot=...` | List/filter vehicles |
| POST | `/api/vehicles` | Create vehicle |
| GET | `/api/vehicles/{id}` | One vehicle |
| GET | `/api/drivers` | List drivers |
| POST | `/api/drivers` | Create driver |
| POST | `/api/fuel` | Add a fuel log |
| GET | `/api/alerts?today=YYYY-MM-DD&within=30` | Compliance alerts |
| GET | `/api/analytics` | Fleet cost summary |
| GET | `/api/parts/low-stock` | Reorder suggestions |
| POST | `/api/defects` | Report a defect |
| POST | `/api/work-orders` | Create a work order |
| GET | `/api/report?today=YYYY-MM-DD` | Full JSON report |

Status codes: `200` ok, `201` created, `400` validation, `404` not found,
`409` conflict (duplicate registration/licence/SKU).

Example:
```bash
curl -X POST http://127.0.0.1:8000/api/vehicles -H 'Content-Type: application/json' -d '{
  "registration":"FLT101","make":"Toyota","model":"Hilux","year":2022,
  "rego_expiry":"2026-02-14","insurance_expiry":"2026-03-01"}'
```
