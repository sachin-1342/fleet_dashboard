"""Ingest layer — loads the synthetic data CSVs into the DB.
This is the mini version of the adapter pattern: source → normalize → canonical tables.
Run: python -m app.ingest
"""
import csv
from pathlib import Path
from .db import Base, engine, SessionLocal
from . import models

DATA = Path(__file__).resolve().parent.parent / "data"


def norm_id(raw: str | None) -> str | None:
    """Canonical asset IDs. Client files mix 'P-014' and 'PWR-014' — normalize here."""
    if not raw:
        return raw
    raw = str(raw).strip()
    if raw.upper().startswith("P-"):
        return "PWR-" + raw.split("-", 1)[1]
    return raw


def fnum(v):
    if v in (None, ""):
        return None
    try:
        return float(str(v).replace("%", "").replace("$", "").replace(",", ""))
    except ValueError:
        return None


def inum(v):
    f = fnum(v)
    return int(f) if f is not None else None


def load_csv(name):
    with open(DATA / f"{name}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# column-map per source = the "mapping config" idea, in miniature
def seed(db):
    for r in load_csv("vehicles"):
        db.merge(models.Vehicle(
            vehicle_id=r["vehicle_id"], vin=r.get("vin"), vehicle_type=r.get("vehicle_type"),
            region=r.get("region"), home_base=r.get("home_base"), current_location=r.get("current_location"),
            assigned_driver=r.get("assigned_driver"), fuel_type=r.get("fuel_type"),
            year=inum(r.get("year")), mileage=inum(r.get("mileage")), status=r.get("status"),
            telematics_health=fnum(r.get("telematics_health")), utilization=fnum(r.get("utilization")),
            idle_hours_mo=fnum(r.get("idle_hours_mo")), downtime_days=fnum(r.get("downtime_days")),
            last_service=r.get("last_service"), next_service_due=r.get("next_service_due"),
            maintenance_risk=r.get("maintenance_risk"), efficiency_score=fnum(r.get("efficiency_score")),
            notes=r.get("notes")))

    for r in load_csv("power_sources"):
        db.merge(models.PowerSource(
            asset_id=norm_id(r["power_asset_id"]), power_type=r.get("power_type"),
            capacity_kw=fnum(r.get("capacity_kw")), runtime_hours=fnum(r.get("runtime_hours")),
            region=r.get("region"), current_location=r.get("current_location"),
            assigned_vehicle=r.get("assigned_vehicle"), status=r.get("status"),
            level_pct=fnum(r.get("fuel_battery_level")), last_inspection=r.get("last_inspection"),
            next_inspection=r.get("next_inspection"), readiness_pct=fnum(r.get("mobility_readiness")),
            risk_level=r.get("risk_level"), notes=r.get("notes")))

    for r in load_csv("water_sources"):
        db.merge(models.WaterSource(
            asset_id=norm_id(r["water_asset_id"]), asset_type=r.get("asset_type"),
            capacity_gal=fnum(r.get("capacity_gal")), region=r.get("region"),
            current_location=r.get("current_location"), assigned_vehicle=r.get("assigned_vehicle"),
            status=r.get("status"), water_quality=r.get("water_quality"),
            fill_pct=fnum(r.get("fill_level")), last_sanitized=r.get("last_sanitized"),
            next_sanitization=r.get("next_sanitization"), pump_health_pct=fnum(r.get("pump_health")),
            risk_level=r.get("risk_level"), notes=r.get("notes")))

    for r in load_csv("asset_moves"):
        db.merge(models.AssetMove(
            move_id=r["move_id"], asset_id=norm_id(r.get("asset_id")), asset_class=r.get("asset_class"),
            from_location=r.get("from_location"), to_location=r.get("to_location"),
            assigned_vehicle=r.get("assigned_vehicle"), requested_by=r.get("requested_by"),
            priority=r.get("priority"), move_date=r.get("move_date"),
            distance_miles=fnum(r.get("distance_miles")), estimated_move_cost=fnum(r.get("estimated_move_cost")),
            status=r.get("status"), dependency=r.get("dependency"), recommendation=r.get("recommendation")))

    for r in load_csv("maintenance_logs"):
        db.merge(models.MaintenanceLog(
            log_id=r["log_id"], vehicle_id=r.get("vehicle_id"), service_date=r.get("service_date"),
            service_type=r.get("service_type"), issue_category=r.get("issue_category"),
            technician=r.get("technician"), downtime_hours=fnum(r.get("downtime_hours")),
            parts_cost=fnum(r.get("parts_cost")), labor_cost=fnum(r.get("labor_cost")),
            total_cost=fnum(r.get("total_cost")), odometer=inum(r.get("odometer")),
            outcome=r.get("outcome"), next_service_due=r.get("next_service_due"),
            repeat_issue=r.get("repeat_issue"), recommended_action=r.get("recommended_action")))

    for r in load_csv("fuel_energy"):
        db.merge(models.FuelEnergy(
            record_id=r["record_id"], date=r.get("date"), vehicle_id=r.get("vehicle_id"),
            fuel_type=r.get("fuel_type"), gallons_kwh=fnum(r.get("gallons_kwh")),
            unit_cost=fnum(r.get("unit_cost")), total_cost=fnum(r.get("total_cost")),
            miles_driven=fnum(r.get("miles_driven")), mpg_mi_per_kwh=fnum(r.get("mpg_mi_per_kwh")),
            idle_hours=fnum(r.get("idle_hours")), co2e_estimate_lbs=fnum(r.get("co2e_estimate_lbs")),
            exception_flag=r.get("exception_flag")))

    for r in load_csv("route_efficiency"):
        db.merge(models.RouteEfficiency(
            route_id=r["route_id"], date=r.get("date"), region=r.get("region"),
            vehicle_id=r.get("vehicle_id"), route_type=r.get("route_type"),
            planned_miles=fnum(r.get("planned_miles")), actual_miles=fnum(r.get("actual_miles")),
            variance_miles=fnum(r.get("variance_miles")), planned_stops=inum(r.get("planned_stops")),
            completed_stops=inum(r.get("completed_stops")), on_time_pct=fnum(r.get("on_time")),
            asset_delivered=r.get("asset_delivered"),
            route_efficiency_score=fnum(r.get("route_efficiency_score")), issue_notes=r.get("issue_notes")))


# HER "Top Decision Rules" (data workbook, Dashboard sheet) — verbatim, as config
import json as _json

DEFAULT_RULES = [
    dict(name="Vehicle PM Escalation", entity="vehicles", logic="or", severity="red",
         owner="Maintenance Supervisor",
         message="Prioritize bay schedule and parts staging",
         conditions=_json.dumps([
             {"field": "maintenance_risk", "op": "eq", "value": "High", "kind": "text"},
             {"field": "next_service_due", "op": "within_days", "value": 30, "kind": "date"}])),
    dict(name="Power Asset Dispatch", entity="power_sources", logic="or", severity="red",
         owner="Asset Coordinator",
         message="Refuel/recharge before movement",
         conditions=_json.dumps([
             {"field": "level_pct", "op": "lt", "value": 45, "kind": "numeric"},
             {"field": "readiness_pct", "op": "lt", "value": 65, "kind": "numeric"}])),
    dict(name="Water Quality Hold", entity="water_sources", logic="or", severity="red",
         owner="Safety Lead",
         message="Do not dispatch until cleared",
         conditions=_json.dumps([
             {"field": "water_quality", "op": "eq", "value": "Fail", "kind": "text"},
             {"field": "next_sanitization", "op": "within_days", "value": 10, "kind": "date"}])),
    dict(name="Water Allocation Hold", entity="water_sources", logic="or", severity="red",
         owner="Safety Lead",
         message="Tank fill below 30% — allocation hold (workflow step 4)",
         conditions=_json.dumps([
             {"field": "fill_pct", "op": "lt", "value": 30, "kind": "numeric"}])),
    dict(name="Route Review", entity="route_efficiency", logic="or", severity="yellow",
         owner="Dispatch Lead",
         message="Review routing, training, and traffic patterns",
         conditions=_json.dumps([
             {"field": "variance_miles", "op": "gt", "value": 50, "kind": "numeric"}])),
    dict(name="Route Review (fuel/idle)", entity="fuel_energy", logic="or", severity="yellow",
         owner="Dispatch Lead",
         message="Review routing, training, and traffic patterns — idle > 6 hours",
         conditions=_json.dumps([
             {"field": "idle_hours", "op": "gt", "value": 6, "kind": "numeric"}])),
    dict(name="Asset Move Expedite", entity="asset_moves", logic="and", severity="red",
         owner="Operations Director",
         message="Confirm operator, vehicle, and staging time",
         conditions=_json.dumps([
             {"field": "priority", "op": "eq", "value": "Critical", "kind": "text"},
             {"field": "status", "op": "neq", "value": "Completed", "kind": "text"}])),
    dict(name="Portfolio Review", entity="recommendations", logic="and", severity="info",
         owner="Operations Director",
         message="Approve and assign owner — high impact, high confidence",
         conditions=_json.dumps([
             {"field": "net_year_1_impact", "op": "gte", "value": 50000, "kind": "numeric"},
             {"field": "confidence", "op": "gt", "value": 80, "kind": "numeric"}])),
]


def seed_rules(db):
    if db.query(models.Rule).count() == 0:
        for r in DEFAULT_RULES:
            db.add(models.Rule(**r))


def seed_workflow_tables(db):
    for r in load_csv("action_register"):
        db.merge(models.ActionRegister(
            action_id=r["action_id"], source_kpi=r.get("source_kpi"),
            alert_level=r.get("alert_level"), issue=r.get("issue"), owner=r.get("owner"),
            due_date=(r.get("due_date") or "")[:10], priority=r.get("priority"),
            status=r.get("status"), expected_impact=r.get("expected_impact"),
            savings_estimate=fnum(r.get("savings_estimate")), closeout_notes=r.get("closeout_notes")))

    for r in load_csv("recommendations_seed"):
        db.merge(models.Recommendation(
            rec_id=r["rec_id"], category=r.get("category"), finding=r.get("finding"),
            recommended_action=r.get("recommended_action"), priority=r.get("priority"),
            estimated_annual_savings=fnum(r.get("estimated_annual_savings")),
            implementation_cost=fnum(r.get("implementation_cost")),
            net_year_1_impact=fnum(r.get("net_year_1_impact")), owner=r.get("owner"),
            status=r.get("status"), target_date=(r.get("target_date") or "")[:10],
            confidence=fnum(r.get("confidence")), data_source=r.get("data_source")))

    for r in load_csv("workflow_steps"):
        db.merge(models.WorkflowStep(
            step=inum(r["step"]), stage=r.get("stage"), owner=r.get("owner"),
            frequency=r.get("frequency"), inputs=r.get("inputs"), action=r.get("action"),
            decision_rule=r.get("decision_rule"), output=r.get("output"),
            escalation=r.get("escalation"), status=r.get("status")))

    for r in load_csv("kpi_logic"):
        db.merge(models.KpiDefinition(
            kpi=r["kpi"], formula=r.get("formula"), green=r.get("green"),
            yellow=r.get("yellow"), red=r.get("red"), cadence=r.get("cadence"),
            owner=r.get("owner"), action=r.get("action")))


def main():
    from .services import advisor, rag  # noqa: F401 — register ai_recommendations + doc_chunks tables
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        seed(db)
        seed_rules(db)
        seed_workflow_tables(db)
        db.commit()
        print("Seeded:",
              db.query(models.Vehicle).count(), "vehicles,",
              db.query(models.PowerSource).count(), "power,",
              db.query(models.WaterSource).count(), "water,",
              db.query(models.AssetMove).count(), "moves,",
              db.query(models.MaintenanceLog).count(), "maint,",
              db.query(models.FuelEnergy).count(), "fuel,",
              db.query(models.RouteEfficiency).count(), "routes,",
              db.query(models.Rule).count(), "rules,",
              db.query(models.ActionRegister).count(), "actions,",
              db.query(models.Recommendation).count(), "recs,",
              db.query(models.WorkflowStep).count(), "wf steps")
    finally:
        db.close()


if __name__ == "__main__":
    main()
