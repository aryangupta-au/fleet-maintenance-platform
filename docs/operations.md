# Operations

## Run locally
```bash
PYTHONPATH=src python3 -m fleet --db fleet.db seed
PYTHONPATH=src python3 -m fleet --db fleet.db alerts --today 2025-12-25
PYTHONPATH=src python3 -m fleet --db fleet.db serve --port 8000
```

## Docker
```bash
docker compose up --build
curl http://127.0.0.1:8000/health
```
The container seeds synthetic demo data on first start and stores SQLite in a
named volume. Delete the volume to reset the demo.

## Backups (demo scale)
Stop the service and copy the SQLite file; that is the whole database. For a
real fleet this would move to managed PostgreSQL with point-in-time recovery —
not claimed or implemented here.

## Troubleshooting
- `ModuleNotFoundError: fleet` — run from the repo root with `PYTHONPATH=src`.
- Duplicate registration on re-seed — seed into a fresh database file.
- Dashboard cannot reach API — start the API on port 8000 first; Vite proxies `/api`.
