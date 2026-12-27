# Architecture

## Overview
The platform is a layered, dependency-free Python core with a TypeScript/React
dashboard source tree. The same service layer backs the CLI, the REST API and
the test suite, so business rules live in exactly one place.

```
dashboard/ (React + TypeScript)  --HTTP/JSON-->  src/fleet/api.py
src/fleet/cli.py  ---------------------------->  service layer
tests/ (unittest) ---------------------------->  service layer
service layer: vehicles, drivers, fuel, maintenance, work_orders,
               parts, defects, compliance, analytics, importer, reporting
src/fleet/db.py (SQLite) + sql/schema.sql + sql/queries.sql
```

## Design decisions
- **Stdlib only core.** No pip installs are needed to run the API, CLI or tests,
  which keeps the project reproducible anywhere Python 3.11+ runs.
- **Services over ORM.** Each domain module owns its validation, state rules and
  audit logging; SQL stays explicit and readable in `sql/`.
- **Whichever-comes-first servicing.** A schedule is due when either the
  kilometre interval or the day interval is reached, matching real fleet practice.
- **Quarantine, don't abort.** CSV imports collect bad rows with reasons so one
  typo never blocks a whole file.
- **Audit everything mutating.** Creates, status changes and stock adjustments
  write to `audit_log`.

## Data model
Vehicles, drivers, fuel logs, maintenance schedules, work orders, parts,
defects and audit log. See `sql/schema.sql` for constraints and indexes, and
`sql/queries.sql` for reporting queries. The schema is SQLite dialect and ports
to PostgreSQL with identity/timestamptz substitutions.

## Honest limits
Single-process demo: no authentication, no multi-tenancy, no telematics/GPS
feed, and the dashboard is source-only until `npm install` is run locally.
All sample data is synthetic/fictional.
