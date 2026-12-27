# Fleet Maintenance Platform

![Fleet Maintenance Platform banner](assets/banner.svg)

A company-style fleet operations platform for tracking vehicles, drivers,
fuel, scheduled servicing, work orders, parts inventory, defects and
compliance (registration, insurance, service-due and licence alerts) — with
cost analytics per vehicle, CSV import with quarantine, HTML/JSON reporting
and a full audit log.

Built by **Aryan Gupta** as a portfolio project. **All sample data is
synthetic/fictional** — no real people, vehicles, businesses, statistics or
client claims. Australian English throughout; costs are in AUD.

![Dashboard mockup with synthetic data](assets/dashboard-mockup.svg)

## Features

- **Vehicles** — registration validation/normalisation, status lifecycle
  (active / maintenance / retired), odometer guard (never goes backwards),
  search and depot/status filtering.
- **Drivers** — licence classes (C, LR, MR, HR, HC, MC, R), licence expiry
  status (valid / expiring soon / expired) and a `can_drive` check.
- **Fuel & odometer logs** — increasing-odometer enforcement, total cost,
  per-fill consumption in **L/100 km**, **cost per km**, and averages that
  correctly exclude the baseline fill.
- **Scheduled maintenance** — due by kilometres **or** date, whichever comes
  first; `ok / due_soon / overdue` status; completing a service rolls the
  schedule forward.
- **Work orders** — priority, labour + parts costing, a strict state machine
  (`open → in_progress → completed`, or `cancelled`), overdue listing.
- **Parts inventory** — SKU uniqueness, stock adjustments that cannot go
  negative, reorder levels and reorder suggestions with estimated cost.
- **Defect reporting** — minor/major/critical severity; an open critical
  defect makes the vehicle not roadworthy until resolved.
- **Compliance alerts** — rego, insurance, service-due and driver licence
  alerts in one sorted feed with critical/warning severity.
- **Cost analytics** — fuel + maintenance cost per vehicle, cost per km,
  most-expensive vehicles, highest consumption, fleet summary.
- **CSV import with quarantine** — bad or duplicate rows are collected with
  reasons instead of aborting the whole import.
- **Reporting** — JSON and self-contained HTML reports (output escaped).
- **Audit log** — every create, status change and stock adjustment is recorded.
- **REST API + CLI + React/TypeScript dashboard source** over one shared
  service layer, so business rules live in exactly one place.

## Architecture

![Architecture diagram](assets/architecture.svg)

```
dashboard/ (React + TypeScript)  --HTTP/JSON-->  src/fleet/api.py
src/fleet/cli.py  ---------------------------->  service layer
tests/ (unittest) ---------------------------->  service layer
service layer: vehicles, drivers, fuel, maintenance, work_orders,
               parts, defects, compliance, analytics, importer, reporting
src/fleet/db.py (SQLite) + sql/schema.sql + sql/queries.sql
```

See [docs/architecture.md](docs/architecture.md), [docs/api.md](docs/api.md)
and [docs/operations.md](docs/operations.md).

## Tech stack

| Layer | Technology |
|---|---|
| Core / API / CLI | Python 3.11+ **standard library only** (`http.server`, `sqlite3`, `argparse`, `csv`) |
| Database | SQLite, explicit SQL schema + reporting queries in `sql/` |
| Dashboard | TypeScript + React + Vite (source in `dashboard/`) |
| Tests | `unittest` (70 tests, no third-party runner needed) |
| Packaging | `pyproject.toml`, Dockerfile, docker-compose |
| CI | GitHub Actions workflow in `.github/workflows/ci.yml` |

The Python core deliberately has **zero dependencies**: it runs anywhere
Python 3.11+ runs, with nothing to install.

## Setup

