"""Student Dossiers, Master Records, and Official Letters REST API Router.

Milestone: M2.1 Admissions, Room Allocation & Student Records
Roles: Hostel Clerk (Role #17), Warden (Role #3), Student Resident (Role #5), Super Admin (Role #1)
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.database.connection import get_db_connection
from backend.app.models.admission_dto import (
    StudentLetterCreate,
    StudentLetterResponse,
)
from backend.app.services.admission_service import AdmissionService
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_roles,
    verify_student_isolation,
)

router = APIRouter(prefix="/api/v1/students", tags=["Student Records & Dossiers"])


@router.get("", response_model=List[Dict[str, Any]])
def list_students(
    branch: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    gender: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden", "hostel_clerk", "admission_officer", "hostel_allotment_officer", "accountant", "tqm_auditor"))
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


@router.get("/{student_id}")
def get_student_dossier(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve 360-degree holistic student dossier (profile, room history, dues, attendance, letters)."""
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
            VALUES (?, ?, 'STUDENT_ARCHIVED', 'student', ?, ?, '127.0.0.1', 1.0)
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
