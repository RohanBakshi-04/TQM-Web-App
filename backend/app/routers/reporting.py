"""FastAPI REST Router for Enterprise Reporting, Report Builder & Scheduled Export (Module 4.29 - Phase 44)
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, Response, status

from backend.app.models.reporting_dto import (
    ReportTemplateCreateDTO, ReportTemplateUpdateDTO, ReportTemplateResponseDTO,
    ReportSavedConfigCreateDTO, ReportSavedConfigResponseDTO,
    ReportScheduleCreateDTO, ReportScheduleResponseDTO,
    ReportExecutionRequestDTO, ReportExecutionResponseDTO,
    DataSourceMetadataDTO
)
from backend.app.services.auth_dependencies import get_current_user
from backend.app.services.reporting_service import EnterpriseReportingService

router = APIRouter(prefix="/api/v1/reporting", tags=["Enterprise Reporting & Report Builder Engine"])

# =============================================================================
# 1. DATA SOURCES & METADATA
# =============================================================================

@router.get("/data-sources")
def list_data_sources(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List all registered reporting data sources with field schemas, filters, and aggregations."""
    return EnterpriseReportingService.list_data_sources()

# =============================================================================
# 2. REPORT TEMPLATES
# =============================================================================

@router.get("/templates")
def list_templates(
    category: Optional[str] = Query(None, description="Category filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List active report templates across the 8 standard functional categories."""
    return EnterpriseReportingService.list_templates(category=category)

@router.get("/templates/{template_code}")
def get_template(
    template_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve full configuration and column mappings of a report template."""
    tpl = EnterpriseReportingService.get_template(template_code)
    if not tpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Template {template_code} not found.")
    return tpl

@router.post("/templates", status_code=status.HTTP_201_CREATED)
def create_template(
    payload: ReportTemplateCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Create a new reusable report template."""
    uid = current_user.get("user_id", 1)
    try:
        return EnterpriseReportingService.create_template(payload, creator_user_id=uid)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.put("/templates/{template_code}")
def update_template(
    template_code: str,
    payload: ReportTemplateUpdateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Update an existing report template."""
    tpl = EnterpriseReportingService.update_template(template_code, payload)
    if not tpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Template {template_code} not found.")
    return tpl

# =============================================================================
# 3. REPORT EXECUTION & EXPORT
# =============================================================================

@router.post("/execute")
def execute_report(
    payload: ReportExecutionRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Execute a parameterized report query with server-side filtering, sorting, and pagination."""
    try:
        return EnterpriseReportingService.execute_report(payload, current_user=current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/export/csv")
def export_csv(
    payload: ReportExecutionRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Execute and stream formatted CSV report with headers and summary aggregations."""
    payload.export_format = "CSV"
    payload.page_size = min(payload.page_size or 500, 5000)  # Safe export limit
    try:
        report_data = EnterpriseReportingService.execute_report(payload, current_user=current_user)
        csv_content = EnterpriseReportingService.export_report_csv(report_data)
        filename = f"{report_data['execution_reference']}.csv"
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/export/html")
def export_html(
    payload: ReportExecutionRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Generate printable HTML document of the report."""
    payload.export_format = "HTML"
    try:
        report_data = EnterpriseReportingService.execute_report(payload, current_user=current_user)
        html_content = EnterpriseReportingService.export_report_html(report_data)
        return Response(content=html_content, media_type="text/html")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

# =============================================================================
# 4. SAVED REPORT CONFIGURATIONS
# =============================================================================

@router.get("/saved-configs")
def list_saved_configs(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List saved report builder configurations accessible to the user."""
    uid = current_user.get("user_id", 1)
    return EnterpriseReportingService.list_saved_configs(user_id=uid)

@router.get("/saved-configs/{config_code}")
def get_saved_config(
    config_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve saved report builder configuration."""
    cfg = EnterpriseReportingService.get_saved_config(config_code)
    if not cfg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Configuration {config_code} not found.")
    return cfg

@router.post("/saved-configs", status_code=status.HTTP_201_CREATED)
def create_saved_config(
    payload: ReportSavedConfigCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Save a custom report builder configuration."""
    uid = current_user.get("user_id", 1)
    return EnterpriseReportingService.create_saved_config(payload, user_id=uid)

@router.delete("/saved-configs/{config_code}")
def delete_saved_config(
    config_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Delete a saved report builder configuration owned by the user."""
    uid = current_user.get("user_id", 1)
    deleted = EnterpriseReportingService.delete_saved_config(config_code, user_id=uid)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Configuration {config_code} not found or not owned.")
    return {"status": "success", "message": f"Configuration {config_code} deleted."}

# =============================================================================
# 5. SCHEDULED REPORTS
# =============================================================================

@router.get("/schedules")
def list_schedules(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List recurring report generation schedules."""
    return EnterpriseReportingService.list_schedules(active_only=active_only)

@router.get("/schedules/{schedule_code}")
def get_schedule(
    schedule_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single recurring report schedule."""
    sched = EnterpriseReportingService.get_schedule(schedule_code)
    if not sched:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Schedule {schedule_code} not found.")
    return sched

@router.post("/schedules", status_code=status.HTTP_201_CREATED)
def create_schedule(
    payload: ReportScheduleCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Create a new recurring report schedule."""
    uid = current_user.get("user_id", 1)
    return EnterpriseReportingService.create_schedule(payload, creator_user_id=uid)

@router.post("/schedules/{schedule_code}/run")
def run_schedule_now(
    schedule_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Trigger on-demand execution of a scheduled report job."""
    try:
        return EnterpriseReportingService.execute_schedule_job(schedule_code)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

# =============================================================================
# 6. REPORT EXECUTION HISTORY
# =============================================================================

@router.get("/history")
def list_execution_history(
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List execution history and audit logs of generated reports."""
    return EnterpriseReportingService.list_execution_history(limit=limit)
