"""Student & Parent/Guardian Self-Service Portals REST API Router.
Enterprise Edition v2.4.0 - Prompt 26/60 (Module 4.11).
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Request, status, HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.portal_dto import (
    StudentPreferencesDTO,
    ProfileUpdateRequestCreateDTO,
    ProfileUpdateRequestReviewDTO,
    AttendanceDisputeCreateDTO,
    AttendanceDisputeReviewDTO,
    StudentServiceRequestCreateDTO,
    StudentServiceRequestReviewDTO,
    GuardianRegistrationDTO,
    GuardianVerificationSubmitDTO,
    GuardianVerificationReviewDTO,
    StudentGuardianLinkCreateDTO,
    GuardianAccessScopesUpdateDTO,
    RelationshipRevocationDTO,
    GuardianRequestCreateDTO,
    GuardianRequestResponseDTO,
    PortalNotificationPreferencesDTO,
)
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_roles,
    verify_student_isolation,
)
from backend.app.services.portal_service import PortalService

router = APIRouter(prefix="/api/v1/portal", tags=["Portals - Student & Parent Self-Service"])


def _resolve_student_id(current_user: Dict[str, Any], requested_student_id: Optional[int] = None) -> int:
    """Resolve student ID enforcing strict student data isolation."""
    role = (current_user.get("active_role") or current_user.get("role") or "").lower()
    user_id = current_user.get("id") or current_user.get("user_id")

    if role == "student":
        # Students can strictly only access their own linked student record
        linked_s_id = current_user.get("linked_student_id")
        if not linked_s_id and user_id:
            conn = get_db_connection()
            try:
                c = conn.cursor()
                c.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,))
                row = c.fetchone()
                if row:
                    linked_s_id = row[0]
            finally:
                conn.close()

        if not linked_s_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student profile is not linked to your user account."
            )
        if requested_student_id and int(requested_student_id) != int(linked_s_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Security Violation: You are not authorized to view another student's profile."
            )
        return int(linked_s_id)

    # For staff / admins
    if requested_student_id:
        verify_student_isolation(requested_student_id, current_user)
        return int(requested_student_id)

    # Fallback to linked_student_id if available
    linked = current_user.get("linked_student_id")
    if linked:
        return int(linked)
    return 1


# =============================================================================
# 1. Student Self-Service Portal Endpoints
# =============================================================================

@router.get("/student/dashboard", response_model=Dict[str, Any])
def get_student_dashboard(
    request: Request,
    student_id: Optional[int] = Query(None, description="Optional target student ID for staff oversight"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve full student dashboard telemetry."""
    target_sid = _resolve_student_id(current_user, student_id)
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id", 0)
        role = current_user.get("active_role") or current_user.get("role", "student")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        data = PortalService.get_student_dashboard(conn, target_sid)
        PortalService.log_portal_access(
            conn, user_id, role, "VIEW_STUDENT_DASHBOARD", "student_dashboard",
            str(target_sid), target_sid, "Success", ip, ua
        )
        return data
    finally:
        conn.close()


