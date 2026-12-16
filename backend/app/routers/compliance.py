"""FastAPI REST Router for Institutional Compliance, Statutory Audit & Regulatory Management (Module 4.27 - Phase 42)
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status

from backend.app.models.compliance_dto import (
    ComplianceFrameworkCreateDTO, ComplianceFrameworkUpdateDTO, ComplianceFrameworkResponseDTO,
    ComplianceCategoryResponseDTO,
    ComplianceRequirementCreateDTO, ComplianceRequirementUpdateDTO, ComplianceRequirementResponseDTO,
    ComplianceEvidenceCreateDTO, ComplianceEvidenceVerifyDTO, ComplianceEvidenceResponseDTO,
    ComplianceAuditCreateDTO, ComplianceAuditUpdateDTO, ComplianceAuditAssessmentCreateDTO, ComplianceAuditResponseDTO,
    ComplianceRiskCreateDTO, ComplianceRiskUpdateDTO, ComplianceRiskResponseDTO,
    RegulatoryDeadlineCreateDTO, RegulatoryDeadlineUpdateDTO, RegulatoryDeadlineResponseDTO,
    ComplianceDashboardResponseDTO, ComplianceCalendarItemDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.compliance_service import InstitutionalComplianceService

router = APIRouter(prefix="/api/v1/compliance", tags=["Institutional Compliance & Regulatory Management"])

# =============================================================================
# 1. COMPLIANCE FRAMEWORKS
# =============================================================================

@router.get("/frameworks")
def list_frameworks(
    status: Optional[str] = Query(None, description="Draft, Active, Under_Review, Superseded, Archived"),
    mandatory_only: bool = Query(False, description="Filter for legally mandatory frameworks only"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List applicable regulatory and institutional compliance frameworks."""
    return InstitutionalComplianceService.list_frameworks(status=status, mandatory_only=mandatory_only)

