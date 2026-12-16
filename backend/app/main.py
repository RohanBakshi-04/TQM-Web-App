"""Hostel Management System Web App - Main Application.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time
"""

import asyncio
import os
import time
import uuid
from typing import Optional
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import settings
from backend.app.database.init_db import initialize_database
from backend.app.routers.allocations import (
    router as allocations_router,
    room_occupants_router,
    student_history_router,
    transfers_router,
)
from backend.app.routers.auth import router as auth_router
from backend.app.routers.complaints import router as complaints_router
from backend.app.routers.attendance import router as attendance_router
from backend.app.routers.leave import router as leave_router, outpass_router
from backend.app.routers.visitors import router as visitors_router
from backend.app.routers.movement import router as movement_router
from backend.app.routers.security_devices import router as security_devices_router
from backend.app.routers.security_investigations import router as security_investigations_router
from backend.app.routers.emergency import router as emergency_router
from backend.app.routers.fees import fees_router
from backend.app.routers.mess import mess_router
from backend.app.routers.inventory import inventory_router
from backend.app.routers.notifications import router as notifications_router
from backend.app.routers.announcements import router as announcements_router
from backend.app.routers.admin import admin_router
from backend.app.routers.infrastructure import router as infrastructure_router
from backend.app.routers.departments import router as departments_router
from backend.app.routers.department_operations import router as department_operations_router
from backend.app.routers.governance import router as governance_router
from backend.app.routers.admissions import router as admissions_router
from backend.app.routers.students import router as students_router
from backend.app.routers.wardens import router as wardens_router
from backend.app.routers.discipline import router as discipline_router
from backend.app.routers.welfare import router as welfare_router
from backend.app.routers.security import router as security_router
from backend.app.routers.medical import router as medical_router
from backend.app.routers.facility import router as facility_router
from backend.app.routers.workflow import router as workflow_router
from backend.app.routers.tasks import router as tasks_router
from backend.app.routers.events import router as events_router
from backend.app.routers.tqm import router as tqm_router
from backend.app.routers.compliance import router as compliance_router
from backend.app.routers.analytics import router as analytics_router
from backend.app.routers.reporting import router as reporting_router
from backend.app.routers.audit_governance import audit_router, governance_router as data_governance_router
from backend.app.routers.mfa_session import router as mfa_session_router
from backend.app.routers.app_security import router as app_security_router
from backend.app.routers.data_privacy import router as data_privacy_router
from backend.app.routers.backup import router as backup_router
from backend.app.routers.database_optimization import router as database_optimization_router
from backend.app.routers.api_management import router as api_management_router
from backend.app.routers.background_jobs import router as background_jobs_router
from backend.app.routers.pwa_sync import router as pwa_sync_router
from backend.app.routers.observability import router as observability_router
from backend.app.routers.deployments import router as deployments_router
from backend.app.services.app_security_service import (
    SecurityHeadersMiddleware,
    RequestSizeLimiterMiddleware,
    RateLimiterMiddleware
)
from backend.app.routers.master_data import router as master_data_router
from backend.app.routers.rbac import rbac_router
from backend.app.routers.multi_tenant import tenancy_router
from backend.app.routers.accommodation import router as accommodation_router
from backend.app.routers.checkin_checkout import router as checkin_checkout_router
from backend.app.routers.fee_billing import fee_billing_router
from backend.app.routers.payment_gateway import payment_gateway_router
from backend.app.routers.financial_assistance import financial_assistance_router
from backend.app.routers.accounting import router as accounting_router
from backend.app.routers.budget_expense import router as budget_expense_router
from backend.app.routers.hr import router as hr_router
from backend.app.routers.workforce import router as workforce_router
from backend.app.routers.payroll import router as payroll_router
from backend.app.routers.procurement import router as procurement_router
from backend.app.routers.assets import assets_router
from backend.app.routers.maintenance_management import router as maintenance_management_router
from backend.app.routers.housekeeping import router as housekeeping_router
from backend.app.routers.laundry import router as laundry_router
from backend.app.routers.utilities import router as utilities_router
from backend.app.routers.transport import router as transport_router
from backend.app.routers.portal import router as portal_router
from backend.app.routers.sports import router as sports_router
from backend.app.routers.documents import documents_router, certificates_router
from backend.app.routers.lost_found import router as lost_found_router
from backend.app.routers.dashboard import metrics_router, router as dashboard_router
from backend.app.routers.health import router as health_router
from backend.app.routers.hostels import building_router, router as hostels_router
from backend.app.routers.maintenance import router as maintenance_router
from backend.app.routers.search import router as search_router
from backend.app.utils.logger import logger

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

