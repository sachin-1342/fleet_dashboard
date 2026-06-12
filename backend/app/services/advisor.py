"""AI Advisor — Phase 1 recommendation agent (analyze & report only).

Pattern: rules engine finds breaches (deterministic) -> advisor hands the breached
assets + their data + her decision rules to the LLM -> LLM writes recommendations
in plain English with evidence references -> stored with full audit trail.
The LLM never computes thresholds. It only explains and prioritizes.
"""
import json
from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, Session
from ..db import Base
from .. import models
from . import llm

SYSTEM = (
    "You are Rhea, a fleet operations analyst. You receive alert data and asset records "
    "from a fleet monitoring system. Write specific, actionable recommendations. "
    "Reference asset IDs explicitly. Be concise and operational, not generic. "
    "Respond ONLY with a JSON array, no markdown, no preamble. Each item: "
    '{"title": str, "recommendation": str, "asset_ids": [str], "severity": "red|yellow", '
    '"category": str, "rationale": str}'
)


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String)
    recommendation: Mapped[str] = mapped_column(Text)
    asset_ids: Mapped[str] = mapped_column(Text)          # JSON list — evidence links
    severity: Mapped[str] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
    rationale: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String)          # audit: which LLM
    model: Mapped[str] = mapped_column(String)
    context_digest: Mapped[str | None] = mapped_column(Text)  # audit: what data it saw
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


def _row_dict(r, fields):
    return {f: getattr(r, f, None) for f in fields}


def build_context(db: Session, max_alerts: int = 25) -> dict:
    """Red alerts first, plus the full records of every implicated asset."""
    all_alerts = db.query(models.Alert).filter(models.Alert.status == "new").all()
    all_alerts.sort(key=lambda a: {"red": 0, "yellow": 1, "info": 2}.get(a.severity, 9))
    # per-entity cap so one noisy entity (e.g. 52 vehicle PM alerts) can't crowd out the rest
    per_entity_cap = max(3, max_alerts // 4)
    by_entity: dict[str, list] = {}
    for a in all_alerts:
        by_entity.setdefault(a.entity, [])
        if len(by_entity[a.entity]) < per_entity_cap:
            by_entity[a.entity].append(a)
    alerts = [a for grp in by_entity.values() for a in grp][:max_alerts]

    asset_ids = {a.asset_id for a in alerts}
    power = [_row_dict(p, ["asset_id", "power_type", "capacity_kw", "current_location",
                           "status", "level_pct", "readiness_pct", "risk_level", "notes"])
             for p in db.query(models.PowerSource).filter(models.PowerSource.asset_id.in_(asset_ids))]
    water = [_row_dict(w, ["asset_id", "asset_type", "current_location", "status",
                           "water_quality", "fill_pct", "next_sanitization", "risk_level"])
             for w in db.query(models.WaterSource).filter(models.WaterSource.asset_id.in_(asset_ids))]
    vehicles = [_row_dict(v, ["vehicle_id", "vehicle_type", "current_location", "status",
                              "maintenance_risk", "next_service_due", "idle_hours_mo", "efficiency_score"])
                for v in db.query(models.Vehicle).filter(models.Vehicle.vehicle_id.in_(asset_ids))]
    moves = [_row_dict(m, ["move_id", "asset_id", "from_location", "to_location",
                           "priority", "status", "move_date"])
             for m in db.query(models.AssetMove).filter(models.AssetMove.move_id.in_(asset_ids))]
    rules = [{"name": r.name, "entity": r.entity, "logic": r.logic,
              "conditions": json.loads(r.conditions), "action": r.message}
             for r in db.query(models.Rule).filter(models.Rule.active == True).all()]  # noqa: E712

    return {
        "as_of": datetime.now().isoformat(timespec="seconds"),
        "alerts": [{"asset_id": a.asset_id, "rule": a.rule_name, "severity": a.severity,
                    "evidence": a.field, "owner": a.owner} for a in alerts],
        "assets": {"power": power, "water": water, "vehicles": vehicles, "moves": moves},
        "decision_rules": rules,
    }


def generate(db: Session, max_recommendations: int = 6) -> list[AIRecommendation]:
    context = build_context(db)
    prompt = (
        f"Current operational data:\n{json.dumps(context, default=str)}\n\n"
        f"Produce at most {max_recommendations} recommendations. Group related alerts "
        f"(e.g. many vehicles overdue for service = one recommendation). "
        f"Prioritize red severity and safety issues."
    )
    items = llm.complete_json(prompt, SYSTEM)
    if isinstance(items, dict):
        items = [items]

    from ..config import settings
    model_name = settings.gemini_model if settings.llm_provider == "gemini" else settings.mistral_model
    db.query(AIRecommendation).delete()  # regenerate fresh each run
    out = []
    for it in items[:max_recommendations]:
        rec = AIRecommendation(
            title=str(it.get("title", ""))[:200],
            recommendation=str(it.get("recommendation", "")),
            asset_ids=json.dumps(it.get("asset_ids", [])),
            severity=it.get("severity", "yellow"),
            category=it.get("category"),
            rationale=it.get("rationale"),
            provider=settings.llm_provider, model=model_name,
            context_digest=f"{len(context['alerts'])} alerts as of {context['as_of']}")
        db.add(rec)
        out.append(rec)
    db.commit()
    return out