@router.get("/frameworks/{framework_id}")
def get_framework(
    framework_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve details of a compliance framework."""
    fw = InstitutionalComplianceService.get_framework(framework_id)
    if not fw:
        raise HTTPException(status_code=404, detail="Compliance framework not found")
    return fw

@router.post("/frameworks", status_code=status.HTTP_201_CREATED)
def create_framework(
    payload: ComplianceFrameworkCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Configure a new regulatory or institutional compliance framework."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    return InstitutionalComplianceService.create_framework(payload, creator_user_id=user_id)

@router.put("/frameworks/{framework_id}")
def update_framework(
    framework_id: int,
    payload: ComplianceFrameworkUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Update compliance framework metadata or status."""
    res = InstitutionalComplianceService.update_framework(framework_id, payload)
    if not res:
        raise HTTPException(status_code=404, detail="Compliance framework not found")
    return res

# =============================================================================
# 2. COMPLIANCE CATEGORIES
# =============================================================================

@router.get("/categories")
def list_categories(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List 17 configurable institutional compliance categories."""
    return InstitutionalComplianceService.list_categories(active_only=active_only)

# =============================================================================
# 3. COMPLIANCE REGISTER (REQUIREMENTS)
# =============================================================================

@router.get("/requirements")
def list_requirements(
    framework_id: Optional[int] = Query(None),
    category_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    risk_level: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List compliance requirements registered across departments."""
    return InstitutionalComplianceService.list_requirements(
        framework_id=framework_id, category_id=category_id, status=status,
        department_id=department_id, risk_level=risk_level, search=search
    )

@router.get("/requirements/{requirement_id}")
def get_requirement(
    requirement_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single compliance requirement with evidence count."""
    req = InstitutionalComplianceService.get_requirement(requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail="Compliance requirement not found")
    return req

@router.post("/requirements", status_code=status.HTTP_201_CREATED)
def create_requirement(
    payload: ComplianceRequirementCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Add a new obligation or requirement to the centralized compliance register."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    try:
        return InstitutionalComplianceService.create_requirement(payload, creator_user_id=user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/requirements/{requirement_id}")
def update_requirement(
    requirement_id: int,
    payload: ComplianceRequirementUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Update requirement status, applicability, or review dates."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    try:
        res = InstitutionalComplianceService.update_requirement(requirement_id, payload, user_id=user_id)
        if not res:
            raise HTTPException(status_code=404, detail="Compliance requirement not found")
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# =============================================================================
# 4. COMPLIANCE EVIDENCE MANAGEMENT
# =============================================================================

@router.get("/evidence")
def list_evidence(
    requirement_id: Optional[int] = Query(None),
    verification_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List submitted compliance evidence records. Non-admins cannot see confidential records."""
    roles = current_user.get("roles") or []
    is_admin = any(r in ("super_admin", "hostel_admin") for r in roles)
    return InstitutionalComplianceService.list_evidence(
        requirement_id=requirement_id, verification_status=verification_status, is_admin=is_admin
    )

@router.post("/evidence", status_code=status.HTTP_201_CREATED)
def submit_evidence(
    payload: ComplianceEvidenceCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Upload or submit an evidence record for a compliance obligation."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    try:
        return InstitutionalComplianceService.submit_evidence(payload, uploaded_by_user_id=user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/evidence/{evidence_id}/verify")
def verify_evidence(
    evidence_id: int,
    payload: ComplianceEvidenceVerifyDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Verify, approve, or reject submitted compliance evidence."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    res = InstitutionalComplianceService.verify_evidence(evidence_id, payload, reviewer_user_id=user_id)
    if not res:
        raise HTTPException(status_code=404, detail="Evidence record not found")
    return res

# =============================================================================
# 5. COMPLIANCE AUDITS & ASSESSMENTS
# =============================================================================

@router.get("/audits")
def list_audits(
    status: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List statutory and institutional compliance audits."""
    return InstitutionalComplianceService.list_audits(status=status, department_id=department_id)

@router.get("/audits/{audit_id}")
def get_audit(
    audit_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve audit details with all individual requirement assessments."""
    audit = InstitutionalComplianceService.get_audit(audit_id)
    if not audit:
        raise HTTPException(status_code=404, detail="Compliance audit not found")
    return audit

@router.post("/audits", status_code=status.HTTP_201_CREATED)
def create_audit(
    payload: ComplianceAuditCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Schedule a new compliance audit and link with TQM quality audit engine."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    return InstitutionalComplianceService.create_audit(payload, creator_user_id=user_id)

@router.put("/audits/{audit_id}")
def update_audit(
    audit_id: int,
    payload: ComplianceAuditUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Update audit status, overall rating, or completion summary."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    res = InstitutionalComplianceService.update_audit(audit_id, payload, user_id=user_id)
    if not res:
        raise HTTPException(status_code=404, detail="Compliance audit not found")
    return res

@router.post("/audits/{audit_id}/assessments", status_code=status.HTTP_201_CREATED)
def add_audit_assessment(
    audit_id: int,
    payload: ComplianceAuditAssessmentCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Record finding for a specific requirement during an audit (auto-creates TQM NC if non-compliant)."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    try:
        return InstitutionalComplianceService.add_audit_assessment(audit_id, payload, auditor_user_id=user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# =============================================================================
# 6. COMPLIANCE RISKS
# =============================================================================

@router.get("/risks")
def list_risks(
    level: Optional[str] = Query(None, description="Low, Medium, High, Critical"),
    department_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List compliance risk register entries sorted by risk rating."""
    return InstitutionalComplianceService.list_risks(level=level, department_id=department_id, status=status)

@router.get("/risks/{risk_id}")
def get_risk(
    risk_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single compliance risk details."""
    r = InstitutionalComplianceService.get_risk(risk_id)
    if not r:
        raise HTTPException(status_code=404, detail="Compliance risk not found")
    return r

@router.post("/risks", status_code=status.HTTP_201_CREATED)
def create_risk(
    payload: ComplianceRiskCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Register a new institutional compliance risk with likelihood and impact scoring."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    return InstitutionalComplianceService.create_risk(payload, user_id=user_id)

@router.put("/risks/{risk_id}")
def update_risk(
    risk_id: int,
    payload: ComplianceRiskUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Update risk assessment, residual scoring, or mitigation review history."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    res = InstitutionalComplianceService.update_risk(risk_id, payload, user_id=user_id)
    if not res:
        raise HTTPException(status_code=404, detail="Compliance risk not found")
    return res

# =============================================================================
# 7. REGULATORY DEADLINES & RENEWALS
# =============================================================================

@router.get("/deadlines")
def list_deadlines(
    status: Optional[str] = Query(None, description="Pending, In_Progress, Renewed, Overdue, Waived"),
    upcoming_days: Optional[int] = Query(None, description="Show deadlines due within N days"),
    department_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List regulatory deadlines, renewal dates, and certificate expiries."""
    return InstitutionalComplianceService.list_deadlines(status=status, upcoming_days=upcoming_days, department_id=department_id)

@router.post("/deadlines", status_code=status.HTTP_201_CREATED)
def create_deadline(
    payload: RegulatoryDeadlineCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Create a regulatory deadline or renewal milestone with optional Task Engine dispatch."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    return InstitutionalComplianceService.create_deadline(payload, user_id=user_id)

@router.put("/deadlines/{deadline_id}")
def update_deadline(
    deadline_id: int,
    payload: RegulatoryDeadlineUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Update deadline status, completion date, or renewal period."""
    user_id = current_user.get("user_id") or current_user.get("id", 1)
    res = InstitutionalComplianceService.update_deadline(deadline_id, payload, user_id=user_id)
    if not res:
        raise HTTPException(status_code=404, detail="Regulatory deadline not found")
    return res

# =============================================================================
# 8. CALENDAR & DASHBOARD
# =============================================================================

@router.get("/calendar")
def get_calendar(
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    department_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Retrieve consolidated compliance calendar combining audits, deadlines, and review cycles."""
    return InstitutionalComplianceService.get_calendar(start_date=start_date, end_date=end_date, department_id=department_id)

@router.get("/dashboard")
def get_dashboard(
    department_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get centralized executive and department-wise compliance KPI dashboard."""
    return InstitutionalComplianceService.get_dashboard(department_id=department_id)
