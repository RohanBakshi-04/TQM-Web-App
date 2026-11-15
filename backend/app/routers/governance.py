"""REST API Router for Institutional Governance & Administrative Management (M1.2).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Governance Execution & High-Reliability Operations
Milestone: M1.2 - Institutional Governance & Administrative Management
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.database.connection import get_db_connection
from backend.app.models.governance_dto import (
    CalendarEventCreateRequest,
    CalendarEventResponse,
    CalendarEventUpdateRequest,
    ConfigResponse,
    ConfigSetRequest,
    CorrectiveActionResponse,
    CorrectiveActionUpdateRequest,
    EffectiveConfigResponse,
    GovernanceSummaryResponse,
    InspectionDetailResponse,
    InspectionFindingsRequest,
    InspectionScheduleRequest,
    InstitutionStatusUpdate,
    LeadershipAppointRequest,
    LeadershipReplaceRequest,
    LeadershipResponse,
    LeadershipTerminateRequest,
    PolicyActionRequest,
    PolicyCreateRequest,
    PolicyDetailResponse,
    PolicyResponse,
    PolicyReviseRequest,
    PolicyUpdateRequest,
    StaffAssignRequest,
    StaffResponse,
    StaffTerminateRequest,
    StaffTransferRequest,
)
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_any_permission,
    require_permissions,
)
from backend.app.services.governance_service import GovernanceService

router = APIRouter(prefix="/api/v1/governance", tags=["Institutional Governance & Administration"])


# =============================================================================
# 1. HIERARCHY & SUMMARY
# =============================================================================

@router.get("/summary", response_model=GovernanceSummaryResponse, summary="Get Institutional Governance Telemetry Summary")
def get_governance_summary(
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        return GovernanceService.get_governance_summary(conn, current_user)


@router.get("/hierarchy", summary="Get Full Unified Institutional Hierarchy Tree")
def get_institutional_hierarchy(
    institution_id: int = Query(1, description="Target institution ID"),
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.get_institutional_hierarchy(conn, institution_id)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/institutions/{institution_id}/status", summary="Activate / Deactivate Institution")
def update_institution_status(
    institution_id: int,
    payload: InstitutionStatusUpdate,
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.update_institution_status(
                conn, institution_id, payload.is_active, current_user["id"], payload.reason
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/institutions/{institution_id}/activity", summary="Get Institutional Governance Audit Activity")
def get_institutional_activity(
    institution_id: int,
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(require_permissions(["audit:read"]))
):
    with get_db_connection() as conn:
        return GovernanceService.get_institutional_activity(conn, limit)


# =============================================================================
# 2. LEADERSHIP MANAGEMENT
# =============================================================================

@router.get("/leadership", response_model=List[LeadershipResponse], summary="List Leadership Appointments")
def list_leadership(
    entity_type: Optional[str] = Query(None, description="institution, campus, hostel, department, unit"),
    entity_id: Optional[int] = Query(None, description="Entity identifier"),
    status: Optional[str] = Query(None, description="Active, Suspended, Terminated, Replaced"),
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        return GovernanceService.list_leadership(conn, entity_type, entity_id, status)


@router.post("/leadership", response_model=LeadershipResponse, status_code=status.HTTP_201_CREATED, summary="Appoint Administrative Leader")
def appoint_leadership(
    payload: LeadershipAppointRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["departments.leadership:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.appoint_leadership(
                conn=conn,
                entity_type=payload.entity_type,
                entity_id=payload.entity_id,
                user_id=payload.user_id,
                position_title=payload.position_title,
                role_code=payload.role_code,
                start_date=payload.start_date,
                end_date=payload.end_date,
                appointed_by_user_id=current_user["id"],
                is_exclusive=payload.is_exclusive,
                notes=payload.notes
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/leadership/{assignment_id}/replace", response_model=LeadershipResponse, summary="Replace Administrative Leader")
def replace_leadership(
    assignment_id: int,
    payload: LeadershipReplaceRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["departments.leadership:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.replace_leadership(
                conn=conn,
                assignment_id=assignment_id,
                new_user_id=payload.new_user_id,
                start_date=payload.start_date,
                replacement_reason=payload.replacement_reason,
                appointed_by_user_id=current_user["id"]
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/leadership/{assignment_id}", response_model=LeadershipResponse, summary="Terminate Leadership Appointment")
def terminate_leadership(
    assignment_id: int,
    reason: str = Query(..., description="Termination rationale"),
    current_user: Dict[str, Any] = Depends(require_permissions(["departments.leadership:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.terminate_leadership(conn, assignment_id, reason, current_user["id"])
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# =============================================================================
# 3. STAFF ASSIGNMENT
# =============================================================================

@router.get("/staff", response_model=List[StaffResponse], summary="List Administrative Staff Assignments")
def list_staff(
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        return GovernanceService.list_staff(conn, entity_type, entity_id, status)


@router.post("/staff", response_model=StaffResponse, status_code=status.HTTP_201_CREATED, summary="Assign Administrative Staff")
def assign_staff(
    payload: StaffAssignRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["departments.staff:assign", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.assign_staff(
                conn=conn,
                user_id=payload.user_id,
                entity_type=payload.entity_type,
                entity_id=payload.entity_id,
                designation=payload.designation,
                assignment_type=payload.assignment_type,
                start_date=payload.start_date,
                end_date=payload.end_date,
                assigned_by_user_id=current_user["id"],
                notes=payload.notes
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/staff/{assignment_id}/transfer", response_model=StaffResponse, summary="Transfer Administrative Staff")
def transfer_staff(
    assignment_id: int,
    payload: StaffTransferRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["departments.staff:assign", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.transfer_staff(
                conn=conn,
                assignment_id=assignment_id,
                target_entity_type=payload.target_entity_type,
                target_entity_id=payload.target_entity_id,
                new_designation=payload.new_designation,
                transfer_reason=payload.transfer_reason,
                transferred_by_user_id=current_user["id"]
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/staff/{assignment_id}", response_model=StaffResponse, summary="Terminate Administrative Staff Assignment")
def terminate_staff(
    assignment_id: int,
    reason: str = Query(..., description="Termination rationale"),
    current_user: Dict[str, Any] = Depends(require_permissions(["departments.staff:assign", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.terminate_staff_assignment(conn, assignment_id, reason, current_user["id"])
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# =============================================================================
# 4. GOVERNANCE POLICIES (MAKER-CHECKER ENFORCED)
# =============================================================================

@router.get("/policies", response_model=List[PolicyResponse], summary="List Governance Policies")
def list_policies(
    category: Optional[str] = Query(None),
    scope_type: Optional[str] = Query(None),
    scope_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_any_permission("institution:read", "hostel:read"))
):
    with get_db_connection() as conn:
        return GovernanceService.list_policies(conn, category, scope_type, scope_id, status)


@router.post("/policies", response_model=PolicyDetailResponse, status_code=status.HTTP_201_CREATED, summary="Create Governance Policy Draft")
def create_policy(
    payload: PolicyCreateRequest,
    current_user: Dict[str, Any] = Depends(require_any_permission("settings:manage", "institution:manage", "hostel:manage", "hostel:update"))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.create_policy(
                conn=conn,
                title=payload.title,
                category=payload.category,
                content=payload.content,
                author_user_id=current_user["id"],
                description=payload.description,
                scope_type=payload.scope_type,
                scope_id=payload.scope_id,
                effective_date=payload.effective_date,
                review_date=payload.review_date,
                policy_code=payload.policy_code,
                attachment_url=payload.attachment_url
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/policies/{policy_id}", response_model=PolicyDetailResponse, summary="Get Policy Details & Version History")
def get_policy_detail(
    policy_id: int,
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.get_policy_detail(conn, policy_id)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/policies/{policy_id}", response_model=PolicyDetailResponse, summary="Update Governance Policy Draft")
def update_policy(
    policy_id: int,
    payload: PolicyUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_any_permission("settings:manage", "institution:manage", "hostel:manage", "hostel:update"))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.update_policy(
                conn=conn,
                policy_id=policy_id,
                user_id=current_user["id"],
                title=payload.title,
                content=payload.content,
                description=payload.description,
                category=payload.category,
                effective_date=payload.effective_date,
                review_date=payload.review_date,
                change_summary=payload.change_summary
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/submit", response_model=PolicyDetailResponse, summary="Submit Policy for Review")
def submit_policy(
    policy_id: int,
    current_user: Dict[str, Any] = Depends(require_any_permission("settings:manage", "institution:manage", "hostel:manage", "hostel:update"))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.submit_policy(conn, policy_id, current_user["id"])
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/review", response_model=PolicyDetailResponse, summary="Claim Policy for Formal Review")
def start_policy_review(
    policy_id: int,
    current_user: Dict[str, Any] = Depends(require_any_permission("institution:manage", "settings:manage", "hostel:manage", "hostel:update"))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.start_review(conn, policy_id, current_user["id"])
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/approve", response_model=PolicyDetailResponse, summary="Approve Policy (Maker-Checker Enforced)")
def approve_policy(
    policy_id: int,
    payload: Optional[PolicyActionRequest] = None,
    current_user: Dict[str, Any] = Depends(require_any_permission("institution:manage", "settings:manage", "hostel:manage", "hostel:update"))
):
    with get_db_connection() as conn:
        try:
            notes = payload.notes if payload else None
            return GovernanceService.approve_policy(conn, policy_id, current_user["id"], notes)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/publish", response_model=PolicyDetailResponse, summary="Publish Approved Policy")
def publish_policy(
    policy_id: int,
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.publish_policy(conn, policy_id, current_user["id"])
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/revise", response_model=PolicyDetailResponse, summary="Revise Active Policy (New Version)")
def revise_policy(
    policy_id: int,
    payload: PolicyReviseRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["settings:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.revise_policy(
                conn, policy_id, payload.new_content, payload.change_summary, current_user["id"]
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/reject", response_model=PolicyDetailResponse, summary="Reject Submitted Policy")
def reject_policy(
    policy_id: int,
    payload: PolicyActionRequest,
    current_user: Dict[str, Any] = Depends(require_any_permission("institution:manage", "settings:manage"))
):
    with get_db_connection() as conn:
        try:
            reason = payload.notes or "Administrative rejection during review"
            return GovernanceService.reject_policy(conn, policy_id, current_user["id"], reason)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/supersede", response_model=PolicyDetailResponse, summary="Supersede Active Policy")
def supersede_policy(
    policy_id: int,
    superseding_policy_id: int = Query(..., description="ID of the superseding policy"),
    current_user: Dict[str, Any] = Depends(require_any_permission("institution:manage", "hostel:manage"))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.supersede_policy(conn, policy_id, superseding_policy_id, current_user["id"])
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/policies/{policy_id}/archive", response_model=PolicyDetailResponse, summary="Archive Policy")
def archive_policy(
    policy_id: int,
    payload: Optional[PolicyActionRequest] = None,
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            reason = payload.notes if payload else None
            return GovernanceService.archive_policy(conn, policy_id, current_user["id"], reason)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# =============================================================================
# 5. CONFIGURATION INHERITANCE
# =============================================================================

@router.get("/configs/effective", response_model=EffectiveConfigResponse, summary="Get Effective Configuration via Inheritance Cascade")
def get_effective_config(
    key: str = Query(..., description="Configuration key"),
    department_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    campus_id: Optional[int] = Query(None),
    institution_id: int = Query(1),
    default: str = Query("", description="Default fallback"),
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        return GovernanceService.get_effective_config(
            conn=conn,
            config_key=key,
            department_id=department_id,
            hostel_id=hostel_id,
            campus_id=campus_id,
            institution_id=institution_id,
            fallback_default=default
        )


@router.get("/configs", response_model=List[ConfigResponse], summary="List Configuration Keys for Scope")
def list_configs(
    scope_type: str = Query(..., description="institution, campus, hostel, department"),
    scope_id: str = Query(..., description="Scope ID"),
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        return GovernanceService.list_configs_for_scope(conn, scope_type, scope_id)


@router.post("/configs", response_model=ConfigResponse, summary="Set Configuration Key for Scope")
def set_config(
    payload: ConfigSetRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["institutions.config.update", "institution:manage"]))
):
    with get_db_connection() as conn:
        return GovernanceService.set_config(
            conn=conn,
            scope_type=payload.scope_type,
            scope_id=payload.scope_id,
            config_key=payload.config_key,
            config_value=payload.config_value,
            is_secret=payload.is_secret,
            description=payload.description,
            user_id=current_user["id"]
        )


# =============================================================================
# 6. ADMINISTRATIVE CALENDAR
# =============================================================================

@router.get("/calendar", response_model=List[CalendarEventResponse], summary="List Administrative Calendar Events")
def list_calendar_events(
    scope_type: Optional[str] = Query(None),
    scope_id: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:read"]))
):
    with get_db_connection() as conn:
        return GovernanceService.list_calendar_events(conn, scope_type, scope_id, category, status)


@router.post("/calendar", response_model=CalendarEventResponse, status_code=status.HTTP_201_CREATED, summary="Create Administrative Calendar Event")
def create_calendar_event(
    payload: CalendarEventCreateRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["department.meetings:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        return GovernanceService.create_calendar_event(
            conn=conn,
            title=payload.title,
            category=payload.category,
            start_time=payload.start_time,
            end_time=payload.end_time,
            user_id=current_user["id"],
            description=payload.description,
            scope_type=payload.scope_type,
            scope_id=payload.scope_id,
            responsible_department_id=payload.responsible_department_id,
            responsible_user_id=payload.responsible_user_id,
            reminder_lead_hours=payload.reminder_lead_hours,
            is_recurring=payload.is_recurring
        )


@router.put("/calendar/{event_id}", response_model=CalendarEventResponse, summary="Update Administrative Calendar Event")
def update_calendar_event(
    event_id: int,
    payload: CalendarEventUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["department.meetings:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.update_calendar_event(
                conn, event_id, payload.title, payload.status, payload.start_time, payload.end_time, payload.description
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/calendar/{event_id}", summary="Delete Administrative Calendar Event")
def delete_calendar_event(
    event_id: int,
    current_user: Dict[str, Any] = Depends(require_permissions(["department.meetings:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        ok = GovernanceService.delete_calendar_event(conn, event_id)
        if not ok:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
        return {"success": True, "message": f"Event {event_id} deleted"}


# =============================================================================
# 7. INSPECTIONS & COMPLIANCE
# =============================================================================

@router.get("/inspections", summary="List Governance Compliance Inspections")
def list_inspections(
    scope_type: Optional[str] = Query(None),
    scope_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_permissions(["audit:read", "infrastructure:manage"]))
):
    with get_db_connection() as conn:
        return GovernanceService.list_inspections(conn, scope_type, scope_id, status, category)


@router.post("/inspections", response_model=InspectionDetailResponse, status_code=status.HTTP_201_CREATED, summary="Schedule Compliance Inspection")
def schedule_inspection(
    payload: InspectionScheduleRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["infrastructure:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        return GovernanceService.schedule_inspection(
            conn=conn,
            title=payload.title,
            category=payload.category,
            scope_type=payload.scope_type,
            scope_id=payload.scope_id,
            scheduled_date=payload.scheduled_date,
            lead_inspector_user_id=payload.lead_inspector_user_id,
            user_id=current_user["id"],
            secondary_inspector_user_id=payload.secondary_inspector_user_id,
            checklist=payload.checklist,
            inspection_code=payload.inspection_code
        )


@router.get("/inspections/{inspection_id}", response_model=InspectionDetailResponse, summary="Get Inspection Detail with Findings")
def get_inspection_detail(
    inspection_id: int,
    current_user: Dict[str, Any] = Depends(require_permissions(["audit:read", "infrastructure:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.get_inspection_detail(conn, inspection_id)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/inspections/{inspection_id}/findings", response_model=InspectionDetailResponse, summary="Record Inspection Checklist Findings")
def record_inspection_findings(
    inspection_id: int,
    payload: InspectionFindingsRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["infrastructure:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.record_inspection_findings(
                conn, inspection_id, payload.checklist_results, current_user["id"], payload.overall_remarks
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/inspections/actions/{action_id}", response_model=CorrectiveActionResponse, summary="Update Corrective Action Remediation")
def update_corrective_action(
    action_id: int,
    payload: CorrectiveActionUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_permissions(["infrastructure:manage", "maintenance:manage", "institution:manage"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.update_corrective_action(
                conn, action_id, payload.status, current_user["id"], payload.remediation_notes, payload.evidence_attachment_url
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/inspections/{inspection_id}/close", response_model=InspectionDetailResponse, summary="Verify & Close Compliance Inspection")
def verify_and_close_inspection(
    inspection_id: int,
    remarks: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_permissions(["institution:manage", "audit:read"]))
):
    with get_db_connection() as conn:
        try:
            return GovernanceService.verify_and_close_inspection(conn, inspection_id, current_user["id"], remarks)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
