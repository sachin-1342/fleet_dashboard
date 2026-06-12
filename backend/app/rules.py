"""Rules engine v2 — deterministic, config-driven. No AI here, on purpose.

A rule = entity + list of conditions joined by OR/AND.
Condition kinds:
  numeric : ops lt/lte/gt/gte/eq           value is a number
  text    : ops eq/neq                     value is a string (case-insensitive)
  date    : op  within_days                value N -> field date falls within next N days
Run standalone: python -m app.rules
"""
import json
import operator as op
from datetime import datetime
from sqlalchemy.orm import Session
from . import models

NUM_OPS = {"lt": op.lt, "lte": op.le, "gt": op.gt, "gte": op.ge, "eq": op.eq}

ENTITY_MODEL = {
    "vehicles": (models.Vehicle, "vehicle_id"),
    "power_sources": (models.PowerSource, "asset_id"),
    "water_sources": (models.WaterSource, "asset_id"),
    "route_efficiency": (models.RouteEfficiency, "route_id"),
    "fuel_energy": (models.FuelEnergy, "record_id"),
    "asset_moves": (models.AssetMove, "move_id"),
    "recommendations": (models.Recommendation, "rec_id"),
}


def _parse_date(v):
    if v is None:
        return None
    s = str(v).strip()[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        return None


def check_condition(row, cond, now: datetime):
    """Returns (matched, evidence_string)."""
    value = getattr(row, cond["field"], None)
    if value is None:
        return False, None
    kind = cond.get("kind", "numeric")

    if kind == "numeric":
        try:
            v = float(value)
        except (TypeError, ValueError):
            return False, None
        if NUM_OPS[cond["op"]](v, float(cond["value"])):
            return True, f"{cond['field']}={v:g} ({cond['op']} {cond['value']})"
        return False, None

    if kind == "text":
        match = str(value).strip().lower() == str(cond["value"]).strip().lower()
        if cond["op"] == "neq":
            match = not match
        if match:
            return True, f"{cond['field']}='{value}'"
        return False, None

    if kind == "date" and cond["op"] == "within_days":
        d = _parse_date(value)
        if d is None:
            return False, None
        days = (d - now).days
        if 0 <= days <= int(cond["value"]):
            return True, f"{cond['field']}={d.date()} (in {days}d, limit {cond['value']}d)"
        return False, None

    return False, None


def run_rules(db: Session, now: datetime | None = None):
    """Evaluate every active rule. Clears previous 'new' alerts and regenerates."""
    now = now or datetime.now()
    db.query(models.Alert).filter(models.Alert.status == "new").delete()
    created = []

    for rule in db.query(models.Rule).filter(models.Rule.active == True).all():  # noqa: E712
        if rule.entity not in ENTITY_MODEL:
            continue
        Model, pk = ENTITY_MODEL[rule.entity]
        conditions = json.loads(rule.conditions)
        combine = any if rule.logic == "or" else all

        for row in db.query(Model).all():
            results = [check_condition(row, c, now) for c in conditions]
            if combine(matched for matched, _ in results):
                evidence = "; ".join(e for matched, e in results if matched and e)
                alert = models.Alert(
                    rule_name=rule.name, entity=rule.entity,
                    asset_id=getattr(row, pk),
                    field=evidence or rule.name, value=None, threshold=None,
                    severity=rule.severity, message=rule.message, owner=rule.owner)
                db.add(alert)
                created.append(alert)
    db.commit()
    return created


if __name__ == "__main__":
    from .db import SessionLocal
    db = SessionLocal()
    alerts = run_rules(db)
    by_sev = {}
    for a in alerts:
        by_sev[a.severity] = by_sev.get(a.severity, 0) + 1
    print(f"{len(alerts)} alerts {by_sev}")
    for a in alerts[:20]:
        print(f"  [{a.severity.upper():6}] {a.asset_id} | {a.rule_name} | {a.field}")
    db.close()
