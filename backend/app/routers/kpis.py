from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..db import get_db
from .. import models

router = APIRouter(prefix="/api", tags=["kpis"])

ACTIVE_STATUSES = ["Active", "In Service"]          # her sheet: Active/In Service = 21 (Standby excluded)
OPEN_MOVE_STATUSES = ["Planned", "Approved", "In Transit"]   # her "Planned / Active Moves" = 20


def card(metric, value, target, status, note=None):
    return {"metric": metric, "value": value, "target": target, "status": status, "note": note}


@router.get("/kpis")
def kpis(db: Session = Depends(get_db)):
    """Dashboard KPIs — replicates her Dashboard sheet definitions exactly."""
    total_v = db.query(models.Vehicle).count()
    active = db.query(models.Vehicle).filter(models.Vehicle.status.in_(ACTIVE_STATUSES)).count()
    avail_pct = round(100 * active / total_v, 1) if total_v else 0
    # KPI Logic bands: >=90 green, 85-89 yellow, <85 red
    avail_status = "green" if avail_pct >= 90 else "yellow" if avail_pct >= 85 else "red"

    high_risk_v = db.query(models.Vehicle).filter(models.Vehicle.maintenance_risk == "High").count()
    avg_eff = db.query(func.avg(models.Vehicle.efficiency_score)).scalar() or 0

    open_moves = db.query(models.AssetMove).filter(models.AssetMove.status.in_(OPEN_MOVE_STATUSES)).count()
    critical_moves = db.query(models.AssetMove).filter(models.AssetMove.priority == "Critical").count()

    avail_power = db.query(models.PowerSource).filter(models.PowerSource.status == "Available").count()
    hr_power = db.query(models.PowerSource).filter(models.PowerSource.risk_level == "High").count()
    avail_water = db.query(models.WaterSource).filter(models.WaterSource.status == "Available").count()
    hr_water = db.query(models.WaterSource).filter(models.WaterSource.risk_level == "High").count()

    open_recs = db.query(models.Recommendation).count()

    fleet = [
        card("Total Vehicles", total_v, None, "gray"),
        card("Active / In Service", active, ">= 85% of fleet", avail_status, f"{avail_pct}% of fleet"),
        card("High Maint. Risk Vehicles", high_risk_v, "alert if > 5",
             "red" if high_risk_v > 5 else "green"),
        card("Avg Efficiency Score", round(avg_eff, 1), ">= 75",
             "green" if avg_eff >= 75 else "red"),
        card("Planned / Active Moves", open_moves, "review daily", "gray"),
        card("Critical Moves", critical_moves, "expedite",
             "red" if critical_moves > 0 else "green"),
    ]
    readiness = [
        card("Available Power Assets", avail_power, "maintain regional reserve",
             "yellow" if avail_power < 5 else "green"),
        card("High-Risk Power Assets", hr_power, "alert if > 3",
             "red" if hr_power > 3 else "green"),
        card("Available Water Assets", avail_water, "maintain regional reserve",
             "yellow" if avail_water < 5 else "green"),
        card("High-Risk Water Assets", hr_water, "alert if > 3",
             "red" if hr_water > 3 else "green"),
        card("Open Recommendations", open_recs, "prioritize high ROI", "gray"),
    ]
    return {"fleet": fleet, "readiness": readiness}


@router.get("/kpis/financial")
def financial(db: Session = Depends(get_db)):
    """Her Financial & Operations Summary block."""
    maint = db.query(func.sum(models.MaintenanceLog.total_cost)).scalar() or 0
    fuel = db.query(func.sum(models.FuelEnergy.total_cost)).scalar() or 0
    savings = db.query(func.sum(models.Recommendation.estimated_annual_savings)).scalar() or 0
    net_y1 = db.query(func.sum(models.Recommendation.net_year_1_impact)).scalar() or 0
    route_eff = db.query(func.avg(models.RouteEfficiency.route_efficiency_score)).scalar() or 0
    return [
        card("Maintenance Spend", round(maint), None, "gray", "6-month log"),
        card("Fuel/Energy Spend", round(fuel), None, "gray", "90-day records"),
        card("Est. Annual Savings", round(savings), None, "green", "from recommendations"),
        card("Net Year 1 Impact", round(net_y1), None, "green", "savings less implementation"),
        card("Avg Route Efficiency", round(route_eff), ">= 80",
             "green" if route_eff >= 80 else "yellow" if route_eff >= 75 else "red"),
    ]


@router.get("/kpis/regions")
def regions(db: Session = Depends(get_db)):
    """Her Region breakdown: vehicles + avg efficiency per region."""
    rows = (db.query(models.Vehicle.region,
                     func.count(models.Vehicle.vehicle_id),
                     func.avg(models.Vehicle.efficiency_score))
            .group_by(models.Vehicle.region).all())
    return [{"region": r, "vehicles": c, "avg_efficiency": round(e or 0, 1)} for r, c, e in rows]


@router.get("/kpis/executive")
def executive(db: Session = Depends(get_db)):
    """Her Executive Dashboard metrics — computed live from the Action Register."""
    actions = db.query(models.ActionRegister).all()
    open_actions = [a for a in actions if a.status not in ("Closed", "Completed")]
    today = datetime.now().date()
    week = today + timedelta(days=7)

    def due_soon(a):
        try:
            return today <= datetime.strptime(a.due_date, "%Y-%m-%d").date() <= week
        except (TypeError, ValueError):
            return False

    due_7 = sum(1 for a in open_actions if due_soon(a))
    crit_high = sum(1 for a in open_actions if a.priority == "High")
    red = sum(1 for a in open_actions if a.alert_level == "Red")
    savings = sum(a.savings_estimate or 0 for a in open_actions)
    closed = len(actions) - len(open_actions)
    steps = db.query(models.WorkflowStep).all()
    wf_health = round(100 * sum(1 for s in steps if (s.status or "").startswith("Act")) / len(steps)) if steps else 0

    return [
        card("Open Actions", len(open_actions), "<= 5",
             "green" if len(open_actions) <= 5 else "red"),
        card("Critical/High Priority", crit_high, "<= 2",
             "green" if crit_high <= 2 else "red"),
        card("Red Alerts", red, "0", "green" if red == 0 else "yellow" if red <= 2 else "red"),
        card("Actions Due Next 7 Days", due_7, "<= 6", "green" if due_7 <= 6 else "red"),
        card("Projected Savings", round(savings), ">= $25,000",
             "green" if savings >= 25000 else "yellow"),
        card("Closed Actions", closed, ">= 10/mo", "green" if closed >= 10 else "red"),
        card("Workflow Health Score", wf_health, ">= 85",
             "green" if wf_health >= 85 else "red"),
    ]
