"""FastAPI Authentication & RBAC Authorization Dependencies.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time
"""

import sqlite3
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from backend.app.database.connection import get_db_connection
from backend.app.services.auth_service import AuthService
from backend.app.services.rbac_data import (
    ROLE_METADATA,
    ROLE_ALIASES,
    normalize_role_name,
    get_equivalent_permission
)
from backend.app.services.security import decode_access_token
from backend.app.services.cache_service import cache_service

security = HTTPBearer(auto_error=False)


_ROLE_META_CACHE: Dict[str, Tuple[str, str]] = {}
_ROLE_PERM_CACHE: Dict[str, Set[str]] = {}
_ROLE_ID_NAME_CACHE: Dict[int, str] = {}
_USER_CACHE_LOCK = threading.RLock()
_USER_PROFILE_CACHE: Dict[Tuple[int, Optional[str], int], Tuple[float, Dict[str, Any]]] = {}


def invalidate_user_auth_cache(user_id: Optional[int] = None):
    """Evict cached user profile records upon password change, role update, or logout."""
    with _USER_CACHE_LOCK:
        if user_id is None:
            _USER_PROFILE_CACHE.clear()
        else:
            keys_to_del = [k for k in _USER_PROFILE_CACHE if k[0] == user_id]
            for k in keys_to_del:
                _USER_PROFILE_CACHE.pop(k, None)


