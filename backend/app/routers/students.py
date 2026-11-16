"""Student Dossiers, Master Records, 360° Profile & Lifecycle REST API Router.

Milestone: M2.1 & M2.2 (Phase 06 & Phase 07 of 60)
Roles:
- Super Admin, Institutional Admin, Academic Admin, Chief Warden, Warden, Clerk, Student, Parent
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.database.connection import get_db_connection
from backend.app.models.admission_dto import (
    StudentLetterCreate,
    StudentLetterResponse,
)
from backend.app.models.lifecycle_dto import (
    Student360ProfileResponse,
    StudentStatusChangeRequest,
    StudentStatusHistoryResponse,
    AcademicProgressionRequest,
    AcademicProgressionResponse,
    BulkPromotionPreviewRequest,
    BulkPromotionPreviewResponse,
    BulkPromotionExecuteRequest,
    BulkPromotionResponse,
    StudentTransferRequest,
    StudentTransferReviewRequest,
    StudentTransferResponse,
    ProgrammeChangeRequest,
    ProgrammeChangeReviewRequest,
    ProgrammeChangeResponse,
    InterruptionRequest,
    InterruptionReviewRequest,
    RejoiningRequest,
    RejoiningReviewRequest,
    InterruptionResponse,
    StudentExitRequest,
    StudentClearanceUpdateRequest,
    StudentExitApprovalRequest,
    StudentExitResponse,
    StudentTimelineEventResponse,
    LifecycleDashboardKPIs,
)
from backend.app.services.admission_service import AdmissionService
from backend.app.services.lifecycle_service import LifecycleService
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_roles,
    verify_student_isolation,
)

router = APIRouter(prefix="/api/v1/students", tags=["Student Lifecycle & 360° Dossiers"])


# =========================================================================
# 1. LIST STUDENTS & DIRECTORY (PRESERVED)
# =========================================================================

@router.get("", response_model=List[Dict[str, Any]])
def list_students(
    branch: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    gender: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "institutional_admin", "warden", "assistant_warden", "hostel_clerk", "admission_officer", "hostel_allotment_officer", "accountant", "tqm_auditor"))
) -> List[Dict[str, Any]]:
    """List student master records with filtering and search."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = """
            SELECT 
                s.*,
                ra.id as current_allocation_id,
                r.room_number,
                b.bed_number,
                h.name as hostel_name
            FROM students s
            LEFT JOIN room_allocations ra ON s.id = ra.student_id AND ra.allocation_status = 'Active'
            LEFT JOIN rooms r ON ra.room_id = r.id
            LEFT JOIN beds b ON ra.bed_id = b.id
            LEFT JOIN floors f ON r.floor_id = f.id
            LEFT JOIN buildings bld ON f.building_id = bld.id
            LEFT JOIN hostels h ON bld.hostel_id = h.id
            WHERE 1=1
        """
        params: List[Any] = []
        if branch:
            query += " AND s.branch = ?"
            params.append(branch)
        if academic_year:
            query += " AND s.academic_year = ?"
            params.append(academic_year)
        if gender:
            query += " AND s.gender = ?"
            params.append(gender)
        if status:
            query += " AND s.status = ?"
            params.append(status)
        if search:
            query += " AND (s.first_name LIKE ? OR s.last_name LIKE ? OR s.student_id LIKE ? OR s.email LIKE ?)"
            term = f"%{search.strip()}%"
            params.extend([term, term, term, term])

        query += " ORDER BY s.id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# =========================================================================
# 2. LIFECYCLE DASHBOARD KPIS (STATIC ROUTE)
# =========================================================================

@router.get("/lifecycle/kpis", response_model=LifecycleDashboardKPIs)
def get_lifecycle_kpis(
    institution_id: int = Query(1),
    campus_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin", "warden", "assistant_warden", "hostel_clerk", "admission_officer", "tqm_auditor"))
) -> Dict[str, Any]:
    """Retrieve real database-driven KPIs for the student lifecycle management dashboard."""
    conn = get_db_connection()
    try:
        return LifecycleService.get_lifecycle_dashboard_kpis(conn, institution_id, campus_id)
    finally:
        conn.close()


# =========================================================================
# 3. BULK ACADEMIC PROMOTION (STATIC ROUTES)
# =========================================================================

@router.post("/progression/bulk-preview", response_model=BulkPromotionPreviewResponse)
def preview_bulk_promotion(
    data: BulkPromotionPreviewRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Preview students eligible for bulk academic promotion with hold/ineligibility diagnostics."""
    conn = get_db_connection()
    try:
        return LifecycleService.preview_bulk_promotion(conn, data)
    finally:
        conn.close()


