"""
Observability, Monitoring, Alerting & System Health Router.
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q02 - Zero Downtime & High Operational Reliability
Phase 54 / Module 4.39: Logging, Monitoring, Observability & System Health
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header, Request, status, Response
from fastapi.responses import PlainTextResponse

from backend.app.models.observability_dto import (
    HealthStatusDTO,
    DependencyHealthDTO,
    LogQueryDTO,
    LogPurgeDTO,
    AlertRuleCreateDTO,
    AlertResolveDTO,
    FrontendErrorDTO
)
from backend.app.services.observability_service import ObservabilityService
from backend.app.services.auth_dependencies import get_current_user, require_roles

router = APIRouter(prefix="/api/v1/observability", tags=["Observability & System Health"])


# =============================================================================
# 1. HEALTH CHECKS & PROBES
# =============================================================================

@router.get("/health/liveness", summary="Container / Process Liveness Probe")
def get_liveness():
    """Returns alive status confirming the HTTP event loop is functional."""
    return ObservabilityService.get_liveness()


@router.get("/health/readiness", summary="Database & Readiness Probe")
def get_readiness(response: Response):
    """Returns database readiness and connectivity status."""
    is_ready, data = ObservabilityService.get_readiness()
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return data


@router.get("/health/dependencies", response_model=DependencyHealthDTO, summary="Complete Subsystem Health Breakdown")
def get_subsystems_health():
    """Comprehensive health inspection across all 11 core application subsystems."""
    return ObservabilityService.get_subsystems_health()


@router.get("/health", summary="High-Level Health Summary")
def get_health_summary(response: Response):
    """Aggregated health status for monitoring dashboards."""
    health_data = ObservabilityService.get_subsystems_health()
    if health_data["overall_status"] == "CRITICAL":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return health_data


# =============================================================================
# 2. SYSTEM HEALTH DASHBOARD & METRICS
# =============================================================================

@router.get("/dashboard", summary="Centralized System Health Dashboard Telemetry")
def get_dashboard_telemetry(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Provides consolidated telemetry for the administrative system health dashboard."""
    return ObservabilityService.get_dashboard_data()


@router.get("/metrics/api", summary="API Latency & Throughput Metrics")
def get_api_metrics(
    window_minutes: int = Query(60, ge=1, le=1440),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Calculates P50/P95/P99 latency, request volume, and error rates."""
    return ObservabilityService.get_api_metrics(window_minutes=window_minutes)


@router.get("/metrics/database", summary="Database Storage & Query Telemetry")
def get_database_metrics(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Provides file sizes, page allocation, and WAL dimensions."""
    return ObservabilityService.get_database_metrics()


@router.get("/metrics/resources", summary="Host & Process Resource Telemetry")
def get_resource_metrics(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Provides host CPU, memory, and disk utilization metrics."""
    return ObservabilityService.get_resource_metrics()


@router.get("/metrics/prometheus", response_class=PlainTextResponse, summary="Prometheus Scraping Exposition")
def get_prometheus_metrics():
    """Exposes application performance gauges and counters in Prometheus text exposition format."""
    return ObservabilityService.get_prometheus_metrics()


# =============================================================================
# 3. ALERT RULES & INCIDENT MANAGEMENT
# =============================================================================

@router.get("/alerts/rules", summary="List Configured Alert Rules")
def list_alert_rules(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Retrieves all registered alert definitions."""
    return ObservabilityService.list_alert_rules()


@router.post("/alerts/rules", summary="Create New Alert Rule")
def create_alert_rule(
    payload: AlertRuleCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Registers a new threshold alert rule."""
    try:
        return ObservabilityService.create_alert_rule(payload.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/alerts/active", summary="List Active Triggered Alerts")
def get_active_alerts(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Lists currently active or unacknowledged alert events."""
    return ObservabilityService.get_active_alerts()


@router.post("/alerts/evaluate", summary="Evaluate All Alert Rules Manually")
def evaluate_alert_rules(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Manually evaluates enabled alert rules and triggers notifications."""
    return ObservabilityService.evaluate_alert_rules()


@router.post("/alerts/{alert_id}/resolve", summary="Resolve Active Alert")
def resolve_alert(
    alert_id: str,
    payload: AlertResolveDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Marks an active alert event as resolved with audit notes."""
    if not payload.confirmation:
        raise HTTPException(status_code=400, detail="Confirmation required to resolve alert.")
    try:
        user_id = current_user.get("id") or 1
        return ObservabilityService.resolve_alert(alert_id, user_id=user_id, notes=payload.notes)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# 4. FRONTEND OBSERVABILITY
# =============================================================================

@router.post("/frontend-errors", summary="Ingest Frontend Error Telemetry")
def record_frontend_error(
    payload: FrontendErrorDTO,
    request: Request
):
    """Captures unhandled client-side exceptions and PWA sync errors without private form data."""
    data = payload.model_dump()
    data["user_agent"] = request.headers.get("User-Agent")
    return ObservabilityService.record_frontend_error(data)


@router.get("/frontend-errors", summary="List Frontend Error Logs")
def list_frontend_errors(
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Lists captured frontend client errors."""
    return ObservabilityService.list_frontend_errors(limit=limit)


# =============================================================================
# 5. STRUCTURED LOG SEARCH & RETENTION
# =============================================================================

@router.get("/logs", summary="Search Structured Application Logs")
def search_logs(
    level: Optional[str] = Query(None, description="DEBUG, INFO, WARNING, ERROR, CRITICAL"),
    component: Optional[str] = Query(None),
    correlation_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Searches and filters structured application logs."""
    return ObservabilityService.search_logs(
        level=level,
        component=component,
        correlation_id=correlation_id,
        search=search,
        limit=limit,
        offset=offset
    )


@router.post("/logs/purge", summary="Purge Operational Logs by Retention Window")
def purge_logs(
    payload: LogPurgeDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 22]))
):
    """Permanently purges structured operational logs older than retention threshold."""
    if not payload.confirmation:
        raise HTTPException(status_code=400, detail="Confirmation required to execute log purge.")
    return ObservabilityService.purge_old_logs(older_than_days=payload.older_than_days)
