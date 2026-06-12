"""Conversational Q&A — the two-lane retrieval pattern.

SQL lane (exact facts): asset IDs detected in the question -> full rows fetched.
Vector lane (knowledge): pgvector/cosine search over workflow docs, KPI defs, rules.
Both injected into the prompt; the LLM answers with citations. It never invents data.
"""
import json
import re
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from .. import models
from . import llm, rag

SYSTEM = (
    "You are Tenet, the operations intelligence assistant for a fleet operations company. "
    "Answer the user's question using ONLY the structured data and knowledge context provided. "
    "Reference asset IDs and concrete numbers. If asked for a recommendation, reason over the "
    "data (levels, readiness, distance, open moves, decision rules) and give a clear answer "
    "with the rationale. If the context does not contain the answer, say so plainly — never invent data. "
    "Keep answers under 200 words. Plain text, no markdown headers."
)

ID_PATTERNS = re.compile(r"\b(?:VH|PWR|P|WTR|W|MV|RT|REC|A|FL|LOG)-\d+\b", re.I)


def _norm(raw: str) -> list[str]:
    """P-014 -> PWR-014, W-006 -> WTR-006 (her files use both short and long forms)."""
    raw = raw.upper()
    out = {raw}
    if raw.startswith("P-"):
        out.add("PWR-" + raw.split("-", 1)[1])
    if raw.startswith("W-"):
        out.add("WTR-" + raw.split("-", 1)[1])
    return list(out)


def _rows(q, fields):
    return [{f: getattr(r, f, None) for f in fields} for r in q]


def gather_structured(db: Session, question: str) -> dict:
    ids = set()
    for m in ID_PATTERNS.findall(question):
        ids.update(_norm(m))
    ctx = {}
    if ids:
        ctx["power_assets"] = _rows(
            db.query(models.PowerSource).filter(models.PowerSource.asset_id.in_(ids)),
            ["asset_id", "power_type", "capacity_kw", "current_location", "status",
             "level_pct", "readiness_pct", "risk_level", "next_inspection", "notes"])
        ctx["water_assets"] = _rows(
            db.query(models.WaterSource).filter(models.WaterSource.asset_id.in_(ids)),
            ["asset_id", "asset_type", "capacity_gal", "current_location", "status",
             "water_quality", "fill_pct", "next_sanitization", "pump_health_pct", "risk_level"])
        ctx["vehicles"] = _rows(
            db.query(models.Vehicle).filter(models.Vehicle.vehicle_id.in_(ids)),
            ["vehicle_id", "vehicle_type", "current_location", "status", "fuel_type",
             "maintenance_risk", "next_service_due", "utilization", "idle_hours_mo", "efficiency_score"])
        ctx["moves"] = _rows(
            db.query(models.AssetMove).filter(
                (models.AssetMove.move_id.in_(ids)) | (models.AssetMove.asset_id.in_(ids))),
            ["move_id", "asset_id", "from_location", "to_location", "priority",
             "status", "move_date", "distance_miles", "estimated_move_cost"])
        ctx["actions"] = _rows(
            db.query(models.ActionRegister).filter(models.ActionRegister.action_id.in_(ids)),
            ["action_id", "source_kpi", "alert_level", "issue", "owner",
             "due_date", "priority", "status", "expected_impact", "savings_estimate"])     
        ctx["alerts_for_assets"] = _rows(
            db.query(models.Alert).filter(models.Alert.asset_id.in_(ids),
                                          models.Alert.status == "new"),
            ["asset_id", "rule_name", "severity", "field", "message", "owner"])
        ctx = {k: v for k, v in ctx.items() if v}

    # always include a small ops snapshot
    total_v = db.query(models.Vehicle).count() or 1
    active = db.query(models.Vehicle).filter(models.Vehicle.status.in_(["Active", "In Service"])).count()
    ctx["snapshot"] = {
        "as_of": datetime.now().isoformat(timespec="seconds"),
        "vehicle_availability_pct": round(100 * active / total_v, 1),
        "red_alerts": db.query(models.Alert).filter(models.Alert.severity == "red",
                                                    models.Alert.status == "new").count(),
        "available_power_assets": db.query(models.PowerSource)
            .filter(models.PowerSource.status == "Available").count(),
        "avg_power_level_pct": round(db.query(func.avg(models.PowerSource.level_pct)).scalar() or 0, 1),
    }
    return ctx


def ask(db: Session, question: str) -> dict:
    structured = gather_structured(db, question)
    try:
        knowledge = rag.search(db, question, k=4)
    except Exception:
        knowledge = []  # corpus not indexed yet — chat still works on structured data

    prompt = (
        f"Question: {question}\n\n"
        f"STRUCTURED DATA (live, authoritative):\n{json.dumps(structured, default=str)}\n\n"
        f"KNOWLEDGE CONTEXT (workflow docs, KPI definitions, decision rules):\n"
        f"{json.dumps(knowledge, default=str)}\n\n"
        f"Answer the question."
    )
    answer = llm.complete(prompt, SYSTEM)

    sources = []
    for key in ("power_assets", "water_assets", "vehicles", "moves"):
        for row in structured.get(key, []):
            rid = row.get("asset_id") or row.get("vehicle_id") or row.get("move_id")
            sources.append({"type": key, "id": rid})
    for kc in knowledge:
        sources.append({"type": kc["source"], "id": kc["ref_id"]})
    return {"answer": answer, "sources": sources}
