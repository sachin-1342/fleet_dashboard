from sqlalchemy import String, Integer, Float, Date, DateTime, Text, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base


class Vehicle(Base):
    __tablename__ = "vehicles"
    vehicle_id: Mapped[str] = mapped_column(String, primary_key=True)
    vin: Mapped[str | None] = mapped_column(String)
    vehicle_type: Mapped[str | None] = mapped_column(String)
    region: Mapped[str | None] = mapped_column(String)
    home_base: Mapped[str | None] = mapped_column(String)
    current_location: Mapped[str | None] = mapped_column(String)
    assigned_driver: Mapped[str | None] = mapped_column(String)
    fuel_type: Mapped[str | None] = mapped_column(String)
    year: Mapped[int | None] = mapped_column(Integer)
    mileage: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str | None] = mapped_column(String)
    telematics_health: Mapped[float | None] = mapped_column("telematics_health_pct", Float)
    utilization: Mapped[float | None] = mapped_column("utilization_pct", Float)
    idle_hours_mo: Mapped[float | None] = mapped_column(Float)
    downtime_days: Mapped[float | None] = mapped_column(Float)
    last_service: Mapped[str | None] = mapped_column(String)
    next_service_due: Mapped[str | None] = mapped_column(String)
    maintenance_risk: Mapped[str | None] = mapped_column(String)
    efficiency_score: Mapped[float | None] = mapped_column(Float)
    notes: Mapped[str | None] = mapped_column(Text)


class PowerSource(Base):
    __tablename__ = "power_sources"
    asset_id: Mapped[str] = mapped_column(String, primary_key=True)
    power_type: Mapped[str | None] = mapped_column(String)
    capacity_kw: Mapped[float | None] = mapped_column(Float)
    runtime_hours: Mapped[float | None] = mapped_column(Float)
    region: Mapped[str | None] = mapped_column(String)
    current_location: Mapped[str | None] = mapped_column(String)
    assigned_vehicle: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    level_pct: Mapped[float | None] = mapped_column(Float)  # Fuel/Battery Level %
    last_inspection: Mapped[str | None] = mapped_column(String)
    next_inspection: Mapped[str | None] = mapped_column(String)
    readiness_pct: Mapped[float | None] = mapped_column(Float)  # Mobility Readiness %
    risk_level: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)


class WaterSource(Base):
    __tablename__ = "water_sources"
    asset_id: Mapped[str] = mapped_column(String, primary_key=True)
    asset_type: Mapped[str | None] = mapped_column(String)
    capacity_gal: Mapped[float | None] = mapped_column(Float)
    region: Mapped[str | None] = mapped_column(String)
    current_location: Mapped[str | None] = mapped_column(String)
    assigned_vehicle: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    water_quality: Mapped[str | None] = mapped_column(String)
    fill_pct: Mapped[float | None] = mapped_column(Float)
    last_sanitized: Mapped[str | None] = mapped_column(String)
    next_sanitization: Mapped[str | None] = mapped_column(String)
    pump_health_pct: Mapped[float | None] = mapped_column(Float)
    risk_level: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)


class AssetMove(Base):
    __tablename__ = "asset_moves"
    move_id: Mapped[str] = mapped_column(String, primary_key=True)
    asset_id: Mapped[str | None] = mapped_column(String)
    asset_class: Mapped[str | None] = mapped_column(String)
    from_location: Mapped[str | None] = mapped_column(String)
    to_location: Mapped[str | None] = mapped_column(String)
    assigned_vehicle: Mapped[str | None] = mapped_column(String)
    requested_by: Mapped[str | None] = mapped_column(String)
    priority: Mapped[str | None] = mapped_column(String)
    move_date: Mapped[str | None] = mapped_column(String)
    distance_miles: Mapped[float | None] = mapped_column(Float)
    estimated_move_cost: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str | None] = mapped_column(String)
    dependency: Mapped[str | None] = mapped_column(String)
    recommendation: Mapped[str | None] = mapped_column(Text)


class MaintenanceLog(Base):
    __tablename__ = "maintenance_logs"
    log_id: Mapped[str] = mapped_column(String, primary_key=True)
    vehicle_id: Mapped[str | None] = mapped_column(String)
    service_date: Mapped[str | None] = mapped_column(String)
    service_type: Mapped[str | None] = mapped_column(String)
    issue_category: Mapped[str | None] = mapped_column(String)
    technician: Mapped[str | None] = mapped_column(String)
    downtime_hours: Mapped[float | None] = mapped_column(Float)
    parts_cost: Mapped[float | None] = mapped_column(Float)
    labor_cost: Mapped[float | None] = mapped_column(Float)
    total_cost: Mapped[float | None] = mapped_column(Float)
    odometer: Mapped[int | None] = mapped_column(Integer)
    outcome: Mapped[str | None] = mapped_column(String)
    next_service_due: Mapped[str | None] = mapped_column(String)
    repeat_issue: Mapped[str | None] = mapped_column(String)
    recommended_action: Mapped[str | None] = mapped_column(Text)