def invalidate_role_cache():
    """Clear in-memory role metadata and permission cache."""
    _ROLE_META_CACHE.clear()
    _ROLE_PERM_CACHE.clear()
    _ROLE_ID_NAME_CACHE.clear()
    invalidate_user_auth_cache()


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Dict[str, Any]:
    """Retrieve and validate the authenticated user from Bearer token."""
    token = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    elif "access_token" in request.cookies:
        token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_access_token(token)
    if not payload or "user_id" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user_id = payload["user_id"]
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, username, email, first_name, last_name, phone, is_active,
                   account_status, token_version,
                   linked_student_id, linked_hostel_id, staff_id, gender
            FROM users
            WHERE id = ?;
        """, (user_id,))
        user_row = cursor.fetchone()

        if not user_row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found.")

        # Account lifecycle checks
        acc_status = user_row["account_status"] if "account_status" in user_row.keys() and user_row["account_status"] else ("Active" if user_row["is_active"] else "Deactivated")
        if acc_status == "Suspended":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is suspended.")
        if acc_status in ("Deactivated", "Archived") or not user_row["is_active"]:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account inactive or not found.")
        if acc_status == "Locked":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is temporarily locked.")
        if acc_status == "Pending":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account registration is pending approval.")

        # Session revocation (token_version validation: exact equality required)
        user_tok_ver = user_row["token_version"] if "token_version" in user_row.keys() and user_row["token_version"] is not None else 1
        payload_tok_ver = payload.get("token_version")
        try:
            if payload_tok_ver is None or int(payload_tok_ver) != int(user_tok_ver):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication session has been revoked. Please log in again."
                )
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication session has been revoked. Please log in again."
            )

        # Q05 Fast-Path RBAC Profile Cache (sub-millisecond retrieval on verified tokens)
        active_role_claim = payload.get("active_role")
        now_ts = time.time()
        cache_key = (user_id, active_role_claim, int(user_tok_ver))

        with _USER_CACHE_LOCK:
            cached_entry = _USER_PROFILE_CACHE.get(cache_key)
            if cached_entry is not None:
                cached_time, cached_dict = cached_entry
                if (now_ts - cached_time) < 60.0:  # 60s TTL
                    return dict(cached_dict)

        roles = AuthService.get_user_roles(conn, user_id)

        # Incorporate active delegations
        now_dt_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        try:
            cursor.execute("""
                SELECT r.name
                FROM user_delegations d
                JOIN roles r ON d.role_id = r.id
                WHERE d.delegatee_user_id = ? AND d.status = 'Active' AND d.start_date <= ? AND d.end_date >= ?;
            """, (user_id, now_dt_str, now_dt_str))
            for del_row in cursor.fetchall():
                if del_row[0] and del_row[0] not in roles:
                    roles.append(del_row[0])
        except sqlite3.OperationalError:
            pass

        # Incorporate temporary access grants
        temp_granted_perms = set()
        try:
            cursor.execute("""
                SELECT r.name, p.name
                FROM temporary_access_grants g
                LEFT JOIN roles r ON g.role_id = r.id
                LEFT JOIN permissions p ON g.permission_id = p.id
                WHERE g.user_id = ? AND g.status = 'Active' AND g.start_time <= ? AND g.end_time >= ?;
            """, (user_id, now_dt_str, now_dt_str))
            for tg_row in cursor.fetchall():
                if tg_row[0] and tg_row[0] not in roles:
                    roles.append(tg_row[0])
                if tg_row[1]:
                    temp_granted_perms.add(tg_row[1])
        except sqlite3.OperationalError:
            pass

        # Resolve active_role from token payload or default to primary assigned role
        active_role = payload.get("active_role")
        if active_role:
            norm_active = normalize_role_name(active_role)
            assigned_norms = [normalize_role_name(r) for r in roles]
            if active_role not in roles and norm_active not in assigned_norms:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Forbidden: Claimed active role '{active_role}' is not assigned to this user."
                )
            active_role = norm_active if norm_active in roles else active_role
        else:
            active_role = roles[0] if roles else "student"

        # Resolve role metadata (code, category)
        if active_role in _ROLE_META_CACHE:
            role_code, role_cat = _ROLE_META_CACHE[active_role]
        else:
            cursor.execute("SELECT code, stakeholder_category FROM roles WHERE name = ?;", (active_role,))
            role_meta_row = cursor.fetchone()
            role_code = (role_meta_row["code"] if (role_meta_row and role_meta_row["code"])
                         else ROLE_METADATA.get(active_role, {}).get("code", active_role.upper()))
            role_cat = (role_meta_row["stakeholder_category"] if (role_meta_row and role_meta_row["stakeholder_category"])
                        else ROLE_METADATA.get(active_role, {}).get("category", "Operational / Student Life"))
            _ROLE_META_CACHE[active_role] = (role_code, role_cat)

        # Resolve permissions granted strictly by the ACTIVE role
        if active_role in _ROLE_PERM_CACHE:
            permissions = set(_ROLE_PERM_CACHE[active_role])
        else:
            cursor.execute("""
                SELECT DISTINCT p.name
                FROM permissions p
                JOIN role_permissions rp ON p.id = rp.permission_id
                JOIN roles r ON rp.role_id = r.id
                WHERE r.name = ?;
            """, (active_role,))
            permissions = {row[0] for row in cursor.fetchall()}
            _ROLE_PERM_CACHE[active_role] = permissions

        if temp_granted_perms:
            permissions = set(permissions)
            permissions.update(temp_granted_perms)

        # Resolve student_id if linked to a student profile
        resolved_student_id = None
        if user_row["linked_student_id"]:
            cursor.execute("SELECT student_id FROM students WHERE id = ?;", (user_row["linked_student_id"],))
            st_row = cursor.fetchone()
            if st_row:
                resolved_student_id = st_row["student_id"] if isinstance(st_row, dict) or hasattr(st_row, 'keys') else st_row[0]

        # Resolve staff_id for any staff role
        staff_roles = {
            'super_admin', 'hostel_admin', 'warden', 'assistant_warden',
            'hostel_clerk', 'accountant', 'mess_manager', 'maintenance_staff',
            'security_supervisor', 'security_guard', 'admission_officer',
            'it_admin', 'auditor'
        }
        staff_id_val = user_row["staff_id"]
        if not staff_id_val and any(r in roles for r in staff_roles):
            staff_id_val = f"STF-{user_row['id']:04d}"

        # Resolve linked hostel info if applicable
        hostel_name = None
        hostel_code = None
        hostel_type = None
        linked_hid = user_row["linked_hostel_id"]
        if not linked_hid and any(r in roles for r in ('warden', 'assistant_warden', 'hostel_clerk', 'security_supervisor')):
            cursor.execute("SELECT id FROM hostels WHERE warden_id = ? LIMIT 1;", (user_row["id"],))
            hw = cursor.fetchone()
            if hw:
                linked_hid = hw["id"] if isinstance(hw, dict) or hasattr(hw, 'keys') else hw[0]

        if linked_hid:
            cursor.execute("SELECT name, code, hostel_type FROM hostels WHERE id = ?;", (linked_hid,))
            h_info = cursor.fetchone()
            if h_info:
                hostel_name = h_info["name"] if isinstance(h_info, dict) or hasattr(h_info, 'keys') else h_info[0]
                hostel_code = h_info["code"] if isinstance(h_info, dict) or hasattr(h_info, 'keys') else h_info[1]
                hostel_type = h_info["hostel_type"] if isinstance(h_info, dict) or hasattr(h_info, 'keys') else h_info[2]

        # Resolve explicit data scope assignments
        user_scopes = []
        try:
            cursor.execute("SELECT scope_type, scope_id FROM user_scope_assignments WHERE user_id = ?;", (user_id,))
            user_scopes = [{"type": r[0], "id": r[1]} for r in cursor.fetchall()]
        except sqlite3.OperationalError:
            pass

        res_dict = {
            "id": user_row["id"],
            "user_id": user_row["id"],
            "username": user_row["username"],
            "email": user_row["email"],
            "first_name": user_row["first_name"],
            "last_name": user_row["last_name"],
            "phone": user_row["phone"],
            "gender": user_row["gender"] if "gender" in user_row.keys() else "Male",
            "roles": roles,
            "role": active_role,
            "active_role": active_role,
            "role_code": role_code,
            "stakeholder_category": role_cat,
            "can_switch_roles": len(roles) > 1,
            "permissions": list(permissions),
            "linked_student_id": user_row["linked_student_id"],
            "linked_hostel_id": linked_hid,
            "hostel_id": linked_hid,
            "hostel_name": hostel_name,
            "hostel_code": hostel_code,
            "hostel_type": hostel_type,
            "staff_id": staff_id_val,
            "student_id": resolved_student_id,
            "account_status": acc_status,
            "token_version": user_tok_ver,
            "user_scopes": user_scopes
        }

        with _USER_CACHE_LOCK:
            if len(_USER_PROFILE_CACHE) >= 5000:
                _USER_PROFILE_CACHE.pop(next(iter(_USER_PROFILE_CACHE)), None)
            _USER_PROFILE_CACHE[cache_key] = (now_ts, dict(res_dict))

        return res_dict
    finally:
        conn.close()


def get_parent_authorized_ward_ids(conn: sqlite3.Connection, current_user: Dict[str, Any]) -> List[int]:
    """Return all authorized student IDs linked to a parent/guardian user.

    Authoritative source: parent_student_links table where parent_user_id = ? AND status = 'Active'.
    Strictly eliminates implicit access through unverified email/phone matching or user-submitted fields.
    """
    ward_ids = set()
    user_id = current_user.get("id") or current_user.get("user_id")
    if not user_id:
        return []

    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT student_id
            FROM parent_student_links
            WHERE parent_user_id = ? AND status = 'Active';
        """, (user_id,))
        for r in cursor.fetchall():
            if r[0]:
                ward_ids.add(int(r[0]))
    except sqlite3.OperationalError:
        pass

    return sorted(list(ward_ids))


