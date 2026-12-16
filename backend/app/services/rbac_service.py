"""Enterprise RBAC, IAM, PAM, and Authorization Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Security Defects & Sub-10ms Authorization Checks
"""

import json
import logging
import sqlite3
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from fastapi import HTTPException, status
from backend.app.database.connection import get_db_connection
from backend.app.models.rbac_dto import (
    DelegationCreateRequest,
    DelegationResponse,
    DelegationListResponse,
    TemporaryAccessCreateRequest,
    TemporaryAccessResponse,
    TemporaryAccessListResponse,
    BreakGlassRequest,
    BreakGlassResponse,
    PrivilegedAccessLogResponse,
    PrivilegedAccessListResponse,
    AuthorizationAuditLogItem,
    AuthorizationAuditListResponse,
    PermissionCatalogItem,
    ModulePermissionsGroup,
    RoleMatrixItem,
    RoleCompareResponse,
    UserPermissionsDetailResponse
)
from backend.app.services.auth_dependencies import invalidate_user_auth_cache, invalidate_role_cache
from backend.app.services.rbac_data import normalize_role_name, ROLE_METADATA

logger = logging.getLogger("hms_rbac")


class RbacService:
    """Central enterprise service orchestrating RBAC, PAM, Delegation, and Security Auditing."""

    # -------------------------------------------------------------------------
    # 1. PERMISSION CATALOG & ROLE MATRIX
    # -------------------------------------------------------------------------

    @classmethod
    def get_permissions_catalog(
        cls,
        conn: Optional[sqlite3.Connection] = None,
        module: Optional[str] = None,
        sensitivity: Optional[str] = None
    ) -> List[ModulePermissionsGroup]:
        """Retrieve complete catalog of granular permissions grouped by functional module."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            cur = conn.cursor()
            query = "SELECT id, name, code, module, description, action, sensitivity FROM permissions WHERE 1=1"
            params = []
            if module:
                query += " AND module = ?"
                params.append(module)
            if sensitivity:
                query += " AND sensitivity = ?"
                params.append(sensitivity)
            query += " ORDER BY module ASC, name ASC;"

            cur.execute(query, params)
            rows = cur.fetchall()

            groups_dict: Dict[str, List[PermissionCatalogItem]] = {}
            for r in rows:
                mod = r["module"] or "general"
                item = PermissionCatalogItem(
                    id=r["id"],
                    name=r["name"],
                    code=r["code"] or r["name"],
                    module=mod,
                    description=r["description"] or "",
                    action=r["action"] or r["name"].split(":")[-1].split(".")[-1],
                    sensitivity=r["sensitivity"] or "Standard"
                )
                groups_dict.setdefault(mod, []).append(item)

            result = []
            for mod_name, items in sorted(groups_dict.items()):
                result.append(ModulePermissionsGroup(
                    module=mod_name,
                    total_permissions=len(items),
                    permissions=items
                ))
            return result
        finally:
            if should_close:
                conn.close()

    @classmethod
    def get_32_role_matrix(cls, conn: Optional[sqlite3.Connection] = None) -> List[RoleMatrixItem]:
        """Retrieve complete permission matrix for all 32 stakeholder roles."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT r.id, r.name, r.description, r.code, r.stakeholder_category, r.is_system_role
                FROM roles r
                ORDER BY r.id ASC;
            """)
            role_rows = cur.fetchall()

            # Pre-fetch role_permissions mappings
            cur.execute("""
                SELECT rp.role_id, p.name
                FROM role_permissions rp
                JOIN permissions p ON rp.permission_id = p.id;
            """)
            role_perms_map: Dict[int, List[str]] = {}
            for r_id, p_name in cur.fetchall():
                role_perms_map.setdefault(r_id, []).append(p_name)

            matrix: List[RoleMatrixItem] = []
            for r in role_rows:
                r_id = r["id"]
                perms = sorted(role_perms_map.get(r_id, []))
                code = r["code"] or ROLE_METADATA.get(r["name"], {}).get("code", r["name"].upper())
                cat = r["stakeholder_category"] or ROLE_METADATA.get(r["name"], {}).get("category", "General")
                matrix.append(RoleMatrixItem(
                    role_id=r_id,
                    role_name=r["name"],
                    role_code=code,
                    stakeholder_category=cat,
                    description=r["description"] or "",
                    is_system_role=bool(r["is_system_role"] if "is_system_role" in r.keys() else 1),
                    total_permissions=len(perms),
                    permissions=perms
                ))
            return matrix
        finally:
            if should_close:
                conn.close()

    @classmethod
    def compare_roles(cls, conn: sqlite3.Connection, role_names: List[str]) -> RoleCompareResponse:
        """Compare permissions between 2 to 5 roles to detect gaps or privilege overlaps."""
        cur = conn.cursor()
        role_perms: Dict[str, Set[str]] = {}

        for r_name in role_names:
            norm = normalize_role_name(r_name)
            cur.execute("""
                SELECT p.name
                FROM permissions p
                JOIN role_permissions rp ON p.id = rp.permission_id
                JOIN roles r ON rp.role_id = r.id
                WHERE r.name = ?;
            """, (norm,))
            role_perms[norm] = {row[0] for row in cur.fetchall()}

        if not role_perms:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No matching roles found.")

        # Common permissions across all compared roles
        common = set.intersection(*role_perms.values()) if role_perms else set()

        # Unique permissions for each role
        unique_by_role: Dict[str, List[str]] = {}
        for r, perms in role_perms.items():
            other_perms = set().union(*[p for other_r, p in role_perms.items() if other_r != r])
            unique_by_role[r] = sorted(list(perms - other_perms))

        summary = f"Evaluated {len(role_names)} roles. Found {len(common)} shared common permissions."
        return RoleCompareResponse(
            roles_evaluated=list(role_perms.keys()),
            common_permissions=sorted(list(common)),
            unique_permissions_by_role=unique_by_role,
            comparison_summary=summary
        )

    # -------------------------------------------------------------------------
    # 2. USER ACCESS & EFFECTIVE PERMISSIONS OVERVIEW
    # -------------------------------------------------------------------------

    @classmethod
    def get_user_permissions_overview(cls, conn: sqlite3.Connection, user_id: int) -> UserPermissionsDetailResponse:
        """Resolve full effective authorization profile for a user including active role, delegations, and temporary grants."""
        cur = conn.cursor()
        cur.execute("SELECT id, username FROM users WHERE id = ?;", (user_id,))
        u = cur.fetchone()
        if not u:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        # Assigned roles
        cur.execute("""
            SELECT r.name
            FROM roles r
            JOIN user_roles ur ON r.id = ur.role_id
            WHERE ur.user_id = ?
            ORDER BY r.id ASC;
        """, (user_id,))
        assigned_roles = [r[0] for r in cur.fetchall()]
        primary_role = assigned_roles[0] if assigned_roles else "student"

        # Active delegations received
        now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            SELECT d.id, d.delegator_user_id, u1.username as delegator_name,
                   d.delegatee_user_id, u2.username as delegatee_name,
                   d.role_id, r.name as role_name, d.permissions_json,
                   d.scope_type, d.scope_id, d.start_date, d.end_date, d.status, d.reason
            FROM user_delegations d
            LEFT JOIN users u1 ON d.delegator_user_id = u1.id
            LEFT JOIN users u2 ON d.delegatee_user_id = u2.id
            LEFT JOIN roles r ON d.role_id = r.id
            WHERE d.delegatee_user_id = ? AND d.status = 'Active' AND d.start_date <= ? AND d.end_date >= ?;
        """, (user_id, now_str, now_str))
        active_delegations = []
        delegated_role_ids = []
        for d in cur.fetchall():
            active_delegations.append(DelegationResponse(**dict(d)))
            if d["role_id"]:
                delegated_role_ids.append(d["role_id"])

        # Active temporary access grants
        cur.execute("""
            SELECT g.id, g.user_id, u.username, g.role_id, r.name as role_name,
                   g.permission_id, p.name as permission_name,
                   g.start_time, g.end_time, g.status, g.granted_by_user_id,
                   g.justification, g.created_at
            FROM temporary_access_grants g
            LEFT JOIN users u ON g.user_id = u.id
            LEFT JOIN roles r ON g.role_id = r.id
            LEFT JOIN permissions p ON g.permission_id = p.id
            WHERE g.user_id = ? AND g.status = 'Active' AND g.start_time <= ? AND g.end_time >= ?;
        """, (user_id, now_str, now_str))
        active_temp_grants = [TemporaryAccessResponse(**dict(g)) for g in cur.fetchall()]

        # Collect all effective permissions
        effective_perms: Set[str] = set()

        # From assigned roles
        for r_name in assigned_roles:
            cur.execute("""
                SELECT p.name
                FROM permissions p
                JOIN role_permissions rp ON p.id = rp.permission_id
                JOIN roles r ON rp.role_id = r.id
                WHERE r.name = ?;
            """, (r_name,))
            effective_perms.update([row[0] for row in cur.fetchall()])

        # From delegated roles
        for d_role_id in delegated_role_ids:
            cur.execute("""
                SELECT p.name
                FROM permissions p
                JOIN role_permissions rp ON p.id = rp.permission_id
                WHERE rp.role_id = ?;
            """, (d_role_id,))
            effective_perms.update([row[0] for row in cur.fetchall()])

        # From individual temporary permissions
        for tg in active_temp_grants:
            if tg.permission_name:
                effective_perms.add(tg.permission_name)

        # Scopes
        cur.execute("SELECT scope_type, scope_id, valid_until FROM user_scope_assignments WHERE user_id = ? AND status = 'Active';", (user_id,))
        scopes = [{"scope_type": r[0], "scope_id": r[1], "valid_until": r[2]} for r in cur.fetchall()]

        return UserPermissionsDetailResponse(
            user_id=u["id"],
            username=u["username"],
            primary_role=primary_role,
            all_assigned_roles=assigned_roles,
            active_role=primary_role,
            effective_permissions=sorted(list(effective_perms)),
            active_delegations=active_delegations,
            active_temporary_grants=active_temp_grants,
            assigned_scopes=scopes
        )

    # -------------------------------------------------------------------------
    # 3. DELEGATION & TEMPORARY ACCESS MANAGEMENT
    # -------------------------------------------------------------------------

    @classmethod
    def create_delegation(cls, conn: sqlite3.Connection, data: DelegationCreateRequest, actor_user_id: int) -> DelegationResponse:
        """Create a temporary authority delegation. Enforces that delegator actually possesses the authority being delegated."""
        cur = conn.cursor()

        # Validate delegator exists
        cur.execute("SELECT id, username FROM users WHERE id = ?;", (actor_user_id,))
        delegator = cur.fetchone()
        if not delegator:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid delegator account.")

        # Validate delegatee exists and is active
        cur.execute("SELECT id, username, is_active FROM users WHERE id = ?;", (data.delegatee_user_id,))
        delegatee = cur.fetchone()
        if not delegatee or not delegatee["is_active"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Delegatee account not found or inactive.")

        if actor_user_id == data.delegatee_user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Self-delegation is prohibited.")

        # If delegating a role, verify delegator holds that role (or is super_admin)
        if data.role_id:
            cur.execute("SELECT name FROM roles WHERE id = ?;", (data.role_id,))
            r_row = cur.fetchone()
            if not r_row:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Specified role does not exist.")
            role_name = r_row[0]

            # Verify delegator possesses this role
            cur.execute("""
                SELECT 1 FROM user_roles ur
                JOIN roles r ON ur.role_id = r.id
                WHERE ur.user_id = ? AND (r.name = ? OR r.name = 'super_admin');
            """, (actor_user_id, role_name))
            if not cur.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Privilege Escalation Blocked: You cannot delegate role '{role_name}' because you do not hold it."
                )

        # Date validation
        try:
            start_dt = datetime.strptime(data.start_date, "%Y-%m-%d %H:%M:%S")
            end_dt = datetime.strptime(data.end_date, "%Y-%m-%d %H:%M:%S")
            if end_dt <= start_dt:
                raise ValueError()
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid date range. Format must be 'YYYY-MM-DD HH:MM:SS' and end_date must be after start_date."
            )

        perms_json = json.dumps(data.permissions) if data.permissions else None

        cur.execute("""
            INSERT INTO user_delegations (
                delegator_user_id, delegatee_user_id, role_id, permissions_json,
                scope_type, scope_id, start_date, end_date, status, reason, approved_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?);
        """, (
            actor_user_id, data.delegatee_user_id, data.role_id, perms_json,
            data.scope_type, data.scope_id, data.start_date, data.end_date, data.reason, actor_user_id
        ))
        new_id = cur.lastrowid
        conn.commit()

        # Invalidate auth caches
        invalidate_user_auth_cache(data.delegatee_user_id)
        invalidate_role_cache()

        # Log security audit
        cls.record_authorization_audit(
            conn=conn,
            user_id=actor_user_id,
            username=delegator["username"],
            event_type="DELEGATION_CREATED",
            resource=f"user_delegations/{new_id}",
            action="CREATE",
            active_role="admin",
            outcome="ALLOW",
            reason=f"Delegated to user {delegatee['username']} until {data.end_date}: {data.reason}"
        )

        return cls.get_delegation_by_id(conn, new_id)

    @classmethod
    def get_delegation_by_id(cls, conn: sqlite3.Connection, delegation_id: int) -> DelegationResponse:
        cur = conn.cursor()
        cur.execute("""
            SELECT d.id, d.delegator_user_id, u1.username as delegator_name,
                   d.delegatee_user_id, u2.username as delegatee_name,
                   d.role_id, r.name as role_name, d.permissions_json,
                   d.scope_type, d.scope_id, d.start_date, d.end_date, d.status, d.reason,
                   d.approved_by_user_id, d.revoked_by_user_id, d.revoked_at, d.created_at
            FROM user_delegations d
            LEFT JOIN users u1 ON d.delegator_user_id = u1.id
            LEFT JOIN users u2 ON d.delegatee_user_id = u2.id
            LEFT JOIN roles r ON d.role_id = r.id
            WHERE d.id = ?;
        """, (delegation_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delegation record not found.")
        return DelegationResponse(**dict(row))

    @classmethod
    def revoke_delegation(cls, conn: sqlite3.Connection, delegation_id: int, actor_user_id: int) -> DelegationResponse:
        """Revoke an active delegation immediately."""
        cur = conn.cursor()
        cur.execute("SELECT id, delegator_user_id, delegatee_user_id, status FROM user_delegations WHERE id = ?;", (delegation_id,))
        del_row = cur.fetchone()
        if not del_row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delegation not found.")

        # Check permission: actor must be delegator or super_admin
        cur.execute("SELECT r.name FROM roles r JOIN user_roles ur ON r.id = ur.role_id WHERE ur.user_id = ?;", (actor_user_id,))
        roles = [r[0] for r in cur.fetchall()]
        if actor_user_id != del_row["delegator_user_id"] and "super_admin" not in roles and "institutional_admin" not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to revoke this delegation.")

        now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE user_delegations
            SET status = 'Revoked', revoked_by_user_id = ?, revoked_at = ?
            WHERE id = ?;
        """, (actor_user_id, now_str, delegation_id))
        conn.commit()

        # Invalidate auth cache
        invalidate_user_auth_cache(del_row["delegatee_user_id"])
        invalidate_role_cache()

        return cls.get_delegation_by_id(conn, delegation_id)

    @classmethod
    def list_delegations(
        cls,
        conn: sqlite3.Connection,
        user_id: Optional[int] = None,
        status_filter: Optional[str] = None
    ) -> DelegationListResponse:
        """List active and historical delegations."""
        cur = conn.cursor()
        query = """
            SELECT d.id, d.delegator_user_id, u1.username as delegator_name,
                   d.delegatee_user_id, u2.username as delegatee_name,
                   d.role_id, r.name as role_name, d.permissions_json,
                   d.scope_type, d.scope_id, d.start_date, d.end_date, d.status, d.reason,
                   d.approved_by_user_id, d.revoked_by_user_id, d.revoked_at, d.created_at
            FROM user_delegations d
            LEFT JOIN users u1 ON d.delegator_user_id = u1.id
            LEFT JOIN users u2 ON d.delegatee_user_id = u2.id
            LEFT JOIN roles r ON d.role_id = r.id
            WHERE 1=1
        """
        params = []
        if user_id:
            query += " AND (d.delegator_user_id = ? OR d.delegatee_user_id = ?)"
            params.extend([user_id, user_id])
        if status_filter:
            query += " AND d.status = ?"
            params.append(status_filter)
        query += " ORDER BY d.id DESC;"

        cur.execute(query, params)
        items = [DelegationResponse(**dict(r)) for r in cur.fetchall()]
        return DelegationListResponse(total=len(items), delegations=items)

    @classmethod
    def grant_temporary_access(cls, conn: sqlite3.Connection, data: TemporaryAccessCreateRequest, actor_user_id: int) -> TemporaryAccessResponse:
        """Grant a time-bound granular access privilege."""
        cur = conn.cursor()
        if not data.role_id and not data.permission_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Must specify either role_id or permission_id.")

        cur.execute("""
            INSERT INTO temporary_access_grants (
                user_id, role_id, permission_id, start_time, end_time, status, granted_by_user_id, justification
            ) VALUES (?, ?, ?, ?, ?, 'Active', ?, ?);
        """, (
            data.user_id, data.role_id, data.permission_id, data.start_time, data.end_time, actor_user_id, data.justification
        ))
        new_id = cur.lastrowid
        conn.commit()

        invalidate_user_auth_cache(data.user_id)
        invalidate_role_cache()

        return cls.get_temporary_access_by_id(conn, new_id)

    @classmethod
    def get_temporary_access_by_id(cls, conn: sqlite3.Connection, grant_id: int) -> TemporaryAccessResponse:
        cur = conn.cursor()
        cur.execute("""
            SELECT g.id, g.user_id, u.username, g.role_id, r.name as role_name,
                   g.permission_id, p.name as permission_name,
                   g.start_time, g.end_time, g.status, g.granted_by_user_id,
                   u2.username as granted_by_name, g.justification, g.created_at
            FROM temporary_access_grants g
            LEFT JOIN users u ON g.user_id = u.id
            LEFT JOIN users u2 ON g.granted_by_user_id = u2.id
            LEFT JOIN roles r ON g.role_id = r.id
            LEFT JOIN permissions p ON g.permission_id = p.id
            WHERE g.id = ?;
        """, (grant_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temporary grant not found.")
        return TemporaryAccessResponse(**dict(row))

    @classmethod
    def revoke_temporary_access(cls, conn: sqlite3.Connection, grant_id: int, actor_user_id: int) -> TemporaryAccessResponse:
        cur = conn.cursor()
        cur.execute("SELECT id, user_id FROM temporary_access_grants WHERE id = ?;", (grant_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temporary access grant not found.")

        now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE temporary_access_grants
            SET status = 'Revoked', revoked_by_user_id = ?, revoked_at = ?
            WHERE id = ?;
        """, (actor_user_id, now_str, grant_id))
        conn.commit()

        invalidate_user_auth_cache(row["user_id"])
        invalidate_role_cache()

        return cls.get_temporary_access_by_id(conn, grant_id)

    @classmethod
    def list_temporary_access(cls, conn: sqlite3.Connection, user_id: Optional[int] = None) -> TemporaryAccessListResponse:
        cur = conn.cursor()
        query = """
            SELECT g.id, g.user_id, u.username, g.role_id, r.name as role_name,
                   g.permission_id, p.name as permission_name,
                   g.start_time, g.end_time, g.status, g.granted_by_user_id,
                   u2.username as granted_by_name, g.justification, g.created_at
            FROM temporary_access_grants g
            LEFT JOIN users u ON g.user_id = u.id
            LEFT JOIN users u2 ON g.granted_by_user_id = u2.id
            LEFT JOIN roles r ON g.role_id = r.id
            LEFT JOIN permissions p ON g.permission_id = p.id
            WHERE 1=1
        """
        params = []
        if user_id:
            query += " AND g.user_id = ?"
            params.append(user_id)
        query += " ORDER BY g.id DESC;"

        cur.execute(query, params)
        items = [TemporaryAccessResponse(**dict(r)) for r in cur.fetchall()]
        return TemporaryAccessListResponse(total=len(items), grants=items)

    # -------------------------------------------------------------------------
    # 4. PRIVILEGED ACCESS MANAGEMENT (PAM) & BREAK-GLASS
    # -------------------------------------------------------------------------

    @classmethod
    def execute_break_glass(
        cls,
        conn: sqlite3.Connection,
        data: BreakGlassRequest,
        actor_user: Dict[str, Any],
        ip_address: Optional[str] = None
    ) -> BreakGlassResponse:
        """Emergency Break-Glass administrative access logging. Requires explicit justification and step-up confirmation."""
        cur = conn.cursor()
        user_id = actor_user["id"]
        username = actor_user["username"]
        session_uuid = f"BG-{uuid.uuid4().hex[:12].upper()}"

        cur.execute("""
            INSERT INTO privileged_access_logs (
                user_id, action, resource_type, resource_id, is_break_glass, justification, step_up_verified, ip_address
            ) VALUES (?, ?, ?, ?, 1, ?, 1, ?);
        """, (user_id, f"BREAK_GLASS:{data.action}", data.resource_type, data.resource_id, data.justification, ip_address))
        log_id = cur.lastrowid

        # Central security audit
        cls.record_authorization_audit(
            conn=conn,
            user_id=user_id,
            username=username,
            event_type="BREAK_GLASS_ACCESS",
            resource=f"{data.resource_type}/{data.resource_id}",
            action=data.action,
            active_role=actor_user.get("active_role", "super_admin"),
            outcome="ALLOW",
            reason=f"EMERGENCY BREAK-GLASS: {data.justification}",
            ip_address=ip_address
        )
        conn.commit()

        logger.critical(f"BREAK-GLASS PRIVILEGED ACCESS INITIATED by {username} ({user_id}): {data.action} on {data.resource_type}")

        return BreakGlassResponse(
            session_id=session_uuid,
            user_id=user_id,
            username=username,
            timestamp=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            audit_log_id=log_id
        )

    @classmethod
    def list_privileged_logs(cls, conn: sqlite3.Connection, is_break_glass: Optional[bool] = None, limit: int = 50) -> PrivilegedAccessListResponse:
        cur = conn.cursor()
        query = """
            SELECT p.id, p.user_id, u.username, p.action, p.resource_type, p.resource_id,
                   p.is_break_glass, p.justification, p.step_up_verified, p.ip_address, p.created_at
            FROM privileged_access_logs p
            LEFT JOIN users u ON p.user_id = u.id
            WHERE 1=1
        """
        params = []
        if is_break_glass is not None:
            query += " AND p.is_break_glass = ?"
            params.append(1 if is_break_glass else 0)
        query += " ORDER BY p.id DESC LIMIT ?;"
        params.append(limit)

        cur.execute(query, params)
        items = [
            PrivilegedAccessLogResponse(
                id=r["id"],
                user_id=r["user_id"],
                username=r["username"],
                action=r["action"],
                resource_type=r["resource_type"],
                resource_id=r["resource_id"],
                is_break_glass=bool(r["is_break_glass"]),
                justification=r["justification"],
                step_up_verified=bool(r["step_up_verified"]),
                ip_address=r["ip_address"],
                created_at=str(r["created_at"])
            ) for r in cur.fetchall()
        ]
        return PrivilegedAccessListResponse(total=len(items), logs=items)

    # -------------------------------------------------------------------------
    # 5. AUTHORIZATION SECURITY AUDIT LOGS
    # -------------------------------------------------------------------------

    @classmethod
    def record_authorization_audit(
        cls,
        conn: sqlite3.Connection,
        user_id: Optional[int],
        username: Optional[str],
        event_type: str,
        resource: str,
        action: str,
        active_role: Optional[str],
        outcome: str,
        reason: Optional[str] = None,
        ip_address: Optional[str] = None,
        target_id: Optional[str] = None
    ) -> None:
        """Record an immutable authorization decision or security event."""
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO authorization_audit_logs (
                    user_id, username, event_type, requested_resource, requested_action,
                    active_role, target_id, outcome, reason, ip_address
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (user_id, username, event_type, resource, action, active_role, target_id, outcome, reason, ip_address))
            conn.commit()
        except Exception as e:
            logger.warning(f"Failed to record authorization audit log: {e}")

    @classmethod
    def list_authorization_audit_logs(
        cls,
        conn: sqlite3.Connection,
        event_type: Optional[str] = None,
        outcome: Optional[str] = None,
        user_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> AuthorizationAuditListResponse:
        cur = conn.cursor()
        query = """
            SELECT id, user_id, username, event_type, requested_resource, requested_action,
                   active_role, target_id, outcome, reason, ip_address, created_at
            FROM authorization_audit_logs
            WHERE 1=1
        """
        params = []
        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)
        if outcome:
            query += " AND outcome = ?"
            params.append(outcome)
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)
        query += " ORDER BY id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        cur.execute(query, params)
        items = [AuthorizationAuditLogItem(**dict(r)) for r in cur.fetchall()]
        return AuthorizationAuditListResponse(total=len(items), logs=items)

    # -------------------------------------------------------------------------
    # 6. TRADE-BASED ACCESS ISOLATION (POKA-YOKE)
    # -------------------------------------------------------------------------

    @classmethod
    def check_trade_isolation(cls, active_role: str, inventory_category: str) -> None:
        """Poka-Yoke Defense: Enforce that maintenance technicians only view/request trade-appropriate supplies."""
        norm_role = normalize_role_name(active_role)
        cat_lower = inventory_category.lower().strip()

        trade_matrix = {
            "plumber": {"plumbing", "sanitary", "pipes", "drainage", "taps"},
            "electrician": {"electrical", "lighting", "wiring", "appliances", "breakers"},
            "carpenter": {"carpentry", "wood", "furniture", "locks", "doors", "windows"},
            "head_chef": {"kitchen", "groceries", "food", "spices", "cooking_oil"},
            "mess_manager": {"food", "groceries", "dining", "rations", "dairy"},
            "housekeeping_staff": {"cleaning", "sanitation", "detergent", "disinfectant", "housekeeping"}
        }

        if norm_role in trade_matrix:
            allowed_cats = trade_matrix[norm_role]
            if not any(a in cat_lower for a in allowed_cats):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Trade Isolation Enforced: Role '{active_role}' is restricted to '{', '.join(sorted(allowed_cats))}' materials only. Cannot access '{inventory_category}'."
                )
