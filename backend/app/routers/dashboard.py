"""Dashboard Telemetry & Aggregation API Router with Q05 In-Memory Cache.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (<10ms SLA)
"""

import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Response, status
from backend.app.database.connection import get_db_connection
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.cache_service import cache_service
from backend.app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard Telemetry"])
metrics_router = APIRouter(prefix="/api/v1/metrics", tags=["Q05 Cached Metrics"])


@router.get("/executive-overview", response_model=None)
async def get_executive_overview(
    academic_session: Optional[str] = Query(None, description="Academic Session (e.g. 2026-27)"),
    date_from: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    campus: Optional[str] = Query(None, description="Campus filter (e.g. North Campus, South Campus)"),
    hostel_id: Optional[int] = Query(None, description="Facility ID filter"),
    department: Optional[str] = Query(None, description="Department code or name filter"),
    bypass_cache: bool = Query(False, description="Bypass in-memory Q05 cache and recompute"),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "institutional_admin", "it_admin", "auditor"))
) -> Response:
    """SA-01 Super Admin Executive Overview Telemetry with Q05 sub-10ms response guarantee."""
    # Enforce hostel scoping for non-global administrative roles
    user_roles = current_user.get("roles", [])
    effective_hostel_id = hostel_id
    if "super_admin" not in user_roles and "auditor" not in user_roles and "it_admin" not in user_roles:
        effective_hostel_id = current_user.get("linked_hostel_id") or hostel_id

    active_role = ((current_user.get("active_role") or current_user.get("role") or "").strip().lower())
    uid = (current_user.get("user_id") or current_user.get("id"))
    json_cache_key = f"dash:exec:json_hit:{active_role}:{uid}:{academic_session}:{date_from}:{date_to}:{campus}:{effective_hostel_id}:{department}"

    if not bypass_cache:
        cached_json = cache_service.get(json_cache_key)
        if cached_json is not None:
            return Response(content=cached_json, media_type="application/json")

    metrics = DashboardService.get_super_admin_executive_metrics(
        conn=None,
        user_roles=user_roles,
        user_id=current_user.get("user_id"),
        academic_session=academic_session,
        date_from=date_from,
        date_to=date_to,
        campus=campus,
        hostel_id=effective_hostel_id,
        department=department,
        bypass_cache=bypass_cache
    )
    json_bytes = json.dumps(metrics).encode("utf-8")

    exec_tags = [
        "dashboard", "executive", "global",
        "students", "hostels", "buildings", "rooms", "beds",
        "allocations", "complaints", "maintenance", "finance",
        "admissions", "visitors", "leaves"
    ]
    if effective_hostel_id:
        exec_tags.append(f"hostel_{effective_hostel_id}")

    if metrics.get("metadata", {}).get("cache_status") == "MISS":
        metrics_hit = dict(metrics)
        metrics_hit["metadata"] = dict(metrics.get("metadata", {}))
        metrics_hit["metadata"]["cache_status"] = "HIT"
        hit_bytes = json.dumps(metrics_hit).encode("utf-8")
        cache_service.set(json_cache_key, hit_bytes, ttl=300.0, tags=exec_tags)
    else:
        cache_service.set(json_cache_key, json_bytes, ttl=300.0, tags=exec_tags)

    return Response(content=json_bytes, media_type="application/json")


@router.get("/institution-detail/{metric_type}", response_model=None)
def get_institution_detail(
    metric_type: str,
    campus_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    building_id: Optional[int] = Query(None),
    floor_id: Optional[int] = Query(None),
    room_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "institutional_admin", "it_admin", "auditor"))
) -> Dict[str, Any]:
    """Return real SQLite drill-down records for Super Admin institutional cards."""
    with get_db_connection() as conn:
        return DashboardService.get_institution_detail(
            conn=conn,
            metric_type=metric_type,
            campus_id=campus_id,
            hostel_id=hostel_id,
            building_id=building_id,
            floor_id=floor_id,
            room_id=room_id,
        )