def _resolve_role_id_to_name(role_id: int) -> Optional[str]:
    """Resolve an integer roles.id to its canonical role name cleanly."""
    if not _ROLE_ID_NAME_CACHE:
        conn = get_db_connection()
        try:
            for r in conn.execute("SELECT id, name FROM roles;").fetchall():
                _ROLE_ID_NAME_CACHE[int(r["id"])] = r["name"]
        except sqlite3.OperationalError:
            pass
        finally:
            conn.close()
    return _ROLE_ID_NAME_CACHE.get(role_id)


def require_roles(*allowed_roles):
    """Enforce that authenticated user's ACTIVE ROLE matches at least one of the specified roles.

    Accepts role names ('hostel_admin', 'warden'), integer role IDs (1, 2, 22, 44),
    canonical codes ('HOSTEL_DIRECTOR', 'CHIEF_WARDEN'), or aliases ('hostel_director', 'sec_supervisor').
    """
    raw_allowed = set()
    for r in allowed_roles:
        if isinstance(r, (list, tuple, set)):
            raw_allowed.update(r)
        else:
            raw_allowed.add(r)

    def _build_accepted_roles() -> Tuple[Set[str], List[str]]:
        accepted = set()
        labels = []
        for r in raw_allowed:
            if isinstance(r, int) or (isinstance(r, str) and r.strip().isdigit()):
                rid = int(str(r).strip())
                resolved = _resolve_role_id_to_name(rid)
                cleaned = resolved if resolved else str(rid)
            else:
                cleaned = str(r).strip()
            labels.append(cleaned)
            accepted.add(cleaned)
            accepted.add(cleaned.lower())
            norm = normalize_role_name(cleaned)
            accepted.add(norm)
            meta = ROLE_METADATA.get(norm, {})
            if meta.get("code"):
                accepted.add(meta["code"])
        return accepted, sorted(set(labels))

    async def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        active_role = (current_user.get("active_role") or current_user.get("role") or "").strip()
        norm_active = normalize_role_name(active_role)
        role_code = current_user.get("role_code") or norm_active.upper()

        # Super admin permission bypass applies ONLY when active_role is super_admin
        if norm_active == "super_admin" or role_code == "SUPER_ADMIN":
            return current_user

        accepted_roles, allowed_labels = _build_accepted_roles()
        if active_role in accepted_roles or norm_active in accepted_roles or role_code in accepted_roles:
            return current_user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Required role(s): {', '.join(allowed_labels)}. Your active role: '{active_role}'."
        )
    return role_checker


