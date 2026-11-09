"""Unified 7-Tier Data Scope Authorization Engine.

Tiers:
1. Institution Scope
2. Campus Scope
3. Hostel Scope
4. Block Scope
5. Floor Scope
6. Department Scope
7. Record-Level Scope

Quality Standard: BBAT104 TQM Q05 - Zero-Defect Security & Data Tenancy Isolation.
"""

import sqlite3
from typing import Any, Dict, List, Optional, Set, Union
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.services.rbac_data import normalize_role_name


class DataScopeService:
    """Central authority for resolving, verifying, and enforcing the seven data scopes."""

    VALID_SCOPES = {
        "institution", "campus", "hostel", "block", "floor", "department", "record", "global"
    }

    @classmethod
    def get_user_scope_assignments(
        cls,
        user_id: int,
        conn: Optional[sqlite3.Connection] = None
    ) -> List[Dict[str, Any]]:
        """Fetch all active user scope assignments."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, scope_type, scope_id, status, assigned_by_user_id, valid_until, notes, assigned_at
                FROM user_scope_assignments
                WHERE user_id = ?
                  AND (status IS NULL OR status = 'Active')
                  AND (valid_until IS NULL OR valid_until > datetime('now'))
                ORDER BY id ASC;
            """, (user_id,))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            if should_close:
                conn.close()

    @classmethod
    def verify_scope(
        cls,
        current_user: Dict[str, Any],
        scope_type: str,
        scope_id: Optional[Union[str, int]] = None,
        conn: Optional[sqlite3.Connection] = None
    ) -> None:
        """Enforce strict isolation across any of the 7 supported data scopes.

        Raises HTTP 403 Forbidden on boundary violations.
        """
        scope_type = scope_type.lower().strip()
        if scope_type not in cls.VALID_SCOPES:
            raise ValueError(f"Invalid scope type '{scope_type}'. Must be one of {cls.VALID_SCOPES}")

        active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
        norm_active = normalize_role_name(active_role)
        role_code = current_user.get("role_code") or norm_active.upper()

        # 1. Super Admin has unrestricted global access across all 7 scopes
        if norm_active == "super_admin" or role_code == "SUPER_ADMIN":
            return

        user_id = current_user.get("user_id") or current_user.get("id")
        user_scopes = current_user.get("user_scopes", [])

        # Global Scope
        if scope_type == "global":
            if norm_active != "super_admin" and role_code != "SUPER_ADMIN":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Security Violation: Super Administrator authority required for global scope."
                )
            return

        # Tier 1: Institution Scope
        if scope_type == "institution":
            if norm_active != "institutional_admin" and role_code != "INSTITUTIONAL_ADMIN":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Security Violation: Institutional governance authority required."
                )
            return

        # Tier 2: Campus Scope
        if scope_type == "campus":
            if norm_active in ("institutional_admin",) or role_code in ("INSTITUTIONAL_ADMIN",):
                return
            if scope_id is not None:
                scoped_campus_ids = {int(s["id"]) for s in user_scopes if s.get("type") == "campus" and s.get("id")}
                if int(scope_id) not in scoped_campus_ids:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Security Violation: Campus ID {scope_id} is outside your authorized administrative scope."
                    )
            return

        # Tier 3: Hostel Scope
        if scope_type == "hostel":
            if norm_active in ("institutional_admin",) or role_code in ("INSTITUTIONAL_ADMIN",):
                return
            if scope_id is None:
                return

            hid = int(scope_id)
            user_hid = current_user.get("linked_hostel_id") or current_user.get("hostel_id")
            scoped_hostels = {int(s["id"]) for s in user_scopes if s.get("type") == "hostel" and s.get("id")}
            if user_hid:
                try:
                    scoped_hostels.add(int(user_hid))
                except (ValueError, TypeError):
                    pass

            if hid in scoped_hostels:
                return

            # Check if covered by campus scope
            scoped_campus_ids = {int(s["id"]) for s in user_scopes if s.get("type") == "campus" and s.get("id")}
            should_close = False
            if conn is None:
                conn = get_db_connection()
                should_close = True
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT campus_id FROM hostels WHERE id = ?;", (hid,))
                h_row = cursor.fetchone()
                if h_row and h_row[0] in scoped_campus_ids:
                    return
            finally:
                if should_close:
                    conn.close()

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Security Violation: Hostel ID {scope_id} is outside your authorized operational scope."
            )

        # Tier 4: Block Scope
        if scope_type == "block":
            if norm_active in ("institutional_admin", "hostel_admin"):
                return
            if scope_id is None:
                return

            should_close = False
            if conn is None:
                conn = get_db_connection()
                should_close = True
            try:
                cursor = conn.cursor()
                # Resolve hostel_id of the block
                cursor.execute("SELECT hostel_id FROM blocks WHERE id = ?;", (int(scope_id),))
                blk = cursor.fetchone()
                if not blk:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Block #{scope_id} not found.")
                blk_hostel_id = blk[0]

                # Check hostel scope coverage
                cls.verify_scope(current_user, "hostel", blk_hostel_id, conn=conn)

                # If user has explicit block scope restrictions, verify matching block
                scoped_blocks = {int(s["id"]) for s in user_scopes if s.get("type") == "block" and s.get("id")}
                if scoped_blocks and int(scope_id) not in scoped_blocks:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Security Violation: Block ID {scope_id} is outside your assigned block scope."
                    )
                return
            finally:
                if should_close:
                    conn.close()

        # Tier 5: Floor Scope
        if scope_type == "floor":
            if norm_active in ("institutional_admin", "hostel_admin"):
                return
            if scope_id is None:
                return

            should_close = False
            if conn is None:
                conn = get_db_connection()
                should_close = True
            try:
                cursor = conn.cursor()
                # Resolve building and hostel of floor
                cursor.execute("""
                    SELECT bld.hostel_id, fl.block_id
                    FROM floors fl
                    JOIN buildings bld ON bld.id = fl.building_id
                    WHERE fl.id = ?;
                """, (int(scope_id),))
                fl_row = cursor.fetchone()
                if not fl_row:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Floor #{scope_id} not found.")
                fl_hostel_id, fl_block_id = fl_row[0], fl_row[1]

                cls.verify_scope(current_user, "hostel", fl_hostel_id, conn=conn)

                scoped_floors = {int(s["id"]) for s in user_scopes if s.get("type") == "floor" and s.get("id")}
                if scoped_floors and int(scope_id) not in scoped_floors:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Security Violation: Floor ID {scope_id} is outside your assigned floor scope."
                    )
                return
            finally:
                if should_close:
                    conn.close()

        # Tier 6: Department Scope
        if scope_type == "department":
            if norm_active in ("institutional_admin",):
                return
            if scope_id is None:
                return

            dept_id_int = int(scope_id)
            scoped_depts = {int(s["id"]) for s in user_scopes if s.get("type") == "department" and s.get("id")}
            if dept_id_int in scoped_depts:
                return

            should_close = False
            if conn is None:
                conn = get_db_connection()
                should_close = True
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id FROM departments 
                    WHERE id = ? AND (head_user_id = ? OR deputy_head_user_id = ? OR admin_user_id = ?);
                """, (dept_id_int, user_id, user_id, user_id))
                if cursor.fetchone():
                    return

                cursor.execute("SELECT id FROM user_departments WHERE department_id = ? AND user_id = ?;", (dept_id_int, user_id))
                if cursor.fetchone():
                    return

                cursor.execute("""
                    SELECT id FROM department_employee_assignments 
                    WHERE department_id = ? AND user_id = ? AND status = 'Active';
                """, (dept_id_int, user_id))
                if cursor.fetchone():
                    return

                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Security Violation: Department ID {scope_id} is outside your authorized operational scope."
                )
            finally:
                if should_close:
                    conn.close()

        # Tier 7: Record-Level Scope
        if scope_type == "record":
            if norm_active in ("institutional_admin", "hostel_admin"):
                return
            # Record level requires caller to provide resource ownership context
            if scope_id is None or str(scope_id) != str(user_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Security Violation: You are not authorized to access or mutate this private record."
                )
            return
