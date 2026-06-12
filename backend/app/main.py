from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .db import Base, engine
from .routers import assets, alerts, kpis, ai, chat

Base.metadata.create_all(engine)

app = FastAPI(title="Rhea — Fleet Ops Intelligence (Phase 1)", version="0.1.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(assets.router)
app.include_router(alerts.router)
app.include_router(kpis.router)
app.include_router(ai.router)
app.include_router(chat.router)

@app.get("/")
def root():
    return {"app": "Rhea", "phase": 1, "docs": "/docs",
            "endpoints": ["/api/kpis", "/api/vehicles", "/api/power", "/api/water",
                          "/api/moves", "/api/maintenance", "/api/routes",
                          "/api/alerts", "/api/alerts/run (POST)", "/api/rules"]}
