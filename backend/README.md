# Rhea — Phase 1 Local Starter

Fleet ops intelligence platform. FastAPI + SQLite (swap to Postgres via DATABASE_URL).
Client's synthetic data pre-extracted to `data/*.csv`. Her workflow decision rules
seeded as config in the `rules` table — NOT hardcoded.

## Run it

```bash
pip install -r requirements.txt
python -m app.ingest        # create DB + seed 400 rows of synthetic data + 8 rules
python -m app.rules         # run rules engine once (writes alerts)
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs

## Endpoints

- GET  /api/kpis            — exec KPI cards (value/target/red-yellow-green)
- GET  /api/vehicles        — 30 vehicles  (also /api/vehicles/{id})
- GET  /api/power           — 20 power assets (also /api/power/{id}, accepts P-014 or PWR-014)
- GET  /api/water           — 20 water assets
- GET  /api/moves /api/maintenance /api/routes
- GET  /api/alerts?severity=red
- POST /api/alerts/run      — re-run rules engine
- GET  /api/rules           — the threshold config (her workflow rules)

## Proof points already working

- PWR-014 @ 43% → red alert "below 45% dispatch threshold" (her exact example)
- ID normalization: P-014 → PWR-014 (her two files disagree; ingest fixes it)
- Rules are DB config — edit a threshold, re-run, alerts change. No code change.

## Architecture notes

- app/ingest.py  = mini adapter pattern (source → normalize → canonical tables)
- app/rules.py   = deterministic brain (no AI, auditable)
- Next: /api/chat with Mistral (SQL tool-calling + citations), React dashboard, history snapshots

## Swap to Postgres later

Create `.env`:
```
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/rhea
```