app = FastAPI(
    title=settings.app_name,
    description="A unified platform for intelligent hostel administration and management.",
    version="1.0.0"
)

# CORS & Security Middlewares
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestSizeLimiterMiddleware)
app.add_middleware(RateLimiterMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from fastapi.responses import JSONResponse

@app.middleware("http")
async def add_latency_header(request: Request, call_next):
    """Q05 & Module 4.39 Telemetry Middleware: Measures response time, sets correlation IDs, sanitizes errors, and records telemetry."""
    t0 = time.perf_counter()
    correlation_id = request.headers.get("X-Correlation-ID") or f"CORR-{uuid.uuid4().hex[:12].upper()}"
    request_id = request.headers.get("X-Request-ID") or f"REQ-{uuid.uuid4().hex[:8].upper()}"
    status_code = 500
    error_cat = None

    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception as exc:
        error_cat = exc.__class__.__name__
        logger.error(f"[{request_id}] Unhandled exception during {request.method} {request.url.path}: {exc}", exc_info=True)
        raw_exc = str(exc)
        # Prevent leaking database paths, passwords, or raw stack traces even in debug mode
        if any(k in raw_exc.lower() for k in ("password", "token", "secret", "hostel_web.db", "syntax error", "traceback")):
            sanitized_exc = "An internal database or security exception occurred."
        else:
            sanitized_exc = raw_exc
        detail_msg = f"Internal server error: {sanitized_exc}" if settings.debug else "An internal server error occurred. Please contact the administrator."
        response = JSONResponse(
            status_code=500,
            content={"detail": detail_msg, "request_id": request_id, "correlation_id": correlation_id}
        )
        status_code = 500
    finally:
        duration_ms = (time.perf_counter() - t0) * 1000.0
        response.headers["X-Response-Time-Ms"] = f"{duration_ms:.3f}"
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Request-ID"] = request_id

        # Record metric for API routes
        if request.url.path.startswith("/api/") and not request.url.path.startswith("/api/v1/observability/metrics"):
            try:
                from backend.app.services.observability_service import ObservabilityService
                ObservabilityService.record_request_metric(
                    request_id=request_id,
                    correlation_id=correlation_id,
                    method=request.method,
                    endpoint=request.url.path,
                    status_code=status_code,
                    duration_ms=duration_ms,
                    error_category=error_cat,
                    client_ip=request.client.host if request.client else None
                )
            except Exception:
                pass

    return response


# Include API routers
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(metrics_router)
app.include_router(hostels_router)
app.include_router(building_router)
app.include_router(allocations_router)
app.include_router(transfers_router)
app.include_router(room_occupants_router)
app.include_router(student_history_router)
app.include_router(search_router)
app.include_router(complaints_router)
app.include_router(maintenance_router)
app.include_router(attendance_router)
app.include_router(leave_router)
app.include_router(outpass_router)
app.include_router(visitors_router)
app.include_router(movement_router)
app.include_router(security_devices_router)
app.include_router(security_investigations_router)
app.include_router(emergency_router)
app.include_router(fees_router)
app.include_router(mess_router)
app.include_router(inventory_router)
app.include_router(notifications_router)
app.include_router(announcements_router)
app.include_router(admin_router)
app.include_router(infrastructure_router)
app.include_router(departments_router)
app.include_router(department_operations_router)
app.include_router(governance_router)
app.include_router(mfa_session_router)
app.include_router(admissions_router)
app.include_router(students_router)
app.include_router(wardens_router)
app.include_router(discipline_router)
app.include_router(welfare_router)
app.include_router(security_router)
app.include_router(medical_router)
app.include_router(facility_router)
app.include_router(workflow_router)
app.include_router(tasks_router)
app.include_router(events_router)
app.include_router(tqm_router)
app.include_router(compliance_router)
app.include_router(analytics_router)
app.include_router(reporting_router)
app.include_router(audit_router)
app.include_router(data_governance_router)
app.include_router(master_data_router)
app.include_router(rbac_router)
app.include_router(tenancy_router)
app.include_router(accommodation_router)
app.include_router(checkin_checkout_router)
app.include_router(fee_billing_router)
app.include_router(payment_gateway_router)
app.include_router(financial_assistance_router)
app.include_router(accounting_router)
app.include_router(budget_expense_router)
app.include_router(hr_router)
app.include_router(workforce_router)
app.include_router(payroll_router)
app.include_router(procurement_router)
app.include_router(assets_router)
app.include_router(maintenance_management_router)
app.include_router(housekeeping_router)
app.include_router(laundry_router)
app.include_router(utilities_router)
app.include_router(transport_router)
app.include_router(portal_router)
app.include_router(sports_router)
app.include_router(documents_router)
app.include_router(certificates_router)
app.include_router(lost_found_router)
app.include_router(app_security_router)
app.include_router(data_privacy_router)
app.include_router(backup_router)
app.include_router(database_optimization_router)
app.include_router(api_management_router)
app.include_router(background_jobs_router)
app.include_router(pwa_sync_router)
app.include_router(observability_router)
app.include_router(deployments_router)


# Mount static assets if directory exists
if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def serve_frontend():
    """Serve the single-page application frontend."""
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(
            index_path,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    return {
        "app": settings.app_name,
        "status": "ready",
        "docs": "/docs",
        "health": "/api/health"
    }


@app.get("/manifest.json")
def serve_pwa_manifest():
    """Serve Progressive Web App manifest."""
    manifest_path = os.path.join(FRONTEND_DIR, "manifest.json")
    if os.path.exists(manifest_path):
        return FileResponse(manifest_path, media_type="application/manifest+json")
    return JSONResponse(status_code=404, content={"detail": "Manifest not found"})


@app.get("/favicon.ico")
def serve_favicon():
    """Serve project favicon icon."""
    favicon_path = os.path.join(FRONTEND_DIR, "favicon.ico")
    if os.path.exists(favicon_path):
        return FileResponse(
            favicon_path,
            media_type="image/x-icon",
            headers={"Cache-Control": "no-cache, must-revalidate"}
        )
    icon_png = os.path.join(FRONTEND_DIR, "icons", "icon-192.png")
    if os.path.exists(icon_png):
        return FileResponse(
            icon_png,
            media_type="image/png",
            headers={"Cache-Control": "no-cache, must-revalidate"}
        )
    return Response(status_code=404, content="Favicon not found")


@app.get("/favicon.svg")
def serve_favicon_svg():
    """Serve scalable SVG favicon icon."""
    svg_path = os.path.join(FRONTEND_DIR, "favicon.svg")
    if os.path.exists(svg_path):
        return FileResponse(
            svg_path,
            media_type="image/svg+xml",
            headers={"Cache-Control": "no-cache, must-revalidate"}
        )
    return Response(status_code=404, content="SVG Favicon not found")


@app.get("/service-worker.js")
def serve_service_worker():
    """Serve Progressive Web App service worker with root scope."""
    sw_path = os.path.join(FRONTEND_DIR, "service-worker.js")
    if os.path.exists(sw_path):
        return FileResponse(
            sw_path,
            media_type="application/javascript",
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    return Response(status_code=404, content="Service worker not found")


_curfew_task: Optional[asyncio.Task] = None


async def curfew_monitor_loop():
    """Background lifecycle monitor: checks visitor curfews periodically with graceful error handling."""
    logger.info("Visitor curfew monitor background task started.")
    interval = getattr(settings, "curfew_check_interval_seconds", 300)
    while True:
        try:
            from backend.app.services.visitor_service import VisitorService
            res = VisitorService.check_visitor_curfew()
            count = res.get("overdue_count", res.get("updated_count", 0))
            if count > 0:
                logger.info(f"Curfew monitor updated {count} overdue visitors.")
        except asyncio.CancelledError:
            logger.info("Curfew monitor background task cancelled.")
            break
        except Exception as e:
            logger.error(f"Error in curfew monitor loop: {e}", exc_info=True)
        try:
            await asyncio.sleep(interval)
        except asyncio.CancelledError:
            logger.info("Curfew monitor background task cancelled during sleep.")
            break


@app.on_event("startup")
async def on_startup():
    """Initialize database, verify configuration, and launch background tasks on startup."""
    # Configure AnyIO thread-pool limiter for high multi-worker concurrency
    try:
        import anyio.to_thread
        limiter = anyio.to_thread.current_default_thread_limiter()
        limiter.total_tokens = 500
        logger.info(f"AnyIO thread-pool limiter configured: {limiter.total_tokens} tokens")
    except Exception as e:
        logger.warning(f"Could not configure AnyIO limiter: {e}")

    logger.info(f"Starting {settings.app_name} in {settings.app_env} mode...")
    settings.validate_production_secrets()
    initialize_database()
    try:
        from backend.app.database.connection import get_db_connection
        with get_db_connection() as idx_conn:
            for ddl in (
                "CREATE INDEX IF NOT EXISTS idx_attendance_student_date ON attendance(student_id, date);",
                "CREATE INDEX IF NOT EXISTS idx_leave_req_student_status_dates ON leave_requests(student_id, status, start_date, end_date);",
                "CREATE INDEX IF NOT EXISTS idx_visitor_logs_student_status ON visitor_logs(student_id, status);",
                "CREATE INDEX IF NOT EXISTS idx_room_asset_audits_room ON room_asset_audits(room_id, audit_date);",
                "CREATE INDEX IF NOT EXISTS idx_grievance_witness_gid ON grievance_witness_statements(grievance_id);",
                "CREATE INDEX IF NOT EXISTS idx_grievance_atr_gid ON grievance_action_taken_reports(grievance_id);",
                "CREATE INDEX IF NOT EXISTS idx_obs_metrics_ts ON observability_request_metrics(timestamp);",
            ):
                idx_conn.execute(ddl)
            idx_conn.commit()
    except Exception as idx_err:
        logger.warning(f"Startup index ensure warning: {idx_err}")
    try:
        from backend.app.database.connection import get_db_connection
        from backend.app.services.dashboard_service import DashboardService
        conn = get_db_connection()
        from backend.app.services.database_integrity_service import integrity_monitor
        integrity_monitor.check_integrity(conn)
        DashboardService.get_dashboard_metrics(conn, user_roles=["super_admin"])
        DashboardService.get_super_admin_executive_metrics(conn, user_roles=["super_admin"])
        conn.close()
        logger.info("Pre-warmed in-memory dashboard cache and integrity monitor successfully.")
    except Exception as e:
        logger.warning(f"Dashboard cache pre-warm skipped: {e}")

    # Launch background curfew monitor loop
    global _curfew_task
    if settings.app_env != "testing":
        _curfew_task = asyncio.create_task(curfew_monitor_loop())
    logger.info("Application startup sequence completed successfully.")


@app.on_event("shutdown")
async def on_shutdown():
    """Graceful shutdown sequence: flushes buffered metrics and cancels background tasks."""
    global _curfew_task
    try:
        from backend.app.services.observability_service import ObservabilityService
        ObservabilityService.flush_request_metrics()
    except Exception:
        pass
    if _curfew_task and not _curfew_task.done():
        _curfew_task.cancel()
        try:
            await _curfew_task
        except asyncio.CancelledError:
            pass
    logger.info("Application shutdown sequence completed successfully.")