def require_any_permission(*required_permissions):
    """Enforce that authenticated user possesses AT LEAST ONE of the specified permissions via their ACTIVE ROLE.

    Supports both standardized module.resource.action and legacy module:action formats.
    """
    raw_perms = set()
    for p in required_permissions:
        if isinstance(p, (list, tuple, set)):
            raw_perms.update(p)
        else:
            raw_perms.add(p)

    async def permission_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        active_role = (current_user.get("active_role") or current_user.get("role") or "").strip()
        norm_active = normalize_role_name(active_role)
        role_code = current_user.get("role_code") or norm_active.upper()

        if norm_active == "super_admin" or role_code == "SUPER_ADMIN":
            return current_user

        user_perms = set(current_user.get("permissions", []))
        for p in raw_perms:
            equiv = get_equivalent_permission(p)
            if p in user_perms or equiv in user_perms:
                return current_user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Missing one of required permission(s): {', '.join(sorted(raw_perms))} for active role '{active_role}'."
        )
    return permission_checker


def require_permissions(*required_permissions):
    """Enforce that authenticated user possesses all specified permissions via their ACTIVE ROLE.

    Supports both standardized module.resource.action and legacy module:action formats.
    """
    raw_perms = set()
    for p in required_permissions:
        if isinstance(p, (list, tuple, set)):
            raw_perms.update(p)
        else:
            raw_perms.add(p)

    async def permission_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        active_role = (current_user.get("active_role") or current_user.get("role") or "").strip()
        norm_active = normalize_role_name(active_role)
        role_code = current_user.get("role_code") or norm_active.upper()

        if norm_active == "super_admin" or role_code == "SUPER_ADMIN":
            return current_user

        user_perms = set(current_user.get("permissions", []))
        missing = set()
        for p in raw_perms:
            equiv = get_equivalent_permission(p)
            if p not in user_perms and equiv not in user_perms:
                missing.add(p)

        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Missing permission(s): {', '.join(sorted(missing))} for active role '{active_role}'."
            )
        return current_user
    return permission_checker


def require_sensitive_access(classification: str):
    """Enforce that authenticated user possesses explicit permission to access sensitive data classification.

    Classifications:
    - 'medical': student medical records, clinic logs
    - 'grievance': confidential witness testimonies, anti-ragging complaints
    - 'finance': raw ledger adjustments, confidential refunds
    """
    perm_mapping = {
        "medical": "sensitive:medical_read",
        "grievance": "sensitive:grievance_read",
        "finance": "sensitive:finance_audit"
    }
    required_perm = perm_mapping.get(classification.lower(), f"sensitive:{classification.lower()}_read")

    async def sensitive_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        active_role = (current_user.get("active_role") or current_user.get("role") or "").strip()
        norm_active = normalize_role_name(active_role)
        role_code = current_user.get("role_code") or norm_active.upper()

        if norm_active == "super_admin" or role_code == "SUPER_ADMIN":
            return current_user

        user_perms = set(current_user.get("permissions", []))
        equiv = get_equivalent_permission(required_perm)
        if required_perm in user_perms or equiv in user_perms:
            return current_user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied to sensitive {classification} records. Requires explicit '{required_perm}' permission for active role '{active_role}'."
        )
    return sensitive_checker


