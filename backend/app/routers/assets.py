from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from .. import models

router = APIRouter(prefix="/api", tags=["assets"])

def rows(q):
    return [{c.key: getattr(r, c.key) for c in r.__mapper__.column_attrs} for r in q]

@router.get("/vehicles")
def vehicles(db: Session = Depends(get_db)):
    return rows(db.query(models.Vehicle).all())

@router.get("/vehicles/{vid}")
def vehicle(vid: str, db: Session = Depends(get_db)):
    v = db.get(models.Vehicle, vid)
    if not v:
        raise HTTPException(404, "vehicle not found")
    return rows([v])[0]

@router.get("/power")
def power(db: Session = Depends(get_db)):
    return rows(db.query(models.PowerSource).all())

@router.get("/power/{aid}")
def power_one(aid: str, db: Session = Depends(get_db)):
    from ..ingest import norm_id
    a = db.get(models.PowerSource, norm_id(aid))
    if not a:
        raise HTTPException(404, "power asset not found")
    return rows([a])[0]

@router.get("/water")
def water(db: Session = Depends(get_db)):
    return rows(db.query(models.WaterSource).all())

@router.get("/moves")
def moves(db: Session = Depends(get_db)):
    return rows(db.query(models.AssetMove).all())

@router.get("/maintenance")
def maintenance(db: Session = Depends(get_db)):
    return rows(db.query(models.MaintenanceLog).all())

@router.get("/routes")
def routes(db: Session = Depends(get_db)):
    return rows(db.query(models.RouteEfficiency).all())

@router.get("/actions")
def actions(db: Session = Depends(get_db)):
    return rows(db.query(models.ActionRegister).all())

@router.get("/recommendations")
def recommendations(db: Session = Depends(get_db)):
    return rows(db.query(models.Recommendation).all())

@router.get("/workflow")
def workflow(db: Session = Depends(get_db)):
    return rows(db.query(models.WorkflowStep).order_by(models.WorkflowStep.step).all())

@router.get("/kpi-definitions")
def kpi_definitions(db: Session = Depends(get_db)):
    return rows(db.query(models.KpiDefinition).all())
