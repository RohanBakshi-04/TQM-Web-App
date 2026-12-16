"""FastAPI REST Router for Institutional Analytics, KPI & Executive Intelligence Platform (Module 4.28 - Phase 43)
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status

from backend.app.models.analytics_dto import (
    KPIRegisterCreateDTO, KPIRegisterUpdateDTO, KPIRegisterResponseDTO,
    KPISnapshotResponseDTO, DashboardWidgetResponseDTO,
    ExecutiveDashboardResponseDTO, StudentAdmissionAnalyticsDTO,
    AccommodationAnalyticsDTO, FinancialAnalyticsDTO, HRAnalyticsDTO,
    OperationalAnalyticsDTO, WelfareSecurityAnalyticsDTO, TQMComplianceAnalyticsDTO,
    RoleDashboardResponseDTO, KPIDrillDownResponseDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.analytics_service import ExecutiveAnalyticsService

router = APIRouter(prefix="/api/v1/analytics", tags=["Institutional Analytics & Executive Intelligence"])

# =============================================================================
# 1. CENTRALIZED KPI MANAGEMENT
# =============================================================================

@router.get("/kpis")
def list_kpis(
    category: Optional[str] = Query(None, description="Category filter"),
    status: Optional[str] = Query(None, description="On_Track, Needs_Attention, Critical_Breach"),
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List registered institutional KPIs across functional categories."""
    return ExecutiveAnalyticsService.list_kpis(category=category, status=status, active_only=active_only)

@router.get("/kpis/{kpi_code}")
def get_kpi(
    kpi_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single KPI definition, target, thresholds, and current actual value."""
    kpi = ExecutiveAnalyticsService.get_kpi(kpi_code)
    if not kpi:
        raise HTTPException(status_code=404, detail=f"KPI '{kpi_code}' not found")
    return kpi

@router.post("/kpis", status_code=status.HTTP_201_CREATED)
def create_kpi(
    payload: KPIRegisterCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Register a new institutional KPI with formulas, source tables, and thresholds."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    return ExecutiveAnalyticsService.create_kpi(payload, creator_user_id=user_id)

@router.put("/kpis/{kpi_code}")
def update_kpi(
    kpi_code: str,
    payload: KPIRegisterUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Update KPI target thresholds, owners, or reporting frequencies."""
    res = ExecutiveAnalyticsService.update_kpi(kpi_code, payload)
    if not res:
        raise HTTPException(status_code=404, detail=f"KPI '{kpi_code}' not found")
    return res

@router.get("/kpis/{kpi_code}/snapshots")
def get_kpi_snapshots(
    kpi_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Retrieve historical snapshots of a KPI for trend and period comparisons."""
    return ExecutiveAnalyticsService.get_kpi_snapshots(kpi_code)

# =============================================================================
# 2. EXECUTIVE INTELLIGENCE DASHBOARD
# =============================================================================

@router.get("/dashboard/executive")
def get_executive_dashboard(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Executive intelligence dashboard providing holistic institutional visibility."""
    return ExecutiveAnalyticsService.get_executive_dashboard()

# =============================================================================
# 3. DOMAIN-SPECIFIC ANALYTICS
# =============================================================================

@router.get("/students")
def get_student_admissions_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Student population distributions, admission funnel, and conversion rates."""
    return ExecutiveAnalyticsService.get_student_admissions_analytics()

@router.get("/accommodation")
def get_accommodation_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Room inventory, bed occupancy percentages, and hostel-wise distribution."""
    return ExecutiveAnalyticsService.get_accommodation_analytics()

@router.get("/finance")
def get_financial_analytics(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    """Fee collection performance, outstanding arrears, payments breakdown, and expenses."""
    return ExecutiveAnalyticsService.get_financial_analytics()

@router.get("/hr")
def get_hr_workforce_analytics(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Workforce distribution, staff attendance, leave volumes, and payroll outlay."""
    return ExecutiveAnalyticsService.get_hr_workforce_analytics()

@router.get("/operations")
def get_operational_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Maintenance completion rates, resolution times, task SLAs, and inventory levels."""
    return ExecutiveAnalyticsService.get_operational_analytics()

@router.get("/welfare-security")
def get_welfare_security_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Complaints resolution, security incidents, visitor logs, and medical activity (anonymized)."""
    return ExecutiveAnalyticsService.get_welfare_security_analytics()

@router.get("/tqm-compliance")
def get_tqm_compliance_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Integrated metrics from Phase 41 TQM Quality and Phase 42 Institutional Compliance."""
    return ExecutiveAnalyticsService.get_tqm_compliance_analytics()

# =============================================================================
# 4. ROLE-SPECIFIC DASHBOARDS & DRILL-DOWN
# =============================================================================

@router.get("/dashboards/{role_name}")
def get_role_dashboard(
    role_name: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Tailored dashboard for specific role (super_admin, warden, accountant, maintenance_supervisor)."""
    return ExecutiveAnalyticsService.get_role_dashboard(role_name)

@router.get("/drilldown/{kpi_code}")
def drilldown_kpi(
    kpi_code: str,
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Drill down from a summary KPI metric into its underlying authorized operational records."""
    try:
        return ExecutiveAnalyticsService.drilldown_kpi(kpi_code, limit=limit)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
