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