```bash
# 1. Seed synthetic demo data and print a report (no installs needed)
PYTHONPATH=src python3 -m fleet --db fleet.db seed
PYTHONPATH=src python3 -m fleet --db fleet.db alerts --today 2025-12-25
PYTHONPATH=src python3 -m fleet --db fleet.db report --today 2025-12-25
PYTHONPATH=src python3 -m fleet --db fleet.db report --format html > report.html

# 2. Or run the REST API
PYTHONPATH=src python3 -m fleet --db fleet.db serve --port 8000
curl http://127.0.0.1:8000/health
curl "http://127.0.0.1:8000/api/alerts?today=2025-12-25&within=30"

# 3. Dashboard (optional, needs Node)
cd dashboard && npm install && npm run dev   # Vite proxies /api to :8000

# 4. Docker (seeds synthetic data on first start)
docker compose up --build
```

## CLI

```
fleet --db fleet.db init
fleet --db fleet.db seed
fleet --db fleet.db list-vehicles
fleet --db fleet.db add-vehicle FLT777 Toyota Corolla 2023 \
    --rego-expiry 2026-06-01 --insurance-expiry 2026-06-01
fleet --db fleet.db alerts --today 2025-12-25 --within 30
fleet --db fleet.db report --today 2025-12-25 [--format html]
fleet --db fleet.db serve --host 127.0.0.1 --port 8000
```

## REST API (summary)

`GET /health` · `GET/POST /api/vehicles` · `GET /api/vehicles/{id}` ·
`GET/POST /api/drivers` · `POST /api/fuel` · `GET /api/alerts` ·
`GET /api/analytics` · `GET /api/parts/low-stock` · `POST /api/defects` ·
`POST /api/work-orders` · `GET /api/report`

Status codes: 200 ok, 201 created, 400 validation, 404 not found,
409 conflict (duplicate registration/licence/SKU). Full reference:
[docs/api.md](docs/api.md).

## Project structure

```
src/fleet/      layered Python package (models, validation, services, api, cli)
dashboard/      TypeScript/React dashboard source (components, api client, types)
sql/            schema.sql (constraints/indexes) + queries.sql (reporting)
tests/          unittest suite grouped by domain
docs/           architecture, API and operations guides
assets/         original SVG banner, architecture diagram, dashboard mockup
data/           synthetic sample CSVs (including one deliberately bad row)
scripts/        run_demo.py — in-memory seeded report
```

## Testing

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The suite (70 tests) covers vehicle/driver validation, fuel consumption and
cost-per-km maths, whichever-comes-first servicing, the work-order state
machine, parts reorder logic, defect roadworthiness, compliance alerting,
analytics, CSV quarantine, the REST routing layer, CLI flows and reporting.
Tests use in-memory SQLite and fixed dates, so they are deterministic.

## Sample data

`fleet seed` and `data/*.csv` contain invented vehicles (FLT101, FLT202,
FLT303), invented people (Alex Sample, Jamie Example) and invented costs.
They exist only to demonstrate the software. The sample vehicle CSV includes
one deliberately invalid row to demonstrate import quarantine.

## What I learned

- Modelling "due by km or date, whichever first" as a single status function
  keeps compliance alerts, the API and the dashboard consistent.
- Fuel consumption maths has a classic trap: the first fill is a baseline,
  not consumption. Excluding it makes L/100 km and cost/km honest.
- Quarantining bad CSV rows with reasons beats failing the whole import —
  real operational data is messy.
- A framework-free core (stdlib HTTP + SQLite) forces clean layering: the
  CLI, API and tests all exercise the same services.
- State machines (work orders) and guards (odometer, stock, roadworthiness)
  are cheap to add early and prevent whole classes of bad data.

## Honest limits

- Portfolio/demo build: **no authentication or authorisation** — do not expose
  the API publicly as-is.
- Single-process SQLite; no multi-tenancy, telematics/GPS feed, notifications,
  or real registration/insurance integrations.
- Dashboard is TypeScript/React **source**; it needs `npm install` locally
  and was not deployed as part of this repository.
- Compliance rules (alert windows, licence classes, roadworthiness rule) are
  sensible demo rules, not legal advice or a substitute for official checks.
- All data is synthetic; no performance, savings or customer claims are made.

## Licence

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Aryan Gupta.