def verify_student_isolation(student_id: Union[str, int], current_user: Dict[str, Any]) -> None:
    """Enforce strict student-level and guardian-level data isolation and hostel-scoped staff oversight.

    - Active role takes absolute precedence.
    - Super Admin and Hostel Director have campus-wide administrative oversight.
    - Students are isolated to their own records.
    - Parents/Guardians are isolated to their linked wards.
    - Wardens, Assistant Wardens, and Clerks must have an assigned hostel facility, the student
      must exist, and have an active room allocation in that facility.
    - IT Administrator is strictly restricted from private student personal records.
    - Accountants/Auditors must possess relevant read permissions.
    """
    s_val = str(student_id).strip()
    active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
    norm_active = normalize_role_name(active_role)
    user_roles = {r.strip().lower() for r in current_user.get("roles", []) if r}
    if active_role:
        user_roles.add(active_role)
    if norm_active:
        user_roles.add(norm_active)
    user_perms = {p.strip().lower() for p in current_user.get("permissions", []) if p}

    # 1. Super Admin, Hostel Director, Admission Officer, Institutional Admin: Campus-wide / Administrative oversight
    if norm_active in ("super_admin", "hostel_admin", "admission_officer", "institutional_admin"):
        return

    # 2. IT Administrator: Restricted from private student records
    if norm_active == "it_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Security Violation: IT Administrator accounts are restricted from accessing student personal records."
        )

    # 3. Student Role (takes precedence if active_role is student)
    if norm_active == "student":
        linked_s_id = current_user.get("linked_student_id")
        if linked_s_id is None and current_user.get("user_id"):
            conn = get_db_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user["user_id"],))
                st_row = cursor.fetchone()
                if st_row:
                    linked_s_id = st_row[0]
            finally:
                conn.close()
        user_student_id = current_user.get("student_id")
        is_match = False
        if linked_s_id is not None and str(linked_s_id) == s_val:
            is_match = True
        elif user_student_id and user_student_id.strip().upper() == s_val.upper():
            is_match = True

        if not is_match:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Security Violation: You are not authorized to access another student's private records."
            )
        return

    # 4. Parent / Guardian Role
    if norm_active in ("parent_guardian", "parent"):
        conn = get_db_connection()
        try:
            wards = get_parent_authorized_ward_ids(conn, current_user)
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM students WHERE id = ? OR student_id = ?;", (s_val, s_val))
            st_row = cursor.fetchone()
            target_id = st_row[0] if st_row else None

            if not target_id or target_id not in wards:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Security Violation: You are not authorized to view this student's records."
                )
            return
        finally:
            conn.close()

    # 5. Warden / Assistant Warden / Hostel Clerk Role
    if norm_active in ("warden", "assistant_warden", "hostel_clerk"):
        user_hid = current_user.get("linked_hostel_id") or current_user.get("hostel_id")
        if not user_hid:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access Denied: Staff member has no assigned hostel facility."
            )

        try:
            user_hid_int = int(user_hid)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access Denied: Staff member has an invalid assigned hostel facility."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM students WHERE id = ? OR student_id = ?;", (s_val, s_val))
            st = cursor.fetchone()
            if not st:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access Denied: Student record not found or inaccessible."
                )
            db_student_id = st[0]

            cursor.execute("""
                SELECT bld.hostel_id
                FROM room_allocations ra
                JOIN rooms rm ON rm.id = ra.room_id
                JOIN floors fl ON fl.id = rm.floor_id
                JOIN buildings bld ON bld.id = fl.building_id
                WHERE ra.student_id = ? AND ra.allocation_status = 'Active';
            """, (db_student_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access Denied: Student has no active room allocation in your assigned hostel."
                )

            if row[0] != user_hid_int:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access Denied: Student is allocated to hostel facility #{row[0]}, outside your assigned facility (#{user_hid_int})."
                )
            return
        finally:
            conn.close()

    # 6. Financial / Audit Roles
    if norm_active in ("accountant", "auditor", "cashier"):
        has_perm = bool(user_perms.intersection({
            "finance:read", "audit:read", "billing:read", "reports:read",
            "finance.invoice.read", "audit.log.read"
        }))
        if not has_perm:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access Denied: Active role '{active_role}' lacks required read permissions."
            )
        return

    # 7. Operational Staff Roles (Security, Maintenance, Mess)
    if norm_active in ("security_guard", "guard", "security_supervisor", "maintenance_staff", "mess_manager"):
        return

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")