@router.get("/stats", response_model=None)
async def get_dashboard_stats(
    hostel_id: Optional[int] = Query(None, description="Optional facility filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Response:
    """Return cached dashboard aggregation statistics across operational domains."""
    active_role = ((current_user.get("active_role") or current_user.get("role") or "").strip().lower())
    uid = (current_user.get("user_id") or current_user.get("id"))
    json_cache_key = f"dash:stats:json_hit:{active_role}:{uid}:{hostel_id}"

    cached_json = cache_service.get(json_cache_key)
    if cached_json is not None:
        return Response(content=cached_json, media_type="application/json")

    metrics = DashboardService.get_dashboard_metrics(
        conn=None,
        user_roles=current_user.get("roles", []),
        user_id=current_user.get("user_id"),
        linked_hostel_id=current_user.get("linked_hostel_id"),
        linked_student_id=current_user.get("linked_student_id"),
        requested_hostel_id=hostel_id,
        bypass_cache=False
    )
    json_bytes = json.dumps(metrics).encode("utf-8")

    stats_tags = [
        "dashboard", "students", "hostels", "rooms", "beds",
        "allocations", "complaints", "maintenance", "finance", "admissions"
    ]
    if hostel_id:
        stats_tags.append(f"hostel_{hostel_id}")
    else:
        stats_tags.append("global")

    if metrics.get("cache_status") == "MISS":
        metrics_hit = dict(metrics)
        metrics_hit["cache_status"] = "HIT"
        hit_bytes = json.dumps(metrics_hit).encode("utf-8")
        cache_service.set(json_cache_key, hit_bytes, ttl=300.0, tags=stats_tags)
    else:
        cache_service.set(json_cache_key, json_bytes, ttl=300.0, tags=stats_tags)

    return Response(content=json_bytes, media_type="application/json")


@metrics_router.get("/dashboard")
def get_metrics_dashboard(
    hostel_id: Optional[int] = Query(None, description="Facility filter (accessible to authorized roles)"),
    date_from: Optional[str] = Query(None, description="ISO format start date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="ISO format end date (YYYY-MM-DD)"),
    bypass_cache: bool = Query(False, description="Set True to bypass in-memory cache and recompute from SQL"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Q05 Optimized Cached Dashboard Endpoint providing role-specific aggregate statistics (<1ms warm response)."""
    conn = get_db_connection()
    try:
        return DashboardService.get_dashboard_metrics(
            conn=conn,
            user_roles=current_user.get("roles", []),
            user_id=current_user.get("user_id"),
            linked_hostel_id=current_user.get("linked_hostel_id"),
            linked_student_id=current_user.get("linked_student_id"),
            requested_hostel_id=hostel_id,
            date_from=date_from,
            date_to=date_to,
            bypass_cache=bypass_cache
        )
    finally:
        conn.close()


@metrics_router.get("/cache/stats")
def get_cache_statistics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Return in-memory cache operational telemetry including hits, misses, hit ratio, and active entries."""
    return cache_service.get_stats()


@metrics_router.post("/cache/clear", status_code=status.HTTP_200_OK)
def clear_cache(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "it_admin", "auditor"))
) -> Dict[str, Any]:
    """Flush the entire in-memory dashboard and metrics cache (Administrators only)."""
    cache_service.clear()
    return {
        "status": "success",
        "message": "In-memory cache flushed successfully.",
        "stats": cache_service.get_stats()
    }


@metrics_router.get("/integrity")
def get_integrity_status(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "it_admin", "auditor"))
) -> Dict[str, Any]:
    """Retrieve database integrity verification telemetry and freshness."""
    from backend.app.services.database_integrity_service import integrity_monitor
    return integrity_monitor.check_integrity(force=False)


@metrics_router.post("/integrity/verify")
def trigger_integrity_verification(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "it_admin"))
) -> Dict[str, Any]:
    """Execute live physical SQLite PRAGMA quick_check integrity scan immediately."""
    from backend.app.services.database_integrity_service import integrity_monitor
    res = integrity_monitor.check_integrity(force=True)
    cache_service.invalidate_by_tag("dashboard")
    return {
        "status": "success",
        "message": f"Database integrity scan completed with status '{res['status']}'.",
        "diagnostics": res
    }