@router.post("/progression/bulk-execute", response_model=BulkPromotionResponse)
def execute_bulk_promotion(
    data: BulkPromotionExecuteRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Atomically execute bulk academic promotion with batch record and exception reporting."""
    conn = get_db_connection()
    try:
        return LifecycleService.execute_bulk_promotion(conn, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 4. STUDENT TRANSFERS (STATIC ROUTES)
# =========================================================================

@router.post("/transfers", response_model=StudentTransferResponse, status_code=status.HTTP_201_CREATED)
def submit_transfer_request(
    data: StudentTransferRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit transfer request across campuses, departments, programmes, hostels, or institutions."""
    verify_student_isolation(data.student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.create_transfer_request(conn, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.get("/transfers", response_model=List[StudentTransferResponse])
def list_transfer_requests(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    transfer_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List transfer requests with optional filters."""
    if student_id:
        verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.list_transfers(conn, student_id, status, transfer_type)
    finally:
        conn.close()


@router.post("/transfers/{transfer_id}/review")
def review_transfer(
    transfer_id: int,
    data: StudentTransferReviewRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin", "chief_warden"))
) -> Dict[str, Any]:
    """Approve or reject student transfer request with state updates."""
    conn = get_db_connection()
    try:
        return LifecycleService.review_transfer_request(conn, transfer_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 5. PROGRAMME CHANGES (STATIC ROUTES)
# =========================================================================

@router.post("/programme-changes", response_model=ProgrammeChangeResponse, status_code=status.HTTP_201_CREATED)
def request_programme_change(
    data: ProgrammeChangeRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit academic programme or branch change request."""
    verify_student_isolation(data.student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.create_programme_change_request(conn, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.get("/programme-changes", response_model=List[ProgrammeChangeResponse])
def list_programme_changes(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List programme change requests."""
    if student_id:
        verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        q = "SELECT * FROM student_programme_changes WHERE 1=1"
        p = []
        if student_id:
            q += " AND student_id = ?"
            p.append(student_id)
        if status:
            q += " AND status = ?"
            p.append(status)
        q += " ORDER BY id DESC;"
        rows = cursor.execute(q, p).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/programme-changes/{request_id}/review")
def review_programme_change(
    request_id: int,
    data: ProgrammeChangeReviewRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Approve or reject programme change request."""
    conn = get_db_connection()
    try:
        return LifecycleService.review_programme_change_request(conn, request_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 6. ACADEMIC INTERRUPTIONS & REJOINING (STATIC ROUTES)
# =========================================================================

@router.post("/interruptions", response_model=InterruptionResponse, status_code=status.HTTP_201_CREATED)
def request_academic_interruption(
    data: InterruptionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Request formal long-term academic interruption (medical, personal, break)."""
    verify_student_isolation(data.student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.create_academic_interruption(conn, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.get("/interruptions", response_model=List[InterruptionResponse])
def list_interruptions(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List academic interruption applications."""
    if student_id:
        verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        q = "SELECT * FROM student_academic_interruptions WHERE 1=1"
        p = []
        if student_id:
            q += " AND student_id = ?"
            p.append(student_id)
        if status:
            q += " AND status = ?"
            p.append(status)
        q += " ORDER BY id DESC;"
        rows = cursor.execute(q, p).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/interruptions/{interruption_id}/review")
def review_interruption(
    interruption_id: int,
    data: InterruptionReviewRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin", "chief_warden"))
) -> Dict[str, Any]:
    """Approve or reject academic interruption, transitioning student to On Leave."""
    conn = get_db_connection()
    try:
        return LifecycleService.review_interruption(conn, interruption_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.post("/interruptions/{interruption_id}/rejoin")
def request_rejoining(
    interruption_id: int,
    data: RejoiningRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit formal rejoining application following interruption."""
    conn = get_db_connection()
    try:
        return LifecycleService.request_rejoining(conn, interruption_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.post("/interruptions/{interruption_id}/approve-rejoin")
def approve_rejoining(
    interruption_id: int,
    data: RejoiningReviewRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Approve student rejoining and restore student status to Active."""
    conn = get_db_connection()
    try:
        return LifecycleService.approve_rejoining(conn, interruption_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 7. GRADUATION, WITHDRAWAL & EXIT WORKFLOWS (STATIC ROUTES)
# =========================================================================

@router.post("/exits", response_model=StudentExitResponse, status_code=status.HTTP_201_CREATED)
def initiate_student_exit(
    data: StudentExitRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Initiate student exit (Withdrawal, Graduation, Expulsion) with multi-department clearance routing."""
    verify_student_isolation(data.student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.initiate_student_exit(conn, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.get("/exits", response_model=List[StudentExitResponse])
def list_student_exits(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    exit_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List exit and clearance requests."""
    if student_id:
        verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        q = """
            SELECT ser.*, s.student_id as student_code
            FROM student_exit_records ser
            JOIN students s ON ser.student_id = s.id
            WHERE 1=1
        """
        p = []
        if student_id:
            q += " AND ser.student_id = ?"
            p.append(student_id)
        if status:
            q += " AND ser.status = ?"
            p.append(status)
        if exit_type:
            q += " AND ser.exit_type = ?"
            p.append(exit_type)
        q += " ORDER BY ser.id DESC;"
        rows = cursor.execute(q, p).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/exits/{exit_id}/clearance")
def update_department_clearance(
    exit_id: int,
    data: StudentClearanceUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin", "warden", "accountant", "hostel_clerk"))
) -> Dict[str, Any]:
    """Update department clearance (hostel, finance, inventory, library, security)."""
    conn = get_db_connection()
    try:
        return LifecycleService.update_clearance(conn, exit_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.post("/exits/{exit_id}/finalize")
def finalize_student_exit(
    exit_id: int,
    data: StudentExitApprovalRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin", "chief_warden"))
) -> Dict[str, Any]:
    """Finalize student exit after clearance verification, release bed quota, and transition state."""
    conn = get_db_connection()
    try:
        return LifecycleService.finalize_student_exit(conn, exit_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 8. PRESERVED LETTER MANAGEMENT ROUTES
# =========================================================================

@router.get("/letters/{letter_id}", response_model=StudentLetterResponse)
def get_letter_by_id(
    letter_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve official student letter or certificate by ID."""
    conn = get_db_connection()
    try:
        letter = AdmissionService.get_student_letter_by_id(conn, letter_id)
        verify_student_isolation(letter["student_id"], current_user)
        return letter
    finally:
        conn.close()


# =========================================================================
# 9. STUDENT-SPECIFIC ROUTES ({student_id} PARAMETERIZED)
# =========================================================================

@router.get("/{student_id}/360", response_model=Student360ProfileResponse)
def get_student_360_profile(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve holistic Student 360° Profile organized into 7 standardized sections."""
    verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.get_student_360_profile(conn, student_id, current_user)
    finally:
        conn.close()


@router.post("/{student_id}/status")
def change_student_status(
    student_id: int,
    data: StudentStatusChangeRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin", "chief_warden", "admission_officer"))
) -> Dict[str, Any]:
    """Execute validated student lifecycle status change with reason and audit history."""
    conn = get_db_connection()
    try:
        role_name = current_user.get("active_role") or current_user.get("role") or "admin"
        return LifecycleService.change_student_status(conn, student_id, data, actor_user_id=current_user["id"], actor_role=role_name)
    finally:
        conn.close()


@router.get("/{student_id}/status-history", response_model=List[StudentStatusHistoryResponse])
def get_status_history(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Retrieve complete status change history for student."""
    verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.get_student_status_history(conn, student_id)
    finally:
        conn.close()


@router.post("/{student_id}/progression", response_model=AcademicProgressionResponse)
def record_student_progression(
    student_id: int,
    data: AcademicProgressionRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Record individual academic progression, semester promotion, or repeat decision."""
    conn = get_db_connection()
    try:
        return LifecycleService.record_academic_progression(conn, student_id, data, actor_user_id=current_user["id"])
    finally:
        conn.close()


@router.get("/{student_id}/progression", response_model=List[Dict[str, Any]])
def get_progression_history(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Retrieve academic progression history for student."""
    verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.get_progression_history(conn, student_id)
    finally:
        conn.close()


@router.get("/{student_id}/timeline", response_model=List[StudentTimelineEventResponse])
def get_student_timeline(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Retrieve chronological, immutable student lifecycle timeline stream."""
    verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        return LifecycleService.get_student_timeline(conn, student_id)
    finally:
        conn.close()


@router.get("/{student_id}")
def get_student_dossier(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve student dossier (profile, room history, dues, attendance, letters)."""
    verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        return AdmissionService.get_student_dossier(conn, student_id)
    finally:
        conn.close()


@router.post("/{student_id}/letters", status_code=status.HTTP_201_CREATED, response_model=StudentLetterResponse)
def issue_letter(
    student_id: int,
    data: StudentLetterCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden", "hostel_clerk"))
) -> Dict[str, Any]:
    """Generate and issue official student letter or certificate (bonafide, clearance, etc.)."""
    conn = get_db_connection()
    try:
        return AdmissionService.issue_student_letter(
            conn=conn,
            student_id=student_id,
            data=data,
            issued_by_user_id=current_user["id"]
        )
    finally:
        conn.close()


@router.get("/{student_id}/letters", response_model=List[StudentLetterResponse])
def list_student_letters(
    student_id: int,
    letter_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List issued certificates and letters for student."""
    verify_student_isolation(student_id, current_user)
    conn = get_db_connection()
    try:
        return AdmissionService.list_student_letters(conn, student_id=student_id, letter_type=letter_type)
    finally:
        conn.close()


@router.post("/{student_id}/archive")
def archive_student(
    student_id: int,
    reason: Optional[str] = Query("Graduated or inactive student archive", description="Reason for archival"),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "institutional_admin", "hostel_clerk"))
) -> Dict[str, Any]:
    """Archive graduated, inactive, or expelled student record with audit log trail."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        student = cursor.execute("SELECT id, student_id, first_name, last_name, status FROM students WHERE id = ?", (student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student record not found.")
        
        new_status = "Graduated" if "graduat" in (reason or "").lower() else "Withdrawn"
        cursor.execute("UPDATE students SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, student_id))
        cursor.execute("""
            INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, ip_address, latency_ms)
            VALUES (?, ?, 'STUDENT_ARCHIVED', 'students', ?, ?, '127.0.0.1', 1.0)
        """, (current_user["id"], current_user.get("username", "admin"), str(student_id), f"Archived student #{student_id} ({student['student_id']}) to {new_status}: {reason}"))
        conn.commit()
        return {
            "status": new_status,
            "student_id": student_id,
            "roll_no": student["student_id"],
            "name": f"{student['first_name']} {student['last_name']}",
            "reason": reason,
            "archived_by": current_user.get("username", "admin")
        }
    finally:
        conn.close()
