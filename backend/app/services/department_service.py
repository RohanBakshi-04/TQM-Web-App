"""Department Management Service for SA-03: Department Management.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (< 10ms SLA), Poka-Yoke Error Proofing, Zero-Defect Delivery
"""

from datetime import datetime
import json
import sqlite3
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from fastapi import HTTPException, status

from backend.app.models.department_dto import (
    DepartmentAnalyticsResponse,
    DepartmentCreate,
    DepartmentDetailResponse,
    DepartmentHierarchyNode,
    DepartmentLeadershipAssign,
    DepartmentLeadershipRecord,
    DepartmentListResponse,
    DepartmentResponsibilityCreate,
    DepartmentResponsibilityRecord,
    DepartmentResponsibilityUpdate,
    DepartmentResponse,
    DepartmentStaffAssign,
    DepartmentStaffListResponse,
    DepartmentStaffRecord,
    DepartmentStaffTransfer,
    DepartmentStatusUpdate,
    DepartmentUpdate,
)
from backend.app.services.cache_invalidation import CacheInvalidator
from backend.app.utils.logger import logger


CANONICAL_DEPARTMENT_CODES = {
    "EXEC_ADMIN", "HOSTEL_ADMIN", "ADMISSIONS", "FINANCE", "AUDIT_COMPLIANCE",
    "SECURITY_SAFETY", "MESS_FOOD", "MAINTENANCE", "HOUSEKEEPING", "LAUNDRY",
    "MEDICAL_WELFARE", "IT_SYSTEMS", "INVENTORY_ASSET", "PROCUREMENT_VENDOR",
    "STUDENT_SERVICES", "TRANSPORT_RECREATION", "GRIEVANCE_PROTECTION"
}


