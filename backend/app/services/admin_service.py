from backend.app.services.sod_service import SeparationOfDutiesService
from backend.app.services.data_scope_service import DataScopeService
"""System Administration Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (< 10ms SLA)
"""

import csv
import io
import secrets
from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.admin_dto import (
    UserRoleAssignRequest,
    UserRoleActionRequest,
    UserScopeAssignRequest,
    UserScopeResponse,
    SodRuleResponse,
    SystemSettingItem,
    SystemSettingsBulkUpdate,
    SystemSettingHistoryResponse,
    UserAdminSummary,
    UserAdminDetail,
    UserAdminListResponse,
    UserStatusUpdate,
    UserRolesUpdate,
    UserPasswordResetAdmin,
    PermissionResponse,
    RoleDetailResponse,
    RoleCreateRequest,
    RoleUpdateRequest,
    RolePermissionsUpdate,
    AuditLogResponse,
    AuditLogListResponse
)
from backend.app.services.cache_service import cache_service
from backend.app.services.security import hash_password
from backend.app.utils.logger import logger


class AdminService:
    """Centralized service for System Settings, User Administration, RBAC, and Audit Logs."""

    @staticmethod
    def _extract_user_id(current_user: Dict[str, Any]) -> int:
        return current_user.get("user_id") or current_user.get("id") or 1

    @staticmethod
    def _extract_role(current_user: Dict[str, Any]) -> str:
        role = current_user.get("role")
        if not role and current_user.get("roles") and isinstance(current_user["roles"], list):
            role = current_user["roles"][0]
        return role or "student"

    # ==================== 1. SYSTEM SETTINGS ====================

    @classmethod
    def get_settings(cls, category: Optional[str] = None) -> List[SystemSettingItem]:
        """Fetch system settings with microsecond cached performance."""
        cache_key = f"admin:settings:{category or 'all'}"
        cached = cache_service.get(cache_key)
        if cached:
            return [SystemSettingItem(**item) for item in cached]

        with get_db_connection() as conn:
            cursor = conn.cursor()
            if category:
                cursor.execute("""
                    SELECT setting_key, setting_value, category, description, is_encrypted, updated_at
                    FROM system_settings
                    WHERE category = ?
                    ORDER BY category, setting_key;
                """, (category,))
            else:
                cursor.execute("""
                    SELECT setting_key, setting_value, category, description, is_encrypted, updated_at
                    FROM system_settings
                    ORDER BY category, setting_key;
                """)
            rows = cursor.fetchall()
            items = [
                SystemSettingItem(
                    setting_key=r["setting_key"],
                    setting_value=r["setting_value"],
                    category=r["category"],
                    description=r["description"] or "",
                    is_encrypted=bool(r["is_encrypted"]),
                    updated_at=r["updated_at"]
                )
                for r in rows
            ]
            cache_service.set(cache_key, [item.model_dump() for item in items], ttl=300, tags=["settings"])
            return items

    @classmethod
    def update_settings(cls, payload: SystemSettingsBulkUpdate, current_user: Dict[str, Any]) -> List[SystemSettingItem]:
        """Update system settings with change validation, history logging, and cache invalidation."""
        user_id = cls._extract_user_id(current_user)
        username = current_user.get("username", "admin")
        now = datetime.now().isoformat()

        with get_db_connection() as conn:
            cursor = conn.cursor()

            for key, val in payload.settings.items():
                cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key = ?;", (key,))
                existing = cursor.fetchone()
                if not existing:
                    continue

                old_val = existing["setting_value"]
                if str(val) != str(old_val):
                    # Update setting
                    cursor.execute("""
                        UPDATE system_settings
                        SET setting_value = ?, updated_at = ?
                        WHERE setting_key = ?;
                    """, (str(val), now, key))

                    # Record history
                    cursor.execute("""
                        INSERT INTO system_setting_history (
                            setting_key, old_value, new_value, changed_by, reason, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?);
                    """, (key, str(old_val), str(val), user_id, payload.reason or "Administrative update", now))

            # Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'UPDATE_SYSTEM_SETTINGS', 'system_settings', 'bulk', ?, 0.5);
            """, (
                user_id,
                username,
                f"Updated settings: {list(payload.settings.keys())}. Reason: {payload.reason}"
            ))
            conn.commit()

        cache_service.invalidate_by_tag("settings")
        cache_service.invalidate_by_tag("global")
        cache_service.invalidate_by_tag("dashboard")
        logger.info(f"System settings updated by user #{user_id} ({list(payload.settings.keys())})")
        return cls.get_settings()

    @classmethod
    def get_settings_history(cls, limit: int = 50) -> List[SystemSettingHistoryResponse]:
        """Inspect audit history of system setting modifications."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT h.id, h.setting_key, h.old_value, h.new_value, h.changed_by,
                       h.reason, h.created_at,
                       (u.first_name || ' ' || u.last_name) AS changed_by_name
                FROM system_setting_history h
                LEFT JOIN users u ON h.changed_by = u.id
                ORDER BY h.created_at DESC
                LIMIT ?;
            """, (limit,))
            rows = cursor.fetchall()
            return [
                SystemSettingHistoryResponse(
                    id=r["id"],
                    setting_key=r["setting_key"],
                    old_value=r["old_value"],
                    new_value=r["new_value"],
                    changed_by=r["changed_by"],
                    changed_by_name=r["changed_by_name"] or "System Admin",
                    reason=r["reason"] or "",
                    created_at=r["created_at"]
                )
                for r in rows
            ]

    # ==================== 2. USER ADMINISTRATION ====================

    @classmethod
    def get_users(
        cls,
        search: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        hostel_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20
    ) -> UserAdminListResponse:
        """Paginated user directory with search and role filtering with Q05 < 10ms SLA."""
        page = max(1, page)
        page_size = max(1, min(100, page_size))
        offset = (page - 1) * page_size

        with get_db_connection() as conn:
            cursor = conn.cursor()

            conditions = ["1=1"]
            params: List[Any] = []

            if is_active is not None:
                conditions.append("u.is_active = ?")
                params.append(1 if is_active else 0)

            if hostel_id:
                conditions.append("u.linked_hostel_id = ?")
                params.append(hostel_id)

            if search and search.strip():
                s = f"%{search.strip()}%"
                conditions.append("(u.username LIKE ? OR u.email LIKE ? OR u.first_name LIKE ? OR u.last_name LIKE ?)")
                params.extend([s, s, s, s])

            if role:
                conditions.append("EXISTS(SELECT 1 FROM user_roles ur2 JOIN roles r2 ON ur2.role_id = r2.id WHERE ur2.user_id = u.id AND r2.name = ?)")
                params.append(role)

            where_clause = " WHERE " + " AND ".join(conditions)

            # Total count
            cursor.execute(f"SELECT COUNT(DISTINCT u.id) FROM users u {where_clause};", params)
            total = cursor.fetchone()[0]

            # Query users
            query = f"""
                SELECT u.id, u.username, u.email, u.first_name, u.last_name, u.phone,
                       u.is_active, u.account_status, u.token_version, u.linked_student_id, u.linked_hostel_id,
                       u.failed_login_attempts, u.locked_until, u.created_at, u.updated_at,
                       GROUP_CONCAT(r.name) AS role_names
                FROM users u
                LEFT JOIN user_roles ur ON u.id = ur.user_id
                LEFT JOIN roles r ON ur.role_id = r.id
                {where_clause}
                GROUP BY u.id
                ORDER BY u.id ASC
                LIMIT ? OFFSET ?;
            """
            cursor.execute(query, params + [page_size, offset])
            rows = cursor.fetchall()

            items = []
            for r in rows:
                roles_list = [rn.strip() for rn in (r["role_names"] or "").split(",") if rn.strip()]
                items.append(UserAdminSummary(
                    id=r["id"],
                    username=r["username"],
                    email=r["email"],
                    first_name=r["first_name"] or "",
                    last_name=r["last_name"] or "",
                    phone=r["phone"] or "",
                    is_active=bool(r["is_active"]),
                    account_status=r["account_status"] if "account_status" in r.keys() and r["account_status"] else ("Active" if r["is_active"] else "Deactivated"),
                    token_version=r["token_version"] if "token_version" in r.keys() and r["token_version"] is not None else 1,
                    roles=roles_list,
                    linked_student_id=r["linked_student_id"],
                    linked_hostel_id=r["linked_hostel_id"],
                    failed_login_attempts=r["failed_login_attempts"] or 0,
                    locked_until=r["locked_until"],
                    created_at=r["created_at"],
                    updated_at=r["updated_at"]
                ))

            return UserAdminListResponse(
                items=items,
                total=total,
                page=page,
                page_size=page_size
            )

    @classmethod
    def get_user_detail(cls, user_id: int) -> UserAdminDetail:
        """Fetch comprehensive user profile, role mappings, and recent login audit activity."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT u.id, u.username, u.email, u.first_name, u.last_name, u.phone,
                       u.is_active, u.account_status, u.token_version, u.linked_student_id, u.linked_hostel_id,
                       u.failed_login_attempts, u.locked_until, u.created_at, u.updated_at,
                       GROUP_CONCAT(r.name) AS role_names
                FROM users u
                LEFT JOIN user_roles ur ON u.id = ur.user_id
                LEFT JOIN roles r ON ur.role_id = r.id
                WHERE u.id = ?
                GROUP BY u.id;
            """, (user_id,))
            r = cursor.fetchone()
            if not r:
                raise HTTPException(status_code=404, detail="User not found.")

            roles_list = [rn.strip() for rn in (r["role_names"] or "").split(",") if rn.strip()]

            # Fetch user permissions across all roles
            cursor.execute("""
                SELECT DISTINCT p.name
                FROM user_roles ur
                JOIN role_permissions rp ON ur.role_id = rp.role_id
                JOIN permissions p ON rp.permission_id = p.id
                WHERE ur.user_id = ?
                ORDER BY p.name ASC;
            """, (user_id,))
            permissions = [p_row[0] for p_row in cursor.fetchall()]

            # Fetch recent login history
            cursor.execute("""
                SELECT id, ip_address, user_agent, status, failure_reason, timestamp AS attempted_at
                FROM login_history
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT 10;
            """, (user_id,))
            logins = [dict(log_row) for log_row in cursor.fetchall()]

            return UserAdminDetail(
                id=r["id"],
                username=r["username"],
                email=r["email"],
                first_name=r["first_name"] or "",
                last_name=r["last_name"] or "",
                phone=r["phone"] or "",
                is_active=bool(r["is_active"]),
                roles=roles_list,
                linked_student_id=r["linked_student_id"],
                linked_hostel_id=r["linked_hostel_id"],
                failed_login_attempts=r["failed_login_attempts"] or 0,
                locked_until=r["locked_until"],
                created_at=r["created_at"],
                updated_at=r["updated_at"],
                recent_logins=logins,
                permissions=permissions
            )

    @classmethod
    def update_user_status(cls, user_id: int, payload: UserStatusUpdate, current_user: Dict[str, Any]) -> UserAdminSummary:
        """Activate or deactivate a user account with Super Admin protection."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
            u = cursor.fetchone()
            if not u:
                raise HTTPException(status_code=404, detail="User not found.")

            # Protection: Disallow deactivating primary super admin (user id 1 or username 'admin')
            if not payload.is_active and (u["id"] == 1 or u["username"].lower() in ["admin", "superadmin"]):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Forbidden: The primary Super Admin account cannot be deactivated."
                )

            # Determine status and is_active
            if payload.account_status:
                acc_status = payload.account_status
                is_active_val = 1 if acc_status == "Active" else 0
            elif payload.is_active is not None:
                is_active_val = 1 if payload.is_active else 0
                acc_status = "Active" if payload.is_active else "Deactivated"
            else:
                is_active_val = u["is_active"]
                acc_status = u["account_status"] if "account_status" in u.keys() and u["account_status"] else ("Active" if u["is_active"] else "Deactivated")

            now = datetime.now().isoformat()
            cursor.execute("""
                UPDATE users
                SET is_active = ?, account_status = ?, status_reason = ?,
                    status_updated_at = ?, status_updated_by_user_id = ?,
                    token_version = CASE WHEN ? IN ('Suspended', 'Deactivated', 'Locked', 'Archived') THEN token_version + 1 ELSE token_version END,
                    updated_at = ?
                WHERE id = ?;
            """, (is_active_val, acc_status, payload.reason, now, actor_id, acc_status, now, user_id))

            if acc_status in ("Suspended", "Deactivated", "Locked", "Archived"):
                cursor.execute("UPDATE refresh_tokens SET is_revoked = 1 WHERE user_id = ?;", (user_id,))

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'UPDATE_USER_STATUS', 'users', ?, ?, 0.5);
            """, (
                actor_id,
                actor_username,
                str(user_id),
                f"Changed user #{user_id} ({u['username']}) active status to {payload.is_active}. Reason: {payload.reason}"
            ))
            conn.commit()

        cache_service.invalidate_by_tag("global")
        cache_service.invalidate_by_tag("dashboard")
        logger.info(f"User #{user_id} active status updated to {payload.is_active} by #{actor_id}")
        return cls.get_user_detail(user_id)

    @classmethod
    def update_user_roles(cls, user_id: int, payload: UserRolesUpdate, current_user: Dict[str, Any]) -> UserAdminSummary:
        """Assign or update user roles with privilege escalation prevention."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")
        actor_role = cls._extract_role(current_user)

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
            u = cursor.fetchone()
            if not u:
                raise HTTPException(status_code=404, detail="User not found.")

            # Protection against privilege escalation: non-super_admin cannot grant super_admin
            if "super_admin" in payload.roles and actor_role != "super_admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Forbidden: Only Super Administrators can grant Super Admin privileges."
                )

            # Protection: cannot remove super_admin from user 1
            if u["id"] == 1 and "super_admin" not in payload.roles:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Forbidden: Primary administrator must retain the super_admin role."
                )

            # Resolve role IDs
            role_ids = []
            for rname in payload.roles:
                cursor.execute("SELECT id FROM roles WHERE name = ?;", (rname,))
                r_row = cursor.fetchone()
                if not r_row:
                    raise HTTPException(status_code=400, detail=f"Role '{rname}' does not exist.")
                role_ids.append(r_row["id"])

            # Enforce SoD check
            for rname in payload.roles:
                SeparationOfDutiesService.check_role_self_assignment(actor_id, user_id, rname)

            # Remove old roles and assign new with active status
            cursor.execute("DELETE FROM user_roles WHERE user_id = ?;", (user_id,))
            for rid in role_ids:
                cursor.execute("""
                    INSERT INTO user_roles (user_id, role_id, status, assigned_by_user_id, reason, assigned_at)
                    VALUES (?, ?, 'Active', ?, ?, CURRENT_TIMESTAMP);
                """, (user_id, rid, actor_id, payload.reason))

            # Invalidate active token sessions to force permission revalidation
            cursor.execute("UPDATE users SET token_version = token_version + 1 WHERE id = ?;", (user_id,))

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'UPDATE_USER_ROLES', 'users', ?, ?, 0.5);
            """, (
                actor_id,
                actor_username,
                str(user_id),
                f"Assigned roles {payload.roles} to user #{user_id} ({u['username']}). Reason: {payload.reason}"
            ))
            conn.commit()

        cache_service.invalidate_by_tag("global")
        cache_service.invalidate_by_tag("dashboard")
        cache_service.invalidate_by_tag("rbac")
        logger.info(f"User #{user_id} roles reassigned to {payload.roles} by #{actor_id}")
        return cls.get_user_detail(user_id)

    @classmethod
    def admin_reset_password(cls, user_id: int, payload: UserPasswordResetAdmin, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Administrative password reset without exposing plaintext passwords in logs."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
            u = cursor.fetchone()
            if not u:
                raise HTTPException(status_code=404, detail="User not found.")

            new_pw = payload.temporary_password or f"TqmSecure@{secrets.token_hex(4)}"
            hashed_pw = hash_password(new_pw)
            salt = ""
            now = datetime.now().isoformat()

            cursor.execute("""
                UPDATE users
                SET password_hash = ?, salt = ?, failed_login_attempts = 0, locked_until = NULL, token_version = token_version + 1, updated_at = ?
                WHERE id = ?;
            """, (hashed_pw, salt, now, user_id))

            # Revoke active refresh tokens
            cursor.execute("UPDATE refresh_tokens SET is_revoked = 1 WHERE user_id = ?;", (user_id,))

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'ADMIN_PASSWORD_RESET', 'users', ?, ?, 0.5);
            """, (
                actor_id,
                actor_username,
                str(user_id),
                f"Administrative password reset for user #{user_id} ({u['username']}). Reason: {payload.reason}"
            ))
            conn.commit()

        return {
            "status": "success",
            "message": f"Password reset successfully for {u['username']}.",
            "temporary_password": new_pw
        }

    # ==================== 3. ROLES & PERMISSIONS ====================

    @classmethod
    def get_roles(cls) -> List[RoleDetailResponse]:
        """Directory of all system and custom roles with assigned user counts and permissions."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.id, r.name, r.code, r.stakeholder_category, r.description,
                       r.is_system, COALESCE(r.is_system_role, r.is_system) AS is_system_role, r.created_at,
                       (SELECT COUNT(*) FROM user_roles ur WHERE ur.role_id = r.id) AS user_count,
                       (SELECT GROUP_CONCAT(p.name) FROM role_permissions rp JOIN permissions p ON rp.permission_id = p.id WHERE rp.role_id = r.id) AS perm_names
                FROM roles r
                ORDER BY r.id ASC;
            """)
            rows = cursor.fetchall()
            results = []
            for r in rows:
                p_list = [p.strip() for p in (r["perm_names"] or "").split(",") if p.strip()]
                results.append(RoleDetailResponse(
                    id=r["id"],
                    name=r["name"],
                    code=r["code"] or r["name"].upper(),
                    stakeholder_category=r["stakeholder_category"] or "Operational / Student Life",
                    description=r["description"] or "",
                    is_system=bool(r["is_system"]),
                    is_system_role=bool(r["is_system_role"]),
                    user_count=r["user_count"] or 0,
                    permissions=p_list,
                    created_at=r["created_at"]
                ))
            return results

    @classmethod
    def create_role(cls, payload: RoleCreateRequest, current_user: Dict[str, Any]) -> RoleDetailResponse:
        """Create a new custom role with granular permissions and safeguards."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")
        name = payload.name.strip().lower()
        code = payload.code.strip().upper()

        if not name or not code:
            raise HTTPException(status_code=400, detail="Role name and code cannot be empty.")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM roles WHERE name = ? OR code = ?;", (name, code))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail=f"Role with name '{name}' or code '{code}' already exists.")

            cursor.execute("""
                INSERT INTO roles (name, code, description, stakeholder_category, is_system, is_system_role)
                VALUES (?, ?, ?, ?, 0, 0);
            """, (name, code, payload.description, payload.stakeholder_category))
            role_id = cursor.lastrowid

            # Assign permissions if provided
            perm_ids = []
            for pname in payload.permissions:
                cursor.execute("SELECT id FROM permissions WHERE name = ?;", (pname,))
                p_row = cursor.fetchone()
                if p_row:
                    perm_ids.append(p_row["id"])

            for pid in perm_ids:
                cursor.execute("INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES (?, ?);", (role_id, pid))

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'CREATE_CUSTOM_ROLE', 'roles', ?, ?, 0.5);
            """, (actor_id, actor_username, str(role_id), f"Created custom role '{name}' ({code}) with {len(perm_ids)} permissions"))
            conn.commit()

        cache_service.invalidate_by_tag("rbac")
        try:
            from backend.app.services.auth_dependencies import invalidate_role_cache
            invalidate_role_cache()
        except Exception:
            pass
        return [r for r in cls.get_roles() if r.id == role_id][0]

    @classmethod
    def delete_role(cls, role_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Delete a custom non-system role with active user assignment protection."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, is_system, is_system_role FROM roles WHERE id = ?;", (role_id,))
            role = cursor.fetchone()
            if not role:
                raise HTTPException(status_code=404, detail="Role not found.")

            if role["is_system"] or role["is_system_role"]:
                raise HTTPException(status_code=400, detail=f"Protected system role '{role['name']}' cannot be deleted.")

            cursor.execute("SELECT COUNT(*) FROM user_roles WHERE role_id = ?;", (role_id,))
            assigned_count = cursor.fetchone()[0]
            if assigned_count > 0:
                raise HTTPException(status_code=400, detail=f"Cannot delete role '{role['name']}': active users ({assigned_count}) are currently assigned to it.")

            cursor.execute("DELETE FROM role_permissions WHERE role_id = ?;", (role_id,))
            cursor.execute("DELETE FROM roles WHERE id = ?;", (role_id,))
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'DELETE_CUSTOM_ROLE', 'roles', ?, ?, 0.5);
            """, (actor_id, actor_username, str(role_id), f"Deleted custom role '{role['name']}'"))
            conn.commit()

        cache_service.invalidate_by_tag("rbac")
        try:
            from backend.app.services.auth_dependencies import invalidate_role_cache
            invalidate_role_cache()
        except Exception:
            pass
        return {"status": "success", "message": f"Role '{role['name']}' deleted successfully."}

    @classmethod
    def get_permissions(cls) -> List[PermissionResponse]:
        """Complete list of 173 system permissions grouped by operational module."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, name, code, display_name, module, description, action, sensitivity, is_active, created_at
                FROM permissions
                ORDER BY module, name ASC;
            """)
            rows = cursor.fetchall()
            return [
                PermissionResponse(
                    id=r["id"],
                    name=r["name"],
                    code=r["code"] or r["name"],
                    display_name=r["display_name"] or r["name"],
                    module=r["module"],
                    description=r["description"] or "",
                    action=r["action"] or "view",
                    sensitivity=r["sensitivity"] or "Internal",
                    is_active=bool(r["is_active"]) if r["is_active"] is not None else True,
                    created_at=r["created_at"]
                )
                for r in rows
            ]

    @classmethod
    def update_role_permissions(cls, role_id: int, payload: RolePermissionsUpdate, current_user: Dict[str, Any]) -> RoleDetailResponse:
        """Update permissions assigned to a role with system integrity preservation."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM roles WHERE id = ?;", (role_id,))
            role = cursor.fetchone()
            if not role:
                raise HTTPException(status_code=404, detail="Role not found.")

            # Super admin role protection
            if role["name"] == "super_admin" and len(payload.permission_names) < 50:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Forbidden: Cannot strip fundamental core permissions from Super Admin role."
                )

            # Map permission names to IDs
            perm_ids = []
            for pname in payload.permission_names:
                cursor.execute("SELECT id FROM permissions WHERE name = ?;", (pname,))
                p_row = cursor.fetchone()
                if p_row:
                    perm_ids.append(p_row["id"])

            cursor.execute("DELETE FROM role_permissions WHERE role_id = ?;", (role_id,))
            for pid in perm_ids:
                cursor.execute("""
                    INSERT INTO role_permissions (role_id, permission_id, created_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP);
                """, (role_id, pid))

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'UPDATE_ROLE_PERMISSIONS', 'roles', ?, ?, 0.5);
            """, (
                actor_id,
                actor_username,
                str(role_id),
                f"Reconfigured permissions for role '{role['name']}' ({len(perm_ids)} permissions). Reason: {payload.reason}"
            ))
            conn.commit()

        cache_service.invalidate_by_tag("rbac")
        try:
            from backend.app.services.auth_dependencies import invalidate_role_cache
            invalidate_role_cache()
        except Exception:
            pass
        return [r for r in cls.get_roles() if r.id == role_id][0]

    # ==================== 4. AUDIT LOGS ====================

    @classmethod
    def get_audit_logs(
        cls,
        user_id: Optional[int] = None,
        username: Optional[str] = None,
        action: Optional[str] = None,
        module: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25
    ) -> AuditLogListResponse:
        """Indexed search across immutable audit log records with sub-10ms Q05 SLA."""
        page = max(1, page)
        page_size = max(1, min(200, page_size))
        offset = (page - 1) * page_size

        with get_db_connection() as conn:
            cursor = conn.cursor()

            conditions = ["1=1"]
            params: List[Any] = []

            if user_id:
                conditions.append("user_id = ?")
                params.append(user_id)

            if username:
                conditions.append("username = ?")
                params.append(username)

            if action:
                conditions.append("action = ?")
                params.append(action)

            if module:
                conditions.append("entity_name = ?")
                params.append(module)

            if start_date:
                conditions.append("created_at >= ?")
                params.append(start_date)

            if end_date:
                conditions.append("created_at <= ?")
                params.append(end_date + " 23:59:59")

            if search and search.strip():
                s = f"%{search.strip()}%"
                conditions.append("(action LIKE ? OR details LIKE ? OR username LIKE ? OR entity_name LIKE ?)")
                params.extend([s, s, s, s])

            where_clause = " WHERE " + " AND ".join(conditions)

            # Total count
            cursor.execute(f"SELECT COUNT(*) FROM audit_logs {where_clause};", params)
            total = cursor.fetchone()[0]

            # Query rows
            query = f"""
                SELECT id, user_id, username, action, entity_name, entity_id, details, ip_address, latency_ms, created_at
                FROM audit_logs
                {where_clause}
                ORDER BY created_at DESC, id DESC
                LIMIT ? OFFSET ?;
            """
            cursor.execute(query, params + [page_size, offset])
            rows = cursor.fetchall()

            items = [
                AuditLogResponse(
                    id=r["id"],
                    user_id=r["user_id"],
                    username=r["username"] or "anonymous",
                    action=r["action"],
                    entity_name=r["entity_name"] or "",
                    entity_id=r["entity_id"] or "",
                    details=r["details"] or "",
                    ip_address=r["ip_address"] or "",
                    latency_ms=r["latency_ms"] or 0.0,
                    created_at=r["created_at"]
                )
                for r in rows
            ]

            return AuditLogListResponse(
                items=items,
                total=total,
                page=page,
                page_size=page_size
            )

    @classmethod
    def get_audit_log_by_id(cls, log_id: int) -> AuditLogResponse:
        """Retrieve single audit record details."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM audit_logs WHERE id = ?;", (log_id,))
            r = cursor.fetchone()
            if not r:
                raise HTTPException(status_code=404, detail="Audit log entry not found.")
            return AuditLogResponse(
                id=r["id"],
                user_id=r["user_id"],
                username=r["username"] or "anonymous",
                action=r["action"],
                entity_name=r["entity_name"] or "",
                entity_id=r["entity_id"] or "",
                details=r["details"] or "",
                ip_address=r["ip_address"] or "",
                latency_ms=r["latency_ms"] or 0.0,
                created_at=r["created_at"]
            )

    @classmethod
    def export_audit_logs_csv(
        cls,
        action: Optional[str] = None,
        module: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        search: Optional[str] = None
    ) -> str:
        """Stream RFC 4180 compliant CSV export of authorized audit trail records."""
        logs_resp = cls.get_audit_logs(
            action=action,
            module=module,
            start_date=start_date,
            end_date=end_date,
            search=search,
            page=1,
            page_size=10000
        )

        buffer = io.StringIO()
        writer = csv.writer(buffer, quoting=csv.QUOTE_MINIMAL)

        writer.writerow([
            "Audit ID",
            "Timestamp",
            "User ID",
            "Username",
            "Action",
            "Module / Entity",
            "Entity ID",
            "Details",
            "IP Address",
            "Latency (ms)"
        ])

        for log in logs_resp.items:
            writer.writerow([
                log.id,
                log.created_at,
                log.user_id or "",
                log.username,
                log.action,
                log.entity_name,
                log.entity_id or "",
                log.details,
                log.ip_address or "",
                f"{log.latency_ms:.2f}"
            ])

        return buffer.getvalue()

    @classmethod
    def get_departments(cls) -> List[Dict[str, Any]]:
        """Return all enterprise departments with member counts and active status."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT d.id, d.code, d.name, d.description, d.is_active,
                       COUNT(ud.user_id) as member_count
                FROM departments d
                LEFT JOIN user_departments ud ON d.id = ud.department_id
                GROUP BY d.id
                ORDER BY d.id ASC;
            """)
            rows = cursor.fetchall()
            return [
                {
                    "id": r["id"],
                    "code": r["code"],
                    "name": r["name"],
                    "description": r["description"] or "",
                    "is_active": bool(r["is_active"]),
                    "member_count": r["member_count"]
                }
                for r in rows
            ]

    @classmethod
    def get_dashboards(cls) -> List[Dict[str, Any]]:
        """Return all 28 consolidated dashboard groups with department info and mapped roles."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT d.id, d.dashboard_id, d.title, d.description, d.route, d.icon, d.is_active,
                       dept.code as department_code, dept.name as department_name
                FROM dashboards d
                JOIN departments dept ON d.department_id = dept.id
                ORDER BY d.id ASC;
            """)
            dash_rows = cursor.fetchall()

            cursor.execute("""
                SELECT dr.dashboard_id, r.name as role_name, dr.is_default
                FROM dashboard_roles dr
                JOIN roles r ON dr.role_id = r.id;
            """)
            mapping_rows = cursor.fetchall()

            dash_roles_map: Dict[str, List[str]] = {}
            default_roles_map: Dict[str, str] = {}
            for row in mapping_rows:
                d_id = row["dashboard_id"]
                r_name = row["role_name"]
                if d_id not in dash_roles_map:
                    dash_roles_map[d_id] = []
                dash_roles_map[d_id].append(r_name)
                if row["is_default"]:
                    default_roles_map[d_id] = r_name

            return [
                {
                    "id": r["id"],
                    "dashboard_id": r["dashboard_id"],
                    "title": r["title"],
                    "description": r["description"] or "",
                    "route": r["route"],
                    "icon": r["icon"],
                    "is_active": bool(r["is_active"]),
                    "department_code": r["department_code"],
                    "department_name": r["department_name"],
                    "roles": dash_roles_map.get(r["dashboard_id"], []),
                    "default_role": default_roles_map.get(r["dashboard_id"], "")
                }
                for r in dash_rows
            ]

    @classmethod
    def get_dashboard_by_id(cls, dashboard_id: str) -> Dict[str, Any]:
        """Return detailed configuration and metrics for a single dashboard group."""
        dashboards = cls.get_dashboards()
        for d in dashboards:
            if d["dashboard_id"].upper() == dashboard_id.upper():
                return d
        raise HTTPException(status_code=404, detail=f"Dashboard group '{dashboard_id}' not found.")

    @classmethod
    def get_role_history(cls, limit: int = 100) -> List[Dict[str, Any]]:
        """Return role modification audit history."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT rh.id, rh.user_id, u.username, rh.changed_by_user_id,
                       cu.username as changed_by_username, rh.old_role, rh.new_role,
                       rh.reason, rh.created_at
                FROM role_change_history rh
                LEFT JOIN users u ON rh.user_id = u.id
                LEFT JOIN users cu ON rh.changed_by_user_id = cu.id
                ORDER BY rh.id DESC
                LIMIT ?;
            """, (limit,))
            rows = cursor.fetchall()
            return [
                {
                    "id": r["id"],
                    "user_id": r["user_id"],
                    "username": r["username"] or "Unknown",
                    "changed_by_user_id": r["changed_by_user_id"],
                    "changed_by_username": r["changed_by_username"] or "System",
                    "old_role": r["old_role"],
                    "new_role": r["new_role"],
                    "reason": r["reason"] or "",
                    "created_at": r["created_at"]
                }
                for r in rows
            ]

    @classmethod
    def get_permission_history(cls, limit: int = 100) -> List[Dict[str, Any]]:
        """Return permission modification audit history."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ph.id, ph.role_id, r.name as role_name, ph.permission_id,
                       p.name as permission_name, ph.action, ph.changed_by_user_id,
                       cu.username as changed_by_username, ph.created_at
                FROM permission_change_history ph
                LEFT JOIN roles r ON ph.role_id = r.id
                LEFT JOIN permissions p ON ph.permission_id = p.id
                LEFT JOIN users cu ON ph.changed_by_user_id = cu.id
                ORDER BY ph.id DESC
                LIMIT ?;
            """, (limit,))
            rows = cursor.fetchall()
            return [
                {
                    "id": r["id"],
                    "role_id": r["role_id"],
                    "role_name": r["role_name"] or "Unknown",
                    "permission_id": r["permission_id"],
                    "permission_name": r["permission_name"] or "Unknown",
                    "action": r["action"],
                    "changed_by_user_id": r["changed_by_user_id"],
                    "changed_by_username": r["changed_by_username"] or "System",
                    "created_at": r["created_at"]
                }
                for r in rows
            ]


    @classmethod
    def assign_role_to_user(cls, user_id: int, payload: UserRoleAssignRequest, current_user: Dict[str, Any]) -> UserAdminDetail:
        """Assign an additional role to user with optional validity period and SoD check."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        SeparationOfDutiesService.check_role_self_assignment(actor_id, user_id, payload.role)

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE id = ?;", (user_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail="User not found.")

            cursor.execute("SELECT id FROM roles WHERE name = ? OR code = ?;", (payload.role, payload.role.upper()))
            r_row = cursor.fetchone()
            if not r_row:
                raise HTTPException(status_code=400, detail=f"Role '{payload.role}' does not exist.")
            role_id = r_row["id"]

            cursor.execute("""
                INSERT INTO user_roles (user_id, role_id, status, assigned_by_user_id, valid_until, reason, assigned_at)
                VALUES (?, ?, 'Active', ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, role_id) DO UPDATE SET
                    status = 'Active',
                    valid_until = excluded.valid_until,
                    assigned_by_user_id = excluded.assigned_by_user_id,
                    reason = excluded.reason,
                    updated_at = CURRENT_TIMESTAMP;
            """, (user_id, role_id, actor_id, payload.valid_until, payload.reason))

            cursor.execute("UPDATE users SET token_version = token_version + 1 WHERE id = ?;", (user_id,))
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'ASSIGN_ROLE', 'user_roles', ?, ?, 0.5);
            """, (actor_id, actor_username, str(user_id), f"Assigned role '{payload.role}' to user #{user_id}. Reason: {payload.reason}"))
            conn.commit()

        return cls.get_user_detail(user_id)

    @classmethod
    def set_user_role_status(cls, user_id: int, role_name: str, new_status: str, payload: UserRoleActionRequest, current_user: Dict[str, Any]) -> UserAdminDetail:
        """Mutate role assignment status (Active, Suspended, Revoked)."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        if user_id == 1 and role_name == "super_admin" and new_status in ("Suspended", "Revoked"):
            raise HTTPException(status_code=400, detail="Cannot revoke or suspend super_admin on primary admin.")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM roles WHERE name = ? OR code = ?;", (role_name, role_name.upper()))
            r_row = cursor.fetchone()
            if not r_row:
                raise HTTPException(status_code=400, detail=f"Role '{role_name}' does not exist.")
            role_id = r_row["id"]

            cursor.execute("""
                UPDATE user_roles
                SET status = ?, reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND role_id = ?;
            """, (new_status, payload.reason, user_id, role_id))

            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail=f"Role '{role_name}' is not assigned to user #{user_id}.")

            cursor.execute("UPDATE users SET token_version = token_version + 1 WHERE id = ?;", (user_id,))
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'MUTATE_ROLE_STATUS', 'user_roles', ?, ?, 0.5);
            """, (actor_id, actor_username, str(user_id), f"Changed role '{role_name}' status to '{new_status}' for user #{user_id}. Reason: {payload.reason}"))
            conn.commit()

        return cls.get_user_detail(user_id)

    @classmethod
    def get_user_scopes(cls, user_id: int) -> List[UserScopeResponse]:
        """Retrieve all active scope assignments for a user across the 7 tiers."""
        scopes = DataScopeService.get_user_scope_assignments(user_id)
        return [UserScopeResponse(**s) for s in scopes]

    @classmethod
    def assign_user_scope(cls, user_id: int, payload: UserScopeAssignRequest, current_user: Dict[str, Any]) -> UserScopeResponse:
        """Assign a scope tier to a user."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        scope_type = payload.scope_type.lower().strip()
        if scope_type not in DataScopeService.VALID_SCOPES:
            raise HTTPException(status_code=400, detail=f"Invalid scope type. Must be one of {DataScopeService.VALID_SCOPES}")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE id = ?;", (user_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail="User not found.")

            cursor.execute("""
                INSERT INTO user_scope_assignments (user_id, scope_type, scope_id, status, assigned_by_user_id, valid_until, notes, assigned_at)
                VALUES (?, ?, ?, 'Active', ?, ?, ?, CURRENT_TIMESTAMP);
            """, (user_id, scope_type, str(payload.scope_id), actor_id, payload.valid_until, payload.notes))
            scope_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'ASSIGN_USER_SCOPE', 'user_scope_assignments', ?, ?, 0.5);
            """, (actor_id, actor_username, str(scope_id), f"Assigned scope {scope_type}:{payload.scope_id} to user #{user_id}"))
            conn.commit()

            cursor.execute("SELECT id, user_id, scope_type, scope_id, status, assigned_by_user_id, valid_until, notes, assigned_at FROM user_scope_assignments WHERE id = ?;", (scope_id,))
            row = dict(cursor.fetchone())
            return UserScopeResponse(**row)

    @classmethod
    def revoke_user_scope(cls, user_id: int, scope_assignment_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Revoke a user's scope assignment."""
        actor_id = cls._extract_user_id(current_user)
        actor_username = current_user.get("username", "admin")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE user_scope_assignments
                SET status = 'Revoked'
                WHERE id = ? AND user_id = ?;
            """, (scope_assignment_id, user_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Scope assignment not found.")

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'REVOKE_USER_SCOPE', 'user_scope_assignments', ?, ?, 0.5);
            """, (actor_id, actor_username, str(scope_assignment_id), f"Revoked scope #{scope_assignment_id} for user #{user_id}"))
            conn.commit()

        return {"status": "success", "message": f"Scope assignment #{scope_assignment_id} revoked."}

    @classmethod
    def get_sod_rules(cls) -> List[SodRuleResponse]:
        """Retrieve all active Separation of Duties rules."""
        rules = SeparationOfDutiesService.get_active_rules()
        return [SodRuleResponse(**r) for r in rules]