@router.get("/student/preferences", response_model=Dict[str, Any])
def get_student_preferences(
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve student UI preferences."""
    target_sid = _resolve_student_id(current_user, student_id)
    conn = get_db_connection()
    try:
        return PortalService.get_student_preferences(conn, target_sid)
    finally:
        conn.close()


@router.put("/student/preferences", response_model=Dict[str, Any])
def update_student_preferences(
    dto: StudentPreferencesDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update student UI preferences."""
    target_sid = _resolve_student_id(current_user)
    conn = get_db_connection()
    try:
        return PortalService.update_student_preferences(conn, target_sid, dto)
    finally:
        conn.close()


@router.post("/student/profile-update-requests", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_profile_update_request(
    dto: ProfileUpdateRequestCreateDTO,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit a request to update permitted profile fields."""
    target_sid = _resolve_student_id(current_user)
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id", 0)
        role = current_user.get("active_role") or current_user.get("role", "student")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        res = PortalService.create_profile_update_request(conn, target_sid, dto)
        PortalService.log_portal_access(
            conn, user_id, role, "SUBMIT_PROFILE_UPDATE_REQUEST", "profile_update_request",
            res["request_code"], target_sid, "Success", ip, ua, f"Field: {dto.field_name}"
        )
        return res
    finally:
        conn.close()


@router.get("/student/profile-update-requests", response_model=List[Dict[str, Any]])
def list_student_profile_update_requests(
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List profile update requests for the student."""
    target_sid = _resolve_student_id(current_user, student_id)
    conn = get_db_connection()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT id, request_code, field_name, old_value, new_value, reason,
                   supporting_document_url, status, reviewed_by, reviewed_at, review_notes, created_at
            FROM portal_student_profile_update_requests
            WHERE student_id = ?
            ORDER BY id DESC;
        """, (target_sid,))
        return [
            {
                "id": r[0], "request_code": r[1], "field_name": r[2], "old_value": r[3],
                "new_value": r[4], "reason": r[5], "supporting_document_url": r[6],
                "status": r[7], "reviewed_by": r[8], "reviewed_at": r[9],
                "review_notes": r[10], "created_at": r[11]
            }
            for r in c.fetchall()
        ]
    finally:
        conn.close()


@router.post("/student/attendance-disputes", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_attendance_dispute(
    dto: AttendanceDisputeCreateDTO,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit an attendance dispute for an incorrectly marked session."""
    target_sid = _resolve_student_id(current_user)
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id", 0)
        role = current_user.get("active_role") or current_user.get("role", "student")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        res = PortalService.create_attendance_dispute(conn, target_sid, dto)
        PortalService.log_portal_access(
            conn, user_id, role, "SUBMIT_ATTENDANCE_DISPUTE", "attendance_dispute",
            res["dispute_code"], target_sid, "Success", ip, ua, f"Date: {dto.attendance_date}"
        )
        return res
    finally:
        conn.close()


@router.get("/student/attendance-disputes", response_model=List[Dict[str, Any]])
def list_student_attendance_disputes(
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List attendance disputes for the student."""
    target_sid = _resolve_student_id(current_user, student_id)
    conn = get_db_connection()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT id, dispute_code, attendance_id, attendance_date, recorded_status,
                   claimed_status, reason, supporting_document_url, status,
                   reviewed_by, reviewed_at, resolution_remarks, created_at
            FROM portal_student_attendance_disputes
            WHERE student_id = ?
            ORDER BY id DESC;
        """, (target_sid,))
        return [
            {
                "id": r[0], "dispute_code": r[1], "attendance_id": r[2], "attendance_date": r[3],
                "recorded_status": r[4], "claimed_status": r[5], "reason": r[6],
                "supporting_document_url": r[7], "status": r[8], "reviewed_by": r[9],
                "reviewed_at": r[10], "resolution_remarks": r[11], "created_at": r[12]
            }
            for r in c.fetchall()
        ]
    finally:
        conn.close()


@router.post("/student/service-requests", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_student_service_request(
    dto: StudentServiceRequestCreateDTO,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit a room change, mess feedback, or general service request."""
    target_sid = _resolve_student_id(current_user)
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id", 0)
        role = current_user.get("active_role") or current_user.get("role", "student")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        res = PortalService.create_student_service_request(conn, target_sid, dto)
        PortalService.log_portal_access(
            conn, user_id, role, "SUBMIT_SERVICE_REQUEST", "student_service_request",
            res["request_code"], target_sid, "Success", ip, ua, f"Type: {dto.request_type}"
        )
        return res
    finally:
        conn.close()


@router.get("/student/service-requests", response_model=List[Dict[str, Any]])
def list_student_service_requests(
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List service requests submitted by the student."""
    target_sid = _resolve_student_id(current_user, student_id)
    conn = get_db_connection()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT id, request_code, request_type, category, subject, description,
                   priority, status, assigned_department, assigned_to, resolution_notes, resolved_at, created_at
            FROM portal_student_service_requests
            WHERE student_id = ?
            ORDER BY id DESC;
        """, (target_sid,))
        return [
            {
                "id": r[0], "request_code": r[1], "request_type": r[2], "category": r[3],
                "subject": r[4], "description": r[5], "priority": r[6], "status": r[7],
                "assigned_department": r[8], "assigned_to": r[9], "resolution_notes": r[10],
                "resolved_at": r[11], "created_at": r[12]
            }
            for r in c.fetchall()
        ]
    finally:
        conn.close()


@router.get("/student/notifications/preferences", response_model=Dict[str, Any])
def get_student_notification_preferences(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get notification preferences for the student."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.get_notification_preferences(conn, user_id, "Student")
    finally:
        conn.close()


@router.put("/student/notifications/preferences", response_model=Dict[str, Any])
def update_student_notification_preferences(
    dto: PortalNotificationPreferencesDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update notification preferences for the student."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.update_notification_preferences(conn, user_id, "Student", dto)
    finally:
        conn.close()


# =============================================================================
# 2. Parent/Guardian Self-Service Portal Endpoints
# =============================================================================

@router.post("/guardian/register", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def register_guardian(
    dto: GuardianRegistrationDTO,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register parent/guardian details and link to initial ward."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        role = current_user.get("active_role") or current_user.get("role", "parent_guardian")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        res = PortalService.register_guardian(conn, user_id, dto)
        PortalService.log_portal_access(
            conn, user_id, role, "REGISTER_GUARDIAN_ACCOUNT", "guardian_account",
            str(res.get("relationship_id")), res.get("student_id"), "Success", ip, ua
        )
        return res
    finally:
        conn.close()


@router.post("/guardian/verification", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def submit_guardian_verification(
    dto: GuardianVerificationSubmitDTO,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit KYC verification documents for guardian institutional approval."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        role = current_user.get("active_role") or current_user.get("role", "parent_guardian")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        res = PortalService.submit_guardian_verification(conn, user_id, dto)
        PortalService.log_portal_access(
            conn, user_id, role, "SUBMIT_GUARDIAN_KYC", "guardian_verification",
            res["verification_code"], None, "Success", ip, ua
        )
        return res
    finally:
        conn.close()


@router.get("/guardian/dashboard", response_model=Dict[str, Any])
def get_guardian_dashboard(
    request: Request,
    student_id: Optional[int] = Query(None, description="Target linked ward ID for multi-student view"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve guardian dashboard telemetry strictly filtered by granted access scopes."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        role = current_user.get("active_role") or current_user.get("role", "parent_guardian")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        data = PortalService.get_guardian_dashboard(conn, user_id, student_id)
        PortalService.log_portal_access(
            conn, user_id, role, "VIEW_GUARDIAN_DASHBOARD", "guardian_dashboard",
            str(student_id) if student_id else None, student_id, "Success", ip, ua
        )
        return data
    finally:
        conn.close()


@router.post("/guardian/requests", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_guardian_request(
    dto: GuardianRequestCreateDTO,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit a formal guardian inquiry or communication request for an active linked ward."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        role = current_user.get("active_role") or current_user.get("role", "parent_guardian")
        ip = request.client.host if request.client else "127.0.0.1"
        ua = request.headers.get("user-agent", "Unknown")

        res = PortalService.create_guardian_request(conn, user_id, dto)
        PortalService.log_portal_access(
            conn, user_id, role, "SUBMIT_GUARDIAN_REQUEST", "guardian_request",
            res["request_code"], dto.student_id, "Success", ip, ua, f"Category: {dto.category}"
        )
        return res
    finally:
        conn.close()


@router.get("/guardian/requests", response_model=List[Dict[str, Any]])
def list_guardian_requests(
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List communication requests submitted by the guardian."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.list_guardian_requests(conn, guardian_user_id=user_id, student_id=student_id)
    finally:
        conn.close()


@router.get("/guardian/notifications/preferences", response_model=Dict[str, Any])
def get_guardian_notification_preferences(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get notification preferences for the guardian."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.get_notification_preferences(conn, user_id, "Guardian")
    finally:
        conn.close()


@router.put("/guardian/notifications/preferences", response_model=Dict[str, Any])
def update_guardian_notification_preferences(
    dto: PortalNotificationPreferencesDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update notification preferences for the guardian."""
    user_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.update_notification_preferences(conn, user_id, "Guardian", dto)
    finally:
        conn.close()


# =============================================================================
# 3. Portal Administration & Oversight Endpoints
# =============================================================================

@router.get(
    "/admin/profile-update-requests",
    response_model=List[Dict[str, Any]],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))]
)
def list_admin_profile_requests(
    status_filter: Optional[str] = Query("Pending"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List student profile update requests for administrative review."""
    conn = get_db_connection()
    try:
        c = conn.cursor()
        query = """
            SELECT r.id, r.request_code, r.student_id, r.field_name, r.old_value, r.new_value,
                   r.reason, r.supporting_document_url, r.status, r.created_at,
                   s.first_name, s.last_name, s.student_id as roll_no
            FROM portal_student_profile_update_requests r
            JOIN students s ON r.student_id = s.id
        """
        params = []
        if status_filter and status_filter.lower() != "all":
            query += " WHERE r.status = ?"
            params.append(status_filter)
        query += " ORDER BY r.id DESC;"
        c.execute(query, tuple(params))
        return [
            {
                "id": r[0], "request_code": r[1], "student_id": r[2], "field_name": r[3],
                "old_value": r[4], "new_value": r[5], "reason": r[6], "supporting_document_url": r[7],
                "status": r[8], "created_at": r[9], "student_name": f"{r[10]} {r[11]}", "roll_no": r[12]
            }
            for r in c.fetchall()
        ]
    finally:
        conn.close()


@router.post(
    "/admin/profile-update-requests/{request_id}/review",
    response_model=Dict[str, Any],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))]
)
def review_profile_update_request(
    request_id: int,
    dto: ProfileUpdateRequestReviewDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Approve or reject a student profile update request."""
    admin_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.review_profile_update_request(conn, request_id, admin_id, dto)
    finally:
        conn.close()


@router.get(
    "/admin/attendance-disputes",
    response_model=List[Dict[str, Any]],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))]
)
def list_admin_attendance_disputes(
    status_filter: Optional[str] = Query("Pending"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List attendance disputes for administrative review."""
    conn = get_db_connection()
    try:
        c = conn.cursor()
        query = """
            SELECT d.id, d.dispute_code, d.student_id, d.attendance_id, d.attendance_date,
                   d.recorded_status, d.claimed_status, d.reason, d.supporting_document_url,
                   d.status, d.created_at, s.first_name, s.last_name, s.student_id as roll_no
            FROM portal_student_attendance_disputes d
            JOIN students s ON d.student_id = s.id
        """
        params = []
        if status_filter and status_filter.lower() != "all":
            query += " WHERE d.status = ?"
            params.append(status_filter)
        query += " ORDER BY d.id DESC;"
        c.execute(query, tuple(params))
        return [
            {
                "id": r[0], "dispute_code": r[1], "student_id": r[2], "attendance_id": r[3],
                "attendance_date": r[4], "recorded_status": r[5], "claimed_status": r[6],
                "reason": r[7], "supporting_document_url": r[8], "status": r[9],
                "created_at": r[10], "student_name": f"{r[11]} {r[12]}", "roll_no": r[13]
            }
            for r in c.fetchall()
        ]
    finally:
        conn.close()


@router.post(
    "/admin/attendance-disputes/{dispute_id}/review",
    response_model=Dict[str, Any],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))]
)
def review_attendance_dispute(
    dispute_id: int,
    dto: AttendanceDisputeReviewDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Approve or reject a student attendance dispute."""
    admin_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.review_attendance_dispute(conn, dispute_id, admin_id, dto)
    finally:
        conn.close()


@router.get(
    "/admin/guardian-verifications",
    response_model=List[Dict[str, Any]],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden"))]
)
def list_guardian_verifications(
    status_filter: Optional[str] = Query("Pending"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List guardian KYC submissions for verification."""
    conn = get_db_connection()
    try:
        c = conn.cursor()
        query = """
            SELECT v.id, v.verification_code, v.guardian_user_id, v.government_id_type,
                   v.id_document_masked, v.document_proof_url, v.verification_status,
                   v.created_at, u.first_name, u.last_name, u.email, u.phone
            FROM guardian_verifications v
            JOIN users u ON v.guardian_user_id = u.id
        """
        params = []
        if status_filter and status_filter.lower() != "all":
            query += " WHERE v.verification_status = ?"
            params.append(status_filter)
        query += " ORDER BY v.id DESC;"
        c.execute(query, tuple(params))
        return [
            {
                "id": r[0], "verification_code": r[1], "guardian_user_id": r[2],
                "government_id_type": r[3], "id_document_masked": r[4],
                "document_proof_url": r[5], "status": r[6], "created_at": r[7],
                "guardian_name": f"{r[8]} {r[9]}", "email": r[10], "phone": r[11]
            }
            for r in c.fetchall()
        ]
    finally:
        conn.close()


@router.post(
    "/admin/guardian-verifications/{verification_id}/review",
    response_model=Dict[str, Any],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden"))]
)
def review_guardian_verification(
    verification_id: int,
    dto: GuardianVerificationReviewDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Approve or reject a guardian KYC verification."""
    admin_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.review_guardian_verification(conn, verification_id, admin_id, dto)
    finally:
        conn.close()


@router.post(
    "/admin/links",
    response_model=Dict[str, Any],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden"))]
)
def link_student_guardian(
    dto: StudentGuardianLinkCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Establish an authorized student-guardian relationship."""
    admin_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.link_student_guardian(conn, admin_id, dto)
    finally:
        conn.close()


@router.post(
    "/admin/links/{relationship_id}/revoke",
    response_model=Dict[str, Any],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden"))]
)
def revoke_student_guardian_link(
    relationship_id: int,
    dto: RelationshipRevocationDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Revoke an active student-guardian relationship."""
    admin_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.revoke_student_guardian_link(conn, relationship_id, admin_id, dto)
    finally:
        conn.close()


@router.put(
    "/admin/links/{relationship_id}/scopes",
    response_model=Dict[str, Any],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden"))]
)
def update_guardian_access_scopes(
    relationship_id: int,
    dto: GuardianAccessScopesUpdateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update granular access consent scopes for a student-guardian link."""
    admin_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.update_guardian_access_scopes(conn, relationship_id, admin_id, dto)
    finally:
        conn.close()


@router.post(
    "/admin/guardian-requests/{request_id}/respond",
    response_model=Dict[str, Any],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))]
)
def respond_guardian_request(
    request_id: int,
    dto: GuardianRequestResponseDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Provide official institutional response to a guardian inquiry."""
    admin_id = current_user.get("id") or current_user.get("user_id")
    conn = get_db_connection()
    try:
        return PortalService.respond_guardian_request(conn, request_id, admin_id, dto)
    finally:
        conn.close()


@router.get(
    "/admin/audit-logs",
    response_model=List[Dict[str, Any]],
    dependencies=[Depends(require_roles("super_admin", "hostel_admin"))]
)
def list_portal_audit_logs(
    user_id: Optional[int] = Query(None),
    student_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Inspect portal security and access audit logs."""
    conn = get_db_connection()
    try:
        c = conn.cursor()
        query = """
            SELECT l.id, l.log_code, l.user_id, l.role, l.action, l.resource_type,
                   l.resource_id, l.student_id, l.status, l.ip_address, l.user_agent,
                   l.details, l.created_at, u.username
            FROM portal_access_logs l
            LEFT JOIN users u ON l.user_id = u.id
        """
        clauses = []
        params = []
        if user_id:
            clauses.append("l.user_id = ?")
            params.append(user_id)
        if student_id:
            clauses.append("l.student_id = ?")
            params.append(student_id)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += f" ORDER BY l.id DESC LIMIT {limit};"

        c.execute(query, tuple(params))
        return [
            {
                "id": r[0], "log_code": r[1], "user_id": r[2], "role": r[3], "action": r[4],
                "resource_type": r[5], "resource_id": r[6], "student_id": r[7], "status": r[8],
                "ip_address": r[9], "user_agent": r[10], "details": r[11],
                "created_at": r[12], "username": r[13]
            }
            for r in c.fetchall()
        ]
    finally:
        conn.close()