class FuelEnergy(Base):
    __tablename__ = "fuel_energy"
    record_id: Mapped[str] = mapped_column(String, primary_key=True)
    date: Mapped[str | None] = mapped_column(String)
    vehicle_id: Mapped[str | None] = mapped_column(String)
    fuel_type: Mapped[str | None] = mapped_column(String)
    gallons_kwh: Mapped[float | None] = mapped_column(Float)
    unit_cost: Mapped[float | None] = mapped_column(Float)
    total_cost: Mapped[float | None] = mapped_column(Float)
    miles_driven: Mapped[float | None] = mapped_column(Float)
    mpg_mi_per_kwh: Mapped[float | None] = mapped_column(Float)
    idle_hours: Mapped[float | None] = mapped_column(Float)
    co2e_estimate_lbs: Mapped[float | None] = mapped_column(Float)
    exception_flag: Mapped[str | None] = mapped_column(String)


class RouteEfficiency(Base):
    __tablename__ = "route_efficiency"
    route_id: Mapped[str] = mapped_column(String, primary_key=True)
    date: Mapped[str | None] = mapped_column(String)
    region: Mapped[str | None] = mapped_column(String)
    vehicle_id: Mapped[str | None] = mapped_column(String)
    route_type: Mapped[str | None] = mapped_column(String)
    planned_miles: Mapped[float | None] = mapped_column(Float)
    actual_miles: Mapped[float | None] = mapped_column(Float)
    variance_miles: Mapped[float | None] = mapped_column(Float)
    planned_stops: Mapped[int | None] = mapped_column(Integer)
    completed_stops: Mapped[int | None] = mapped_column(Integer)
    on_time_pct: Mapped[float | None] = mapped_column(Float)
    asset_delivered: Mapped[str | None] = mapped_column(String)
    route_efficiency_score: Mapped[float | None] = mapped_column(Float)
    issue_notes: Mapped[str | None] = mapped_column(Text)


class Rule(Base):
    """Client decision rules as config — supports compound conditions (OR/AND),
    numeric, categorical, and date-based checks. Mirrors her 'Top Decision Rules' sheet."""
    __tablename__ = "rules"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String)
    entity: Mapped[str] = mapped_column(String)
    logic: Mapped[str] = mapped_column(String, default="or")   # "or" | "and" across conditions
    conditions: Mapped[str] = mapped_column(Text)              # JSON: [{field, op, value, kind}]
    severity: Mapped[str] = mapped_column(String)              # red | yellow | info
    message: Mapped[str] = mapped_column(Text)
    owner: Mapped[str | None] = mapped_column(String)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_name: Mapped[str] = mapped_column(String)
    entity: Mapped[str] = mapped_column(String)
    asset_id: Mapped[str] = mapped_column(String)      # evidence link → the exact row
    field: Mapped[str] = mapped_column(String)
    value: Mapped[float | None] = mapped_column(Float)
    threshold: Mapped[float | None] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String)
    message: Mapped[str] = mapped_column(Text)
    owner: Mapped[str | None] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="new")  # new | acknowledged | resolved
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class ActionRegister(Base):
    __tablename__ = "action_register"
    action_id: Mapped[str] = mapped_column(String, primary_key=True)
    source_kpi: Mapped[str | None] = mapped_column(String)
    alert_level: Mapped[str | None] = mapped_column(String)   # Red | Yellow | Green
    issue: Mapped[str | None] = mapped_column(Text)
    owner: Mapped[str | None] = mapped_column(String)
    due_date: Mapped[str | None] = mapped_column(String)
    priority: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)         # Open | In Progress | Planned | Closed
    expected_impact: Mapped[str | None] = mapped_column(Text)
    savings_estimate: Mapped[float | None] = mapped_column(Float)
    closeout_notes: Mapped[str | None] = mapped_column(Text)


class Recommendation(Base):
    __tablename__ = "recommendations"
    rec_id: Mapped[str] = mapped_column(String, primary_key=True)
    category: Mapped[str | None] = mapped_column(String)
    finding: Mapped[str | None] = mapped_column(Text)
    recommended_action: Mapped[str | None] = mapped_column(Text)
    priority: Mapped[str | None] = mapped_column(String)
    estimated_annual_savings: Mapped[float | None] = mapped_column(Float)
    implementation_cost: Mapped[float | None] = mapped_column(Float)
    net_year_1_impact: Mapped[float | None] = mapped_column(Float)
    owner: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    target_date: Mapped[str | None] = mapped_column(String)
    confidence: Mapped[float | None] = mapped_column(Float)
    data_source: Mapped[str | None] = mapped_column(String)


class WorkflowStep(Base):
    __tablename__ = "workflow_steps"
    step: Mapped[int] = mapped_column(Integer, primary_key=True)
    stage: Mapped[str | None] = mapped_column(String)
    owner: Mapped[str | None] = mapped_column(String)
    frequency: Mapped[str | None] = mapped_column(String)
    inputs: Mapped[str | None] = mapped_column(Text)
    action: Mapped[str | None] = mapped_column(Text)
    decision_rule: Mapped[str | None] = mapped_column(Text)
    output: Mapped[str | None] = mapped_column(String)
    escalation: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)


class KpiDefinition(Base):
    """Her KPI Logic sheet — formulas, three-band thresholds, owners."""
    __tablename__ = "kpi_definitions"
    kpi: Mapped[str] = mapped_column(String, primary_key=True)
    formula: Mapped[str | None] = mapped_column(Text)
    green: Mapped[str | None] = mapped_column(String)
    yellow: Mapped[str | None] = mapped_column(String)
    red: Mapped[str | None] = mapped_column(String)
    cadence: Mapped[str | None] = mapped_column(String)
    owner: Mapped[str | None] = mapped_column(String)
    action: Mapped[str | None] = mapped_column(Text)
