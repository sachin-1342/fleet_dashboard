from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from .. import models
from ..rules import run_rules

router = APIRouter(prefix="/api", tags=["alerts"])

@router.get("/alerts")
def alerts(severity: str | None = None, db: Session = Depends(get_db)):
    q = db.query(models.Alert)
    if severity:
        q = q.filter(models.Alert.severity == severity)
    return [{c.key: getattr(a, c.key) for c in a.__mapper__.column_attrs} for a in q.all()]

@router.post("/alerts/run")
def trigger_rules(db: Session = Depends(get_db)):
    """Manually trigger the rules engine (in prod this runs on every data sync)."""
    created = run_rules(db)
    return {"alerts_created": len(created),
            "red": sum(1 for a in created if a.severity == "red"),
            "yellow": sum(1 for a in created if a.severity == "yellow")}

@router.get("/rules")
def list_rules(db: Session = Depends(get_db)):
    return [{c.key: getattr(r, c.key) for c in r.__mapper__.column_attrs}
            for r in db.query(models.Rule).all()]
