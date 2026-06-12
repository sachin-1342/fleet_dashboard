# Rhea — Phase 1 Full Demo (Postgres + pgvector + AI)

backend/ FastAPI · Postgres+pgvector (SQLite fallback) · rules engine · AI advisor · RAG chat
frontend/ React dashboard: exec view, KPIs, alerts, AI recs, Ask Rhea chat

## Full demo setup (Windows PowerShell)

### 1. Postgres + pgvector (Docker Desktop running)
```powershell
docker compose up -d
```

### 2. Backend
```powershell
cd backend
Copy-Item .env.example .env
notepad .env    # set GEMINI_API_KEY; keep DATABASE_URL for Postgres (delete the line for SQLite)
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
py -m app.ingest               # seed data + rules
py -m app.rules                # run rules engine
py -m app.services.rag         # embed knowledge corpus (needs GEMINI_API_KEY; ~34 chunks)
py -m uvicorn app.main:app --reload
```

### 3. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Dashboard: http://127.0.0.1:5173

## Demo script (her acceptance examples)
1. Exec view + KPI sections — numbers match her workbook exactly
2. Rule Alerts — PWR-014 red (43% < 45% dispatch threshold), water quality holds, PM escalations
3. AI Recommendations → Generate — LLM groups alerts into actions, full audit (provider/model/context)
4. Ask Rhea: "What is the power status of PWR-014?" → live answer + source pills
5. Ask Rhea: "Should we move power from PWR-014 to Site C?" → reasons over level, rules, open moves
6. Settings story: edit rules table threshold, rerun — no code change (core-technology proof)

## Architecture
- Two-lane retrieval: SQL lane (asset IDs in question → exact rows) + vector lane
  (pgvector cosine over workflow steps, KPI definitions, decision rules, recommendations)
- Provider layer: LLM_PROVIDER=gemini|mistral (.env) — same code, multi-AI requirement
- Embeddings: Gemini free tier (gemini-embedding-001, 768d) for pilot
- On SQLite, vector search falls back to in-memory cosine (same API)