def verify_infrastructure_scope(
    current_user: Dict[str, Any],
    institution_id: Optional[int] = None,
    campus_id: Optional[int] = None,
    hostel_id: Optional[int] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> None:
    """Enforce strict cross-scope infrastructure isolation across Institutions, Campuses, and Hostels.

    - super_admin has global administrative access across all institutions, campuses, and hostels.
    - institutional_admin has access strictly within their institution.
    - hostel_admin / warden / staff are isolated to their assigned campus or linked hostel.
    - Cross-institution or cross-campus mutations without scope authorization raise 403 Forbidden.
    """
    active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
    norm_active = normalize_role_name(active_role)
    role_code = current_user.get("role_code") or norm_active.upper()

    # 1. Super Admin has unrestricted global access
    if norm_active == "super_admin" or role_code == "SUPER_ADMIN":
        return

    user_scopes = current_user.get("user_scopes", [])
    scoped_campus_ids = {int(s["id"]) for s in user_scopes if s.get("type") == "campus" and s.get("id")}
    scoped_hostel_ids = {int(s["id"]) for s in user_scopes if s.get("type") == "hostel" and s.get("id")}
    linked_hid = current_user.get("linked_hostel_id") or current_user.get("hostel_id")
    if linked_hid:
        try:
            scoped_hostel_ids.add(int(linked_hid))
        except (ValueError, TypeError):
            pass

    # 2. Institutional Governance Check
    if institution_id is not None:
        if norm_active not in ("super_admin", "institutional_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Security Violation: You do not possess institutional governance authority."
            )

    # 3. Campus Scope Check
    if campus_id is not None:
        if norm_active == "institutional_admin":
            pass  # Institutional admin has authority across all campuses within institution
        elif scoped_campus_ids and int(campus_id) not in scoped_campus_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Security Violation: Campus ID {campus_id} is outside your assigned administrative scope."
            )

    # 4. Hostel Scope Check
    if hostel_id is not None:
        hid_int = int(hostel_id)
        if norm_active in ("hostel_admin", "warden", "assistant_warden", "hostel_clerk"):
            # Check direct hostel scope
            if scoped_hostel_ids and hid_int not in scoped_hostel_ids:
                # Also check if user has a campus scope that covers this hostel
                if scoped_campus_ids and conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT campus_id FROM hostels WHERE id = ?;", (hid_int,))
                    h_row = cursor.fetchone()
                    if h_row and h_row[0] in scoped_campus_ids:
                        return  # Covered by campus scope
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Security Violation: Hostel ID {hostel_id} is outside your assigned administrative scope."
                )


def verify_department_scope(
    current_user: Dict[str, Any],
    department_id: Optional[int] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> None:
    """Enforce strict cross-department data isolation and leadership boundaries.

    - super_admin and institutional_admin have institution-wide authority.
    - department heads, deputies and assigned staff can access within their own department.
    - users attempting to access or mutate an unassigned department raise 403 Forbidden.
    """
    active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
    norm_active = normalize_role_name(active_role)
    role_code = current_user.get("role_code") or norm_active.upper()

    if norm_active in ("super_admin", "institutional_admin") or role_code in ("SUPER_ADMIN", "INSTITUTIONAL_ADMIN"):
        return

    if department_id is None:
        return

    dept_id_int = int(department_id)
    user_id = current_user.get("user_id") or current_user.get("id")

    user_scopes = current_user.get("user_scopes", [])
    scoped_dept_ids = {int(s["id"]) for s in user_scopes if s.get("type") == "department" and s.get("id")}
    if dept_id_int in scoped_dept_ids:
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
            detail=f"Security Violation: Department ID {department_id} is outside your authorized operational scope."
        )
    finally:
        if should_close:
            conn.close()