class DepartmentService:
    """Enterprise Department Management Service supporting Registry, Hierarchy, Leadership, Rostering & Analytics."""

    @staticmethod
    def _log_audit(
        conn: sqlite3.Connection,
        user_id: Optional[int],
        username: Optional[str],
        action: str,
        entity_name: str,
        entity_id: Any,
        details: str,
        latency_ms: float = 0.5,
    ) -> None:
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (user_id, username or "system", action, entity_name, str(entity_id), details, latency_ms),
            )
            conn.commit()
        except Exception as e:
            logger.warning(f"Failed to record audit log: {e}")

    # =============================================================
    # Module A: Department Registry & CRUD
    # =============================================================

    @classmethod
    def list_departments(
        cls,
        conn: sqlite3.Connection,
        category: Optional[str] = None,
        campus_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
        institution_id: int = 1,
    ) -> DepartmentListResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        query = """
            SELECT 
                d.id, d.code, d.name, d.description, d.category,
                d.parent_department_id, pd.name AS parent_department_name,
                d.institution_id, d.campus_id, c.name AS campus_name,
                d.head_user_id,
                CASE WHEN uh.id IS NOT NULL THEN (uh.first_name || ' ' || uh.last_name) ELSE NULL END AS head_user_name,
                d.deputy_head_user_id,
                CASE WHEN ud.id IS NOT NULL THEN (ud.first_name || ' ' || ud.last_name) ELSE NULL END AS deputy_head_user_name,
                d.admin_user_id,
                CASE WHEN ua.id IS NOT NULL THEN (ua.first_name || ' ' || ua.last_name) ELSE NULL END AS admin_user_name,
                d.contact_email, d.contact_phone, d.physical_location, d.operating_hours,
                d.budget_code, d.status, d.is_active,
                d.created_at, d.updated_at,
                (SELECT COUNT(*) FROM department_employee_assignments dea WHERE dea.department_id = d.id AND dea.status = 'Active') AS staff_count,
                (SELECT COUNT(*) FROM departments sub WHERE sub.parent_department_id = d.id) AS sub_departments_count
            FROM departments d
            LEFT JOIN departments pd ON d.parent_department_id = pd.id
            LEFT JOIN campuses c ON d.campus_id = c.id
            LEFT JOIN users uh ON d.head_user_id = uh.id
            LEFT JOIN users ud ON d.deputy_head_user_id = ud.id
            LEFT JOIN users ua ON d.admin_user_id = ua.id
            WHERE 1=1
        """
        params: List[Any] = []

        if institution_id:
            query += " AND (d.institution_id = ? OR d.institution_id IS NULL)"
            params.append(institution_id)
        if category:
            query += " AND LOWER(d.category) = LOWER(?)"
            params.append(category)
        if campus_id is not None:
            query += " AND d.campus_id = ?"
            params.append(campus_id)
        if status_filter:
            query += " AND LOWER(d.status) = LOWER(?)"
            params.append(status_filter)
        if search:
            query += " AND (LOWER(d.code) LIKE ? OR LOWER(d.name) LIKE ? OR LOWER(d.description) LIKE ?)"
            term = f"%{search.lower()}%"
            params.extend([term, term, term])

        query += " ORDER BY d.id ASC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        items: List[DepartmentResponse] = []
        active_cnt = 0
        inactive_cnt = 0
        review_cnt = 0

        for r in rows:
            st = r["status"] or "Active"
            if st == "Active":
                active_cnt += 1
            elif st in ("Inactive", "Archived"):
                inactive_cnt += 1
            elif st in ("Under_Review", "Suspended"):
                review_cnt += 1

            items.append(
                DepartmentResponse(
                    id=r["id"],
                    code=r["code"],
                    name=r["name"],
                    description=r["description"] or "",
                    category=r["category"] or "Administration",
                    parent_department_id=r["parent_department_id"],
                    parent_department_name=r["parent_department_name"],
                    institution_id=r["institution_id"] or 1,
                    campus_id=r["campus_id"],
                    campus_name=r["campus_name"],
                    head_user_id=r["head_user_id"],
                    head_user_name=r["head_user_name"],
                    deputy_head_user_id=r["deputy_head_user_id"],
                    deputy_head_user_name=r["deputy_head_user_name"],
                    admin_user_id=r["admin_user_id"],
                    admin_user_name=r["admin_user_name"],
                    contact_email=r["contact_email"] or "",
                    contact_phone=r["contact_phone"] or "",
                    physical_location=r["physical_location"] or "",
                    operating_hours=r["operating_hours"] or "09:00 - 17:00",
                    budget_code=r["budget_code"] or "",
                    status=st,
                    is_active=r["is_active"] if r["is_active"] is not None else 1,
                    staff_count=r["staff_count"] or 0,
                    sub_departments_count=r["sub_departments_count"] or 0,
                    created_at=str(r["created_at"]) if r["created_at"] else None,
                    updated_at=str(r["updated_at"]) if r["updated_at"] else None,
                )
            )

        elapsed_ms = (time.perf_counter() - t0) * 1000
        logger.debug(f"list_departments completed in {elapsed_ms:.2f}ms. Total: {len(items)}")

        return DepartmentListResponse(
            items=items,
            total=len(items),
            active_count=active_cnt,
            inactive_count=inactive_cnt,
            under_review_count=review_cnt,
        )

    @classmethod
    def get_department_by_id(cls, conn: sqlite3.Connection, dept_id: int) -> DepartmentResponse:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                d.id, d.code, d.name, d.description, d.category,
                d.parent_department_id, pd.name AS parent_department_name,
                d.institution_id, d.campus_id, c.name AS campus_name,
                d.head_user_id,
                CASE WHEN uh.id IS NOT NULL THEN (uh.first_name || ' ' || uh.last_name) ELSE NULL END AS head_user_name,
                d.deputy_head_user_id,
                CASE WHEN ud.id IS NOT NULL THEN (ud.first_name || ' ' || ud.last_name) ELSE NULL END AS deputy_head_user_name,
                d.admin_user_id,
                CASE WHEN ua.id IS NOT NULL THEN (ua.first_name || ' ' || ua.last_name) ELSE NULL END AS admin_user_name,
                d.contact_email, d.contact_phone, d.physical_location, d.operating_hours,
                d.budget_code, d.status, d.is_active,
                d.created_at, d.updated_at,
                (SELECT COUNT(*) FROM department_employee_assignments dea WHERE dea.department_id = d.id AND dea.status = 'Active') AS staff_count,
                (SELECT COUNT(*) FROM departments sub WHERE sub.parent_department_id = d.id) AS sub_departments_count
            FROM departments d
            LEFT JOIN departments pd ON d.parent_department_id = pd.id
            LEFT JOIN campuses c ON d.campus_id = c.id
            LEFT JOIN users uh ON d.head_user_id = uh.id
            LEFT JOIN users ud ON d.deputy_head_user_id = ud.id
            LEFT JOIN users ua ON d.admin_user_id = ua.id
            WHERE d.id = ?;
            """,
            (dept_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department with ID {dept_id} not found."
            )

        return DepartmentResponse(
            id=r["id"],
            code=r["code"],
            name=r["name"],
            description=r["description"] or "",
            category=r["category"] or "Administration",
            parent_department_id=r["parent_department_id"],
            parent_department_name=r["parent_department_name"],
            institution_id=r["institution_id"] or 1,
            campus_id=r["campus_id"],
            campus_name=r["campus_name"],
            head_user_id=r["head_user_id"],
            head_user_name=r["head_user_name"],
            deputy_head_user_id=r["deputy_head_user_id"],
            deputy_head_user_name=r["deputy_head_user_name"],
            admin_user_id=r["admin_user_id"],
            admin_user_name=r["admin_user_name"],
            contact_email=r["contact_email"] or "",
            contact_phone=r["contact_phone"] or "",
            physical_location=r["physical_location"] or "",
            operating_hours=r["operating_hours"] or "09:00 - 17:00",
            budget_code=r["budget_code"] or "",
            status=r["status"] or "Active",
            is_active=r["is_active"] if r["is_active"] is not None else 1,
            staff_count=r["staff_count"] or 0,
            sub_departments_count=r["sub_departments_count"] or 0,
            created_at=str(r["created_at"]) if r["created_at"] else None,
            updated_at=str(r["updated_at"]) if r["updated_at"] else None,
        )

    @classmethod
    def get_department_detail(cls, conn: sqlite3.Connection, dept_id: int) -> DepartmentDetailResponse:
        dept = cls.get_department_by_id(conn, dept_id)
        cursor = conn.cursor()

        # Sub departments
        cursor.execute("SELECT id FROM departments WHERE parent_department_id = ? ORDER BY id ASC;", (dept_id,))
        sub_ids = [row[0] for row in cursor.fetchall()]
        subs = [cls.get_department_by_id(conn, sid) for sid in sub_ids]

        # Leadership history
        leadership = cls.get_leadership_history(conn, dept_id)

        # Responsibilities
        responsibilities = cls.list_responsibilities(conn, dept_id)

        # Analytics
        analytics = cls.get_department_analytics(conn, dept_id)

        return DepartmentDetailResponse(
            department=dept,
            sub_departments=subs,
            leadership_history=leadership,
            responsibilities=responsibilities,
            analytics=analytics,
        )

    @classmethod
    def create_department(
        cls,
        conn: sqlite3.Connection,
        data: DepartmentCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        clean_code = data.code.strip().upper()
        clean_name = data.name.strip()

        # Poka-Yoke 1: Unique Code
        cursor.execute("SELECT id FROM departments WHERE UPPER(code) = ?;", (clean_code,))
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Violation: Department code '{clean_code}' already exists."
            )

        # Poka-Yoke 2: Valid Campus
        if data.campus_id is not None:
            cursor.execute("SELECT id FROM campuses WHERE id = ?;", (data.campus_id,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Poka-Yoke Violation: Campus ID {data.campus_id} does not exist."
                )

        # Poka-Yoke 3: Valid Parent Department
        if data.parent_department_id is not None:
            cursor.execute("SELECT id FROM departments WHERE id = ?;", (data.parent_department_id,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Poka-Yoke Violation: Parent Department ID {data.parent_department_id} does not exist."
                )

        # Poka-Yoke 4: Validate leadership users if provided
        for u_id, label in [
            (data.head_user_id, "Head"),
            (data.deputy_head_user_id, "Deputy Head"),
            (data.admin_user_id, "Admin User")
        ]:
            if u_id is not None:
                cursor.execute("SELECT id, is_active FROM users WHERE id = ?;", (u_id,))
                user_row = cursor.fetchone()
                if not user_row:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Poka-Yoke Violation: Assigned {label} user ID {u_id} does not exist."
                    )
                if not user_row[1]:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Poka-Yoke Violation: Assigned {label} user ID {u_id} is inactive."
                    )

        cursor.execute(
            """
            INSERT INTO departments (
                code, name, description, category, parent_department_id,
                institution_id, campus_id, head_user_id, deputy_head_user_id, admin_user_id,
                contact_email, contact_phone, physical_location, operating_hours,
                budget_code, status, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                clean_code,
                clean_name,
                data.description or "",
                data.category or "Administration",
                data.parent_department_id,
                data.institution_id or 1,
                data.campus_id,
                data.head_user_id,
                data.deputy_head_user_id,
                data.admin_user_id,
                data.contact_email or "",
                data.contact_phone or "",
                data.physical_location or "",
                data.operating_hours or "09:00 - 17:00",
                data.budget_code or "",
                data.status or "Active",
                1 if (data.status or "Active") == "Active" else 0,
            ),
        )
        new_dept_id = cursor.lastrowid
        conn.commit()

        # Record initial leadership history if head assigned
        user_id = current_user.get("user_id") or current_user.get("id")
        username = current_user.get("username")
        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        if data.head_user_id:
            cursor.execute(
                """
                INSERT INTO department_leadership_history (
                    department_id, user_id, role_type, appointment_status, start_date, notes, appointed_by_user_id
                ) VALUES (?, ?, 'Head', 'Active', ?, 'Initial Department Creation', ?);
                """,
                (new_dept_id, data.head_user_id, today_str, user_id),
            )
            conn.commit()

        # Cache Invalidation & Audit Logging
        CacheInvalidator.on_department_mutation(new_dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            user_id,
            username,
            "DEPARTMENT_CREATED",
            "departments",
            new_dept_id,
            f"Created department {clean_code} ('{clean_name}')",
            elapsed_ms,
        )

        return cls.get_department_by_id(conn, new_dept_id)

    @classmethod
    def update_department(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentUpdate,
        current_user: Dict[str, Any]
    ) -> DepartmentResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        cursor.execute("SELECT id, code, head_user_id, deputy_head_user_id, admin_user_id, parent_department_id FROM departments WHERE id = ?;", (dept_id,))
        existing = cursor.fetchone()
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department with ID {dept_id} not found."
            )

        fields: List[str] = []
        vals: List[Any] = []

        if data.name is not None:
            fields.append("name = ?")
            vals.append(data.name.strip())
        if data.description is not None:
            fields.append("description = ?")
            vals.append(data.description.strip())
        if data.category is not None:
            fields.append("category = ?")
            vals.append(data.category.strip())
        if data.parent_department_id is not None:
            # Cycle prevention check
            if data.parent_department_id == dept_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Poka-Yoke Violation: A department cannot be its own parent."
                )
            cls._check_hierarchy_cycle(conn, dept_id, data.parent_department_id)
            fields.append("parent_department_id = ?")
            vals.append(data.parent_department_id)
        if data.campus_id is not None:
            cursor.execute("SELECT id FROM campuses WHERE id = ?;", (data.campus_id,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Campus ID {data.campus_id} not found."
                )
            fields.append("campus_id = ?")
            vals.append(data.campus_id)

        user_id = current_user.get("user_id") or current_user.get("id")
        username = current_user.get("username")
        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        # Leadership changes tracking
        if data.head_user_id is not None and data.head_user_id != existing["head_user_id"]:
            cursor.execute("SELECT id, is_active FROM users WHERE id = ?;", (data.head_user_id,))
            u = cursor.fetchone()
            if not u or not u[1]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Head user ID {data.head_user_id} is invalid or inactive."
                )
            # Expire previous Head record
            cursor.execute(
                """
                UPDATE department_leadership_history
                SET appointment_status = 'Expired', end_date = ?
                WHERE department_id = ? AND role_type = 'Head' AND appointment_status = 'Active';
                """,
                (today_str, dept_id),
            )
            # Insert new Head record
            cursor.execute(
                """
                INSERT INTO department_leadership_history (
                    department_id, user_id, role_type, appointment_status, start_date, notes, appointed_by_user_id
                ) VALUES (?, ?, 'Head', 'Active', ?, 'Department Update', ?);
                """,
                (dept_id, data.head_user_id, today_str, user_id),
            )
            fields.append("head_user_id = ?")
            vals.append(data.head_user_id)

        if data.deputy_head_user_id is not None and data.deputy_head_user_id != existing["deputy_head_user_id"]:
            cursor.execute("SELECT id, is_active FROM users WHERE id = ?;", (data.deputy_head_user_id,))
            u = cursor.fetchone()
            if not u or not u[1]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Deputy head user ID {data.deputy_head_user_id} is invalid or inactive."
                )
            cursor.execute(
                """
                UPDATE department_leadership_history
                SET appointment_status = 'Expired', end_date = ?
                WHERE department_id = ? AND role_type = 'Deputy' AND appointment_status = 'Active';
                """,
                (today_str, dept_id),
            )
            cursor.execute(
                """
                INSERT INTO department_leadership_history (
                    department_id, user_id, role_type, appointment_status, start_date, notes, appointed_by_user_id
                ) VALUES (?, ?, 'Deputy', 'Active', ?, 'Department Update', ?);
                """,
                (dept_id, data.deputy_head_user_id, today_str, user_id),
            )
            fields.append("deputy_head_user_id = ?")
            vals.append(data.deputy_head_user_id)

        if data.admin_user_id is not None:
            fields.append("admin_user_id = ?")
            vals.append(data.admin_user_id)
        if data.contact_email is not None:
            fields.append("contact_email = ?")
            vals.append(data.contact_email.strip())
        if data.contact_phone is not None:
            fields.append("contact_phone = ?")
            vals.append(data.contact_phone.strip())
        if data.physical_location is not None:
            fields.append("physical_location = ?")
            vals.append(data.physical_location.strip())
        if data.operating_hours is not None:
            fields.append("operating_hours = ?")
            vals.append(data.operating_hours.strip())
        if data.budget_code is not None:
            fields.append("budget_code = ?")
            vals.append(data.budget_code.strip())
        if data.status is not None:
            fields.append("status = ?")
            vals.append(data.status)
            fields.append("is_active = ?")
            vals.append(1 if data.status == "Active" else 0)

        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(dept_id)
            update_query = f"UPDATE departments SET {', '.join(fields)} WHERE id = ?;"
            cursor.execute(update_query, vals)
            conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            user_id,
            username,
            "DEPARTMENT_UPDATED",
            "departments",
            dept_id,
            f"Updated department ID {dept_id}",
            elapsed_ms,
        )

        return cls.get_department_by_id(conn, dept_id)

    @classmethod
    def delete_department(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        cursor.execute("SELECT id, code, name FROM departments WHERE id = ?;", (dept_id,))
        dept = cursor.fetchone()
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department with ID {dept_id} not found."
            )

        code = dept["code"]

        # Poka-Yoke 1: Canonical departments cannot be permanently deleted
        if code in CANONICAL_DEPARTMENT_CODES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Protection: Canonical department '{code}' cannot be deleted. Deactivate or archive it instead."
            )

        # Poka-Yoke 2: Cannot delete department if active staff assigned
        cursor.execute("SELECT COUNT(*) FROM department_employee_assignments WHERE department_id = ? AND status = 'Active';", (dept_id,))
        staff_cnt = cursor.fetchone()[0]
        if staff_cnt > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Protection: Cannot delete department. {staff_cnt} active staff members are currently assigned. Reassign them first."
            )

        # Poka-Yoke 3: Cannot delete department if sub-departments exist
        cursor.execute("SELECT COUNT(*) FROM departments WHERE parent_department_id = ?;", (dept_id,))
        sub_cnt = cursor.fetchone()[0]
        if sub_cnt > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Protection: Cannot delete department. {sub_cnt} sub-departments exist under it. Reassign or remove them first."
            )

        # Poka-Yoke 4: Cannot delete department if active tasks or approvals exist
        cursor.execute("SELECT COUNT(*) FROM department_tasks WHERE department_id = ? AND status NOT IN ('Completed', 'Cancelled', 'Rejected');", (dept_id,))
        open_tasks = cursor.fetchone()[0]
        if open_tasks > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Protection: Cannot delete department. {open_tasks} open tasks exist."
            )

        cursor.execute("DELETE FROM departments WHERE id = ?;", (dept_id,))
        conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        user_id = current_user.get("user_id") or current_user.get("id")
        username = current_user.get("username")
        cls._log_audit(
            conn,
            user_id,
            username,
            "DEPARTMENT_DELETED",
            "departments",
            dept_id,
            f"Permanently removed custom department {code} ('{dept['name']}')",
            elapsed_ms,
        )

        return {"success": True, "message": f"Department {code} successfully deleted."}

    # =============================================================
    # Module B: Hierarchy & Cycle Prevention
    # =============================================================

    @classmethod
    def get_hierarchy_tree(cls, conn: sqlite3.Connection, institution_id: int = 1) -> List[DepartmentHierarchyNode]:
        """Generate complete recursive hierarchy tree for institutional departments."""
        t0 = time.perf_counter()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT 
                d.id, d.code, d.name, d.category, d.parent_department_id, d.status,
                CASE WHEN uh.id IS NOT NULL THEN (uh.first_name || ' ' || uh.last_name) ELSE NULL END AS head_name,
                (SELECT COUNT(*) FROM department_employee_assignments dea WHERE dea.department_id = d.id AND dea.status = 'Active') AS staff_count
            FROM departments d
            LEFT JOIN users uh ON d.head_user_id = uh.id
            WHERE (d.institution_id = ? OR d.institution_id IS NULL)
            ORDER BY d.id ASC;
            """,
            (institution_id,),
        )
        rows = cursor.fetchall()

        # Build mapping
        nodes_by_id: Dict[int, DepartmentHierarchyNode] = {}
        parents_by_id: Dict[int, Optional[int]] = {}

        for r in rows:
            node = DepartmentHierarchyNode(
                id=r["id"],
                code=r["code"],
                name=r["name"],
                category=r["category"] or "",
                head_name=r["head_name"],
                status=r["status"] or "Active",
                staff_count=r["staff_count"] or 0,
                children=[],
            )
            nodes_by_id[r["id"]] = node
            parents_by_id[r["id"]] = r["parent_department_id"]

        root_nodes: List[DepartmentHierarchyNode] = []
        for d_id, node in nodes_by_id.items():
            parent_id = parents_by_id.get(d_id)
            if parent_id and parent_id in nodes_by_id:
                nodes_by_id[parent_id].children.append(node)
            else:
                root_nodes.append(node)

        elapsed_ms = (time.perf_counter() - t0) * 1000
        logger.debug(f"get_hierarchy_tree generated with {len(root_nodes)} top-level nodes in {elapsed_ms:.2f}ms.")
        return root_nodes

    @classmethod
    def _check_hierarchy_cycle(cls, conn: sqlite3.Connection, dept_id: int, target_parent_id: int) -> None:
        """Poka-Yoke cycle prevention: Traverses up the tree from target_parent_id to ensure dept_id is not encountered."""
        cursor = conn.cursor()
        current_id: Optional[int] = target_parent_id
        visited: Set[int] = set()

        while current_id is not None:
            if current_id == dept_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Poka-Yoke Violation: Setting department #{target_parent_id} as parent creates a cyclical hierarchy reference."
                )
            if current_id in visited:
                break
            visited.add(current_id)

            cursor.execute("SELECT parent_department_id FROM departments WHERE id = ?;", (current_id,))
            row = cursor.fetchone()
            current_id = row[0] if row else None

    # =============================================================
    # Module C: Leadership & Succession Management
    # =============================================================

    @classmethod
    def assign_leadership(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentLeadershipAssign,
        current_user: Dict[str, Any]
    ) -> DepartmentLeadershipRecord:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        # Validate department
        cursor.execute("SELECT id, name FROM departments WHERE id = ?;", (dept_id,))
        dept = cursor.fetchone()
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department with ID {dept_id} not found."
            )

        # Validate user
        cursor.execute("SELECT id, first_name, last_name, is_active FROM users WHERE id = ?;", (data.user_id,))
        user_row = cursor.fetchone()
        if not user_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with ID {data.user_id} not found."
            )
        if not user_row["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User {data.user_id} is inactive and cannot be appointed to leadership."
            )

        start_date = data.start_date or datetime.utcnow().strftime("%Y-%m-%d")
        admin_user_id = current_user.get("user_id") or current_user.get("id")
        username = current_user.get("username")

        # Expire any existing active appointment in same role
        cursor.execute(
            """
            UPDATE department_leadership_history
            SET appointment_status = 'Expired', end_date = ?
            WHERE department_id = ? AND role_type = ? AND appointment_status = 'Active';
            """,
            (start_date, dept_id, data.role_type),
        )

        # Insert new record
        cursor.execute(
            """
            INSERT INTO department_leadership_history (
                department_id, user_id, role_type, appointment_status, start_date, end_date, notes, appointed_by_user_id
            ) VALUES (?, ?, ?, 'Active', ?, ?, ?, ?);
            """,
            (dept_id, data.user_id, data.role_type, start_date, data.end_date, data.notes or "", admin_user_id),
        )
        record_id = cursor.lastrowid

        # Update departments table pointer
        col_map = {
            "Head": "head_user_id",
            "Deputy": "deputy_head_user_id",
            "Admin": "admin_user_id",
            "Acting": "head_user_id"
        }
        target_col = col_map.get(data.role_type, "head_user_id")
        cursor.execute(f"UPDATE departments SET {target_col} = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.user_id, dept_id))
        conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            admin_user_id,
            username,
            "DEPARTMENT_LEADERSHIP_ASSIGNED",
            "department_leadership_history",
            record_id,
            f"Appointed user #{data.user_id} as {data.role_type} of Department #{dept_id}",
            elapsed_ms,
        )

        cursor.execute(
            """
            SELECT 
                h.id, h.department_id, d.name AS department_name,
                h.user_id, (u.first_name || ' ' || u.last_name) AS user_name,
                h.role_type, h.appointment_status, h.start_date, h.end_date, h.notes,
                h.appointed_by_user_id, (ua.first_name || ' ' || ua.last_name) AS appointed_by_name,
                h.created_at
            FROM department_leadership_history h
            JOIN departments d ON h.department_id = d.id
            JOIN users u ON h.user_id = u.id
            LEFT JOIN users ua ON h.appointed_by_user_id = ua.id
            WHERE h.id = ?;
            """,
            (record_id,),
        )
        r = cursor.fetchone()

        return DepartmentLeadershipRecord(
            id=r["id"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            user_id=r["user_id"],
            user_name=r["user_name"],
            role_type=r["role_type"],
            appointment_status=r["appointment_status"],
            start_date=r["start_date"],
            end_date=r["end_date"],
            notes=r["notes"],
            appointed_by_user_id=r["appointed_by_user_id"],
            appointed_by_name=r["appointed_by_name"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )

    @classmethod
    def get_leadership_history(cls, conn: sqlite3.Connection, dept_id: int) -> List[DepartmentLeadershipRecord]:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                h.id, h.department_id, d.name AS department_name,
                h.user_id, (u.first_name || ' ' || u.last_name) AS user_name,
                h.role_type, h.appointment_status, h.start_date, h.end_date, h.notes,
                h.appointed_by_user_id, (ua.first_name || ' ' || ua.last_name) AS appointed_by_name,
                h.created_at
            FROM department_leadership_history h
            JOIN departments d ON h.department_id = d.id
            JOIN users u ON h.user_id = u.id
            LEFT JOIN users ua ON h.appointed_by_user_id = ua.id
            WHERE h.department_id = ?
            ORDER BY h.id DESC;
            """,
            (dept_id,),
        )
        rows = cursor.fetchall()
        return [
            DepartmentLeadershipRecord(
                id=r["id"],
                department_id=r["department_id"],
                department_name=r["department_name"],
                user_id=r["user_id"],
                user_name=r["user_name"],
                role_type=r["role_type"],
                appointment_status=r["appointment_status"],
                start_date=r["start_date"],
                end_date=r["end_date"],
                notes=r["notes"],
                appointed_by_user_id=r["appointed_by_user_id"],
                appointed_by_name=r["appointed_by_name"],
                created_at=str(r["created_at"]) if r["created_at"] else None,
            )
            for r in rows
        ]

    # =============================================================
    # Module D: Staff Assignment & Rostering
    # =============================================================

    @classmethod
    def list_staff(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        assignment_type: Optional[str] = None,
        status_filter: Optional[str] = "Active"
    ) -> DepartmentStaffListResponse:
        cursor = conn.cursor()
        query = """
            SELECT 
                dea.id, dea.user_id, (u.first_name || ' ' || u.last_name) AS user_name, u.email,
                dea.department_id, d.name AS department_name, dea.designation, dea.assignment_type,
                dea.reporting_manager_id, (um.first_name || ' ' || um.last_name) AS reporting_manager_name,
                dea.joining_date, dea.status, dea.transfer_reason, dea.created_at
            FROM department_employee_assignments dea
            JOIN users u ON dea.user_id = u.id
            JOIN departments d ON dea.department_id = d.id
            LEFT JOIN users um ON dea.reporting_manager_id = um.id
            WHERE dea.department_id = ?
        """
        params: List[Any] = [dept_id]

        if assignment_type:
            query += " AND dea.assignment_type = ?"
            params.append(assignment_type)
        if status_filter:
            query += " AND dea.status = ?"
            params.append(status_filter)

        query += " ORDER BY dea.id DESC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        items: List[DepartmentStaffRecord] = []
        pri_cnt = 0
        sec_cnt = 0

        for r in rows:
            if r["assignment_type"] == "Primary":
                pri_cnt += 1
            else:
                sec_cnt += 1

            items.append(
                DepartmentStaffRecord(
                    id=r["id"],
                    user_id=r["user_id"],
                    user_name=r["user_name"],
                    email=r["email"],
                    department_id=r["department_id"],
                    department_name=r["department_name"],
                    designation=r["designation"] or "Staff",
                    assignment_type=r["assignment_type"],
                    reporting_manager_id=r["reporting_manager_id"],
                    reporting_manager_name=r["reporting_manager_name"],
                    joining_date=r["joining_date"],
                    status=r["status"],
                    transfer_reason=r["transfer_reason"],
                    created_at=str(r["created_at"]) if r["created_at"] else None,
                )
            )

        return DepartmentStaffListResponse(
            items=items,
            total=len(items),
            primary_count=pri_cnt,
            secondary_count=sec_cnt,
        )

    @classmethod
    def assign_staff(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentStaffAssign,
        current_user: Dict[str, Any]
    ) -> DepartmentStaffRecord:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        # Validate department
        cursor.execute("SELECT id, name FROM departments WHERE id = ?;", (dept_id,))
        dept = cursor.fetchone()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        # Validate user
        cursor.execute("SELECT id, is_active FROM users WHERE id = ?;", (data.user_id,))
        user_row = cursor.fetchone()
        if not user_row or not user_row["is_active"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"User #{data.user_id} is invalid or inactive.")

        # Validate manager if provided
        if data.reporting_manager_id:
            cursor.execute("SELECT id FROM users WHERE id = ?;", (data.reporting_manager_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Reporting manager #{data.reporting_manager_id} not found.")

        # Poka-Yoke: Cannot double-assign in same department
        cursor.execute(
            """
            SELECT id FROM department_employee_assignments
            WHERE department_id = ? AND user_id = ? AND status = 'Active';
            """,
            (dept_id, data.user_id),
        )
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Violation: User #{data.user_id} is already actively assigned to Department #{dept_id}."
            )

        joining = data.joining_date or datetime.utcnow().strftime("%Y-%m-%d")
        admin_id = current_user.get("user_id") or current_user.get("id")

        cursor.execute(
            """
            INSERT INTO department_employee_assignments (
                user_id, department_id, designation, assignment_type, reporting_manager_id, joining_date, status, assigned_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, 'Active', ?);
            """,
            (data.user_id, dept_id, data.designation or "Staff", data.assignment_type or "Primary", data.reporting_manager_id, joining, admin_id),
        )
        assignment_id = cursor.lastrowid

        # Keep user_departments synchronized
        is_pri = 1 if (data.assignment_type or "Primary") == "Primary" else 0
        cursor.execute(
            """
            INSERT OR REPLACE INTO user_departments (user_id, department_id, is_primary)
            VALUES (?, ?, ?);
            """,
            (data.user_id, dept_id, is_pri),
        )
        conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            admin_id,
            current_user.get("username"),
            "DEPARTMENT_STAFF_ASSIGNED",
            "department_employee_assignments",
            assignment_id,
            f"Assigned user #{data.user_id} to Department #{dept_id} as {data.designation}",
            elapsed_ms,
        )

        cursor.execute(
            """
            SELECT 
                dea.id, dea.user_id, (u.first_name || ' ' || u.last_name) AS user_name, u.email,
                dea.department_id, d.name AS department_name, dea.designation, dea.assignment_type,
                dea.reporting_manager_id, (um.first_name || ' ' || um.last_name) AS reporting_manager_name,
                dea.joining_date, dea.status, dea.transfer_reason, dea.created_at
            FROM department_employee_assignments dea
            JOIN users u ON dea.user_id = u.id
            JOIN departments d ON dea.department_id = d.id
            LEFT JOIN users um ON dea.reporting_manager_id = um.id
            WHERE dea.id = ?;
            """,
            (assignment_id,),
        )
        r = cursor.fetchone()

        return DepartmentStaffRecord(
            id=r["id"],
            user_id=r["user_id"],
            user_name=r["user_name"],
            email=r["email"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            designation=r["designation"],
            assignment_type=r["assignment_type"],
            reporting_manager_id=r["reporting_manager_id"],
            reporting_manager_name=r["reporting_manager_name"],
            joining_date=r["joining_date"],
            status=r["status"],
            transfer_reason=r["transfer_reason"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )

    @classmethod
    def transfer_staff(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        user_id: int,
        data: DepartmentStaffTransfer,
        current_user: Dict[str, Any]
    ) -> DepartmentStaffRecord:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        # Find existing active assignment
        cursor.execute(
            """
            SELECT id, designation, assignment_type FROM department_employee_assignments
            WHERE department_id = ? AND user_id = ? AND status = 'Active';
            """,
            (dept_id, user_id),
        )
        existing = cursor.fetchone()
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Active staff assignment for user #{user_id} in Department #{dept_id} not found."
            )

        # Validate target department
        cursor.execute("SELECT id, name, status FROM departments WHERE id = ?;", (data.target_department_id,))
        target_dept = cursor.fetchone()
        if not target_dept:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Target department #{data.target_department_id} not found."
            )
        if target_dept["status"] != "Active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot transfer staff to non-active department ({target_dept['status']})."
            )

        admin_id = current_user.get("user_id") or current_user.get("id")
        reason = data.transfer_reason or f"Transferred to Department #{data.target_department_id}"
        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        # Mark origin assignment as Transferred or Secondary
        if data.keep_secondary_in_origin:
            cursor.execute(
                """
                UPDATE department_employee_assignments
                SET assignment_type = 'Secondary', transfer_reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (f"Converted to Secondary on transfer to #{data.target_department_id}", existing["id"]),
            )
        else:
            cursor.execute(
                """
                UPDATE department_employee_assignments
                SET status = 'Transferred', transfer_reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (reason, existing["id"]),
            )
            # Remove from user_departments if it was primary
            cursor.execute("DELETE FROM user_departments WHERE user_id = ? AND department_id = ?;", (user_id, dept_id))

        # Create new primary assignment in target department
        new_desig = data.new_designation or existing["designation"] or "Staff"
        cursor.execute(
            """
            INSERT INTO department_employee_assignments (
                user_id, department_id, designation, assignment_type, reporting_manager_id, joining_date, status, transfer_reason, assigned_by_user_id
            ) VALUES (?, ?, ?, 'Primary', ?, ?, 'Active', ?, ?);
            """,
            (user_id, data.target_department_id, new_desig, data.reporting_manager_id, today_str, f"Transferred from Department #{dept_id}", admin_id),
        )
        new_assignment_id = cursor.lastrowid

        # Update user_departments
        cursor.execute(
            """
            INSERT OR REPLACE INTO user_departments (user_id, department_id, is_primary)
            VALUES (?, ?, 1);
            """,
            (user_id, data.target_department_id),
        )
        conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        CacheInvalidator.on_department_mutation(data.target_department_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            admin_id,
            current_user.get("username"),
            "DEPARTMENT_STAFF_TRANSFERRED",
            "department_employee_assignments",
            new_assignment_id,
            f"Transferred user #{user_id} from Dept #{dept_id} to Dept #{data.target_department_id}",
            elapsed_ms,
        )

        cursor.execute(
            """
            SELECT 
                dea.id, dea.user_id, (u.first_name || ' ' || u.last_name) AS user_name, u.email,
                dea.department_id, d.name AS department_name, dea.designation, dea.assignment_type,
                dea.reporting_manager_id, (um.first_name || ' ' || um.last_name) AS reporting_manager_name,
                dea.joining_date, dea.status, dea.transfer_reason, dea.created_at
            FROM department_employee_assignments dea
            JOIN users u ON dea.user_id = u.id
            JOIN departments d ON dea.department_id = d.id
            LEFT JOIN users um ON dea.reporting_manager_id = um.id
            WHERE dea.id = ?;
            """,
            (new_assignment_id,),
        )
        r = cursor.fetchone()

        return DepartmentStaffRecord(
            id=r["id"],
            user_id=r["user_id"],
            user_name=r["user_name"],
            email=r["email"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            designation=r["designation"],
            assignment_type=r["assignment_type"],
            reporting_manager_id=r["reporting_manager_id"],
            reporting_manager_name=r["reporting_manager_name"],
            joining_date=r["joining_date"],
            status=r["status"],
            transfer_reason=r["transfer_reason"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )

    @classmethod
    def remove_staff(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        user_id: int,
        current_user: Dict[str, Any],
        reason: str = "Deassigned from department"
    ) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE department_employee_assignments
            SET status = 'Inactive', transfer_reason = ?, updated_at = CURRENT_TIMESTAMP
            WHERE department_id = ? AND user_id = ? AND status = 'Active';
            """,
            (reason, dept_id, user_id),
        )
        cursor.execute("DELETE FROM user_departments WHERE department_id = ? AND user_id = ?;", (dept_id, user_id))
        conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        admin_id = current_user.get("user_id") or current_user.get("id")
        cls._log_audit(
            conn,
            admin_id,
            current_user.get("username"),
            "DEPARTMENT_STAFF_REMOVED",
            "department_employee_assignments",
            user_id,
            f"Removed user #{user_id} from Department #{dept_id}: {reason}",
        )
        return {"success": True, "message": f"Staff #{user_id} deactivated from Department #{dept_id}."}

    # =============================================================
    # Module E: Department Responsibilities
    # =============================================================

    @classmethod
    def list_responsibilities(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        status_filter: Optional[str] = None
    ) -> List[DepartmentResponsibilityRecord]:
        cursor = conn.cursor()
        query = """
            SELECT 
                r.id, r.department_id, d.name AS department_name, r.code, r.title, r.description,
                r.category, r.primary_owner_id, (u1.first_name || ' ' || u1.last_name) AS primary_owner_name,
                r.secondary_owner_id, (u2.first_name || ' ' || u2.last_name) AS secondary_owner_name,
                r.approval_required, r.status, r.review_date, r.created_at, r.updated_at
            FROM department_responsibilities r
            JOIN departments d ON r.department_id = d.id
            LEFT JOIN users u1 ON r.primary_owner_id = u1.id
            LEFT JOIN users u2 ON r.secondary_owner_id = u2.id
            WHERE r.department_id = ?
        """
        params: List[Any] = [dept_id]
        if status_filter:
            query += " AND r.status = ?"
            params.append(status_filter)

        query += " ORDER BY r.id ASC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            DepartmentResponsibilityRecord(
                id=r["id"],
                department_id=r["department_id"],
                department_name=r["department_name"],
                code=r["code"],
                title=r["title"],
                description=r["description"],
                category=r["category"] or "Operations",
                primary_owner_id=r["primary_owner_id"],
                primary_owner_name=r["primary_owner_name"],
                secondary_owner_id=r["secondary_owner_id"],
                secondary_owner_name=r["secondary_owner_name"],
                approval_required=r["approval_required"] or 0,
                status=r["status"] or "Active",
                review_date=r["review_date"],
                created_at=str(r["created_at"]) if r["created_at"] else None,
                updated_at=str(r["updated_at"]) if r["updated_at"] else None,
            )
            for r in rows
        ]

    @classmethod
    def create_responsibility(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentResponsibilityCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentResponsibilityRecord:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        # Unique code per department
        clean_code = data.code.strip().upper()
        cursor.execute("SELECT id FROM department_responsibilities WHERE department_id = ? AND UPPER(code) = ?;", (dept_id, clean_code))
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Violation: Responsibility code '{clean_code}' already exists in Department #{dept_id}."
            )

        cursor.execute(
            """
            INSERT INTO department_responsibilities (
                department_id, code, title, description, category,
                primary_owner_id, secondary_owner_id, approval_required, status, review_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                dept_id,
                clean_code,
                data.title.strip(),
                data.description or "",
                data.category or "Operations",
                data.primary_owner_id,
                data.secondary_owner_id,
                data.approval_required or 0,
                data.status or "Active",
                data.review_date,
            ),
        )
        resp_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        admin_id = current_user.get("user_id") or current_user.get("id")
        cls._log_audit(
            conn,
            admin_id,
            current_user.get("username"),
            "DEPARTMENT_RESPONSIBILITY_CREATED",
            "department_responsibilities",
            resp_id,
            f"Created responsibility {clean_code} in Dept #{dept_id}",
        )

        return cls._get_responsibility_by_id(conn, resp_id)

    @classmethod
    def update_responsibility(
        cls,
        conn: sqlite3.Connection,
        resp_id: int,
        data: DepartmentResponsibilityUpdate,
        current_user: Dict[str, Any]
    ) -> DepartmentResponsibilityRecord:
        cursor = conn.cursor()
        cursor.execute("SELECT id, department_id FROM department_responsibilities WHERE id = ?;", (resp_id,))
        existing = cursor.fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Responsibility #{resp_id} not found.")

        dept_id = existing["department_id"]
        fields: List[str] = []
        vals: List[Any] = []

        if data.title is not None:
            fields.append("title = ?")
            vals.append(data.title.strip())
        if data.description is not None:
            fields.append("description = ?")
            vals.append(data.description.strip())
        if data.category is not None:
            fields.append("category = ?")
            vals.append(data.category.strip())
        if data.primary_owner_id is not None:
            fields.append("primary_owner_id = ?")
            vals.append(data.primary_owner_id)
        if data.secondary_owner_id is not None:
            fields.append("secondary_owner_id = ?")
            vals.append(data.secondary_owner_id)
        if data.approval_required is not None:
            fields.append("approval_required = ?")
            vals.append(data.approval_required)
        if data.status is not None:
            fields.append("status = ?")
            vals.append(data.status)
        if data.review_date is not None:
            fields.append("review_date = ?")
            vals.append(data.review_date)

        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(resp_id)
            cursor.execute(f"UPDATE department_responsibilities SET {', '.join(fields)} WHERE id = ?;", vals)
            conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        return cls._get_responsibility_by_id(conn, resp_id)

    @classmethod
    def delete_responsibility(
        cls,
        conn: sqlite3.Connection,
        resp_id: int,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT id, department_id, code FROM department_responsibilities WHERE id = ?;", (resp_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Responsibility #{resp_id} not found.")

        cursor.execute("DELETE FROM department_responsibilities WHERE id = ?;", (resp_id,))
        conn.commit()

        CacheInvalidator.on_department_mutation(row["department_id"])
        return {"success": True, "message": f"Responsibility {row['code']} deleted."}

    @classmethod
    def _get_responsibility_by_id(cls, conn: sqlite3.Connection, resp_id: int) -> DepartmentResponsibilityRecord:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                r.id, r.department_id, d.name AS department_name, r.code, r.title, r.description,
                r.category, r.primary_owner_id, (u1.first_name || ' ' || u1.last_name) AS primary_owner_name,
                r.secondary_owner_id, (u2.first_name || ' ' || u2.last_name) AS secondary_owner_name,
                r.approval_required, r.status, r.review_date, r.created_at, r.updated_at
            FROM department_responsibilities r
            JOIN departments d ON r.department_id = d.id
            LEFT JOIN users u1 ON r.primary_owner_id = u1.id
            LEFT JOIN users u2 ON r.secondary_owner_id = u2.id
            WHERE r.id = ?;
            """,
            (resp_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Responsibility #{resp_id} not found.")

        return DepartmentResponsibilityRecord(
            id=r["id"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            code=r["code"],
            title=r["title"],
            description=r["description"],
            category=r["category"] or "Operations",
            primary_owner_id=r["primary_owner_id"],
            primary_owner_name=r["primary_owner_name"],
            secondary_owner_id=r["secondary_owner_id"],
            secondary_owner_name=r["secondary_owner_name"],
            approval_required=r["approval_required"] or 0,
            status=r["status"] or "Active",
            review_date=r["review_date"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
            updated_at=str(r["updated_at"]) if r["updated_at"] else None,
        )

    # =============================================================
    # Module F: Status Transition with Pre-Flight Checks
    # =============================================================

    @classmethod
    def update_department_status(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentStatusUpdate,
        current_user: Dict[str, Any]
    ) -> DepartmentResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        cursor.execute("SELECT id, code, name, status FROM departments WHERE id = ?;", (dept_id,))
        dept = cursor.fetchone()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        target_status = data.status
        old_status = dept["status"]

        if target_status == old_status:
            return cls.get_department_by_id(conn, dept_id)

        # Pre-flight check when decommissioning or suspending
        if target_status in ("Inactive", "Suspended", "Archived"):
            # Check 1: Pending Approvals
            cursor.execute("SELECT COUNT(*) FROM department_approvals WHERE department_id = ? AND status = 'Pending';", (dept_id,))
            pending_appr = cursor.fetchone()[0]
            if pending_appr > 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Poka-Yoke Pre-flight Check Failed: Department has {pending_appr} pending approval request(s). Resolve or reroute them before changing status."
                )

            # Check 2: Open High or Urgent Tasks
            cursor.execute(
                """
                SELECT COUNT(*) FROM department_tasks
                WHERE department_id = ? AND priority IN ('High', 'Urgent') AND status NOT IN ('Completed', 'Cancelled', 'Rejected');
                """,
                (dept_id,),
            )
            urgent_tasks = cursor.fetchone()[0]
            if urgent_tasks > 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Poka-Yoke Pre-flight Check Failed: Department has {urgent_tasks} open High/Urgent task(s). Complete or reassign them before changing status."
                )

            # Check 3: Active primary staff when archiving
            if target_status == "Archived":
                cursor.execute(
                    """
                    SELECT COUNT(*) FROM department_employee_assignments
                    WHERE department_id = ? AND status = 'Active' AND assignment_type = 'Primary';
                    """,
                    (dept_id,),
                )
                staff_cnt = cursor.fetchone()[0]
                if staff_cnt > 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Poka-Yoke Pre-flight Check Failed: Department has {staff_cnt} active primary staff member(s). Transfer staff before archiving department."
                    )

        cursor.execute(
            """
            UPDATE departments
            SET status = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (target_status, 1 if target_status == "Active" else 0, dept_id),
        )
        conn.commit()

        CacheInvalidator.on_department_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        admin_id = current_user.get("user_id") or current_user.get("id")
        cls._log_audit(
            conn,
            admin_id,
            current_user.get("username"),
            "DEPARTMENT_STATUS_UPDATED",
            "departments",
            dept_id,
            f"Department #{dept_id} status transitioned from '{old_status}' to '{target_status}'. Reason: {data.reason or 'Administrative Action'}",
            elapsed_ms,
        )

        return cls.get_department_by_id(conn, dept_id)

    # =============================================================
    # Module G: Operational Analytics & Health Telemetry
    # =============================================================

    @classmethod
    def get_department_analytics(cls, conn: sqlite3.Connection, dept_id: int) -> DepartmentAnalyticsResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id, code, name, status, head_user_id FROM departments WHERE id = ?;", (dept_id,))
        dept = cursor.fetchone()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        # Staff counts
        cursor.execute(
            """
            SELECT 
                COUNT(*) AS total,
                SUM(CASE WHEN assignment_type = 'Primary' THEN 1 ELSE 0 END) AS primary_cnt,
                SUM(CASE WHEN assignment_type != 'Primary' THEN 1 ELSE 0 END) AS secondary_cnt
            FROM department_employee_assignments
            WHERE department_id = ? AND status = 'Active';
            """,
            (dept_id,),
        )
        st_row = cursor.fetchone()
        total_staff = st_row["total"] or 0
        primary_cnt = st_row["primary_cnt"] or 0
        secondary_cnt = st_row["secondary_cnt"] or 0

        # Tasks counts
        cursor.execute(
            """
            SELECT 
                SUM(CASE WHEN status NOT IN ('Completed', 'Cancelled', 'Rejected') THEN 1 ELSE 0 END) AS active_cnt,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_cnt
            FROM department_tasks
            WHERE department_id = ?;
            """,
            (dept_id,),
        )
        t_row = cursor.fetchone()
        active_tasks = t_row["active_cnt"] or 0
        completed_tasks = t_row["completed_cnt"] or 0

        # Pending approvals
        cursor.execute("SELECT COUNT(*) FROM department_approvals WHERE department_id = ? AND status = 'Pending';", (dept_id,))
        pending_appr = cursor.fetchone()[0]

        # Open service desk requests
        cursor.execute(
            """
            SELECT COUNT(*) FROM department_requests
            WHERE receiving_department_id = ? AND status NOT IN ('Resolved', 'Verified', 'Closed', 'Rejected');
            """,
            (dept_id,),
        )
        open_requests = cursor.fetchone()[0]

        # Sub-departments count
        cursor.execute("SELECT COUNT(*) FROM departments WHERE parent_department_id = ?;", (dept_id,))
        sub_depts = cursor.fetchone()[0]

        # SLA compliance calculation
        # If completed tasks > 0, check overdue tasks
        cursor.execute(
            """
            SELECT COUNT(*) FROM department_tasks
            WHERE department_id = ? AND status = 'Completed' AND completed_at IS NOT NULL AND due_date IS NOT NULL AND completed_at > due_date;
            """,
            (dept_id,),
        )
        overdue_completed = cursor.fetchone()[0]
        total_finished = completed_tasks
        if total_finished > 0:
            on_time = max(0, total_finished - overdue_completed)
            sla_rate = round((on_time / total_finished) * 100.0, 1)
        else:
            sla_rate = 100.0

        return DepartmentAnalyticsResponse(
            department_id=dept["id"],
            department_code=dept["code"],
            department_name=dept["name"],
            status=dept["status"] or "Active",
            total_staff=total_staff,
            primary_staff_count=primary_cnt,
            secondary_staff_count=secondary_cnt,
            active_tasks_count=active_tasks,
            completed_tasks_count=completed_tasks,
            pending_approvals_count=pending_appr,
            open_service_requests_count=open_requests,
            sla_compliance_rate=sla_rate,
            sub_departments_count=sub_depts,
            leadership_assigned=bool(dept["head_user_id"]),
        )

    @classmethod
    def get_all_departments_analytics(cls, conn: sqlite3.Connection) -> List[DepartmentAnalyticsResponse]:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments ORDER BY id ASC;")
        dept_ids = [r[0] for r in cursor.fetchall()]
        return [cls.get_department_analytics(conn, did) for did in dept_ids]
