"""Advanced RBAC, PAM, Delegation, and Authorization REST API Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Security Defects & Sub-10ms Authorization Checks
"""

import sqlite3
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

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
    ModulePermissionsGroup,
    RoleMatrixItem,
    RoleCompareRequest,
    RoleCompareResponse,
    UserPermissionsDetailResponse
)
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_roles,
    require_permissions,
    require_any_permission
)
from backend.app.services.rbac_service import RbacService
from backend.app.services.sod_service import SeparationOfDutiesService

rbac_router = APIRouter(prefix="/api/v1/rbac", tags=["Enterprise RBAC & PAM"])


# =========================================================================
# 1. PERMISSION CATALOG & 32-ROLE MATRIX
# =========================================================================

@rbac_router.get("/permissions/catalog", response_model=List[ModulePermissionsGroup])
def get_permissions_catalog(
    module: Optional[str] = Query(None, description="Filter by functional module"),
    sensitivity: Optional[str] = Query(None, description="Filter by sensitivity classification"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve full catalog of granular permissions grouped by module."""
    return RbacService.get_permissions_catalog(module=module, sensitivity=sensitivity)


@rbac_router.get("/matrix", response_model=List[RoleMatrixItem])
def get_32_role_matrix(
    current_user: Dict[str, Any] = Depends(require_any_permission("roles:read", "rbac:matrix_read", "rbac.matrix.read", "admin:access"))
):
    """Retrieve complete 32-role permission matrix detailing permissions assigned to each stakeholder role."""
    return RbacService.get_32_role_matrix()


@rbac_router.post("/roles/compare", response_model=RoleCompareResponse)
def compare_roles(
    payload: RoleCompareRequest,
    current_user: Dict[str, Any] = Depends(require_any_permission("roles:read", "rbac:matrix_read", "admin:access"))
):
    """Compare permissions between 2 to 5 roles to detect gaps and privilege overlaps."""
    conn = get_db_connection()
    try:
        return RbacService.compare_roles(conn, payload.role_names)
    finally:
        conn.close()


@rbac_router.get("/users/{user_id}/permissions", response_model=UserPermissionsDetailResponse)
def get_user_permissions(
    user_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Resolve full effective authorization profile for a user including active role, delegations, and temporary grants."""
    # User can view own permissions, or super_admin / institutional_admin / hostel_admin can view any
    actor_id = current_user["id"]
    actor_role = current_user.get("active_role", "")
    if actor_id != user_id and actor_role not in ("super_admin", "institutional_admin", "hostel_admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied. You can only view your own permissions.")

    conn = get_db_connection()
    try:
        return RbacService.get_user_permissions_overview(conn, user_id)
    finally:
        conn.close()


# =========================================================================
# 2. DELEGATIONS MANAGEMENT
# =========================================================================

@rbac_router.post("/delegations", response_model=DelegationResponse, status_code=status.HTTP_201_CREATED)
def create_delegation(
    payload: DelegationCreateRequest,
    current_user: Dict[str, Any] = Depends(require_any_permission("delegation:create", "delegation.role.create", "roles:manage", "admin:access"))
):
    """Create a temporary authority delegation. Enforces that delegator possesses the authority being delegated."""
    conn = get_db_connection()
    try:
        return RbacService.create_delegation(conn, payload, current_user["id"])
    finally:
        conn.close()


@rbac_router.get("/delegations", response_model=DelegationListResponse)
def list_delegations(
    user_id: Optional[int] = Query(None, description="Filter by delegator or delegatee user ID"),
    status: Optional[str] = Query(None, description="Filter by status (Active, Revoked, Expired)"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List active and historical delegations."""
    conn = get_db_connection()
    try:
        # If not admin, restrict to own delegations
        actor_role = current_user.get("active_role", "")
        filter_user_id = user_id
        if actor_role not in ("super_admin", "institutional_admin", "hostel_admin"):
            filter_user_id = current_user["id"]

        return RbacService.list_delegations(conn, user_id=filter_user_id, status_filter=status)
    finally:
        conn.close()


@rbac_router.post("/delegations/{delegation_id}/revoke", response_model=DelegationResponse)
def revoke_delegation(
    delegation_id: int,
    current_user: Dict[str, Any] = Depends(require_any_permission("delegation:create", "delegation:revoke", "delegation.role.revoke", "roles:manage", "admin:access"))
):
    """Revoke an active delegation immediately."""
    conn = get_db_connection()
    try:
        return RbacService.revoke_delegation(conn, delegation_id, current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 3. TEMPORARY ACCESS GRANTS
# =========================================================================

@rbac_router.post("/temporary-access", response_model=TemporaryAccessResponse, status_code=status.HTTP_201_CREATED)
def grant_temporary_access(
    payload: TemporaryAccessCreateRequest,
    current_user: Dict[str, Any] = Depends(require_any_permission("temporary_access:grant", "access.temporary.grant", "roles:manage", "admin:access"))
):
    """Grant time-bound granular access privilege to a user."""
    conn = get_db_connection()
    try:
        return RbacService.grant_temporary_access(conn, payload, current_user["id"])
    finally:
        conn.close()


@rbac_router.get("/temporary-access", response_model=TemporaryAccessListResponse)
def list_temporary_access(
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List active and historical temporary access grants."""
    conn = get_db_connection()
    try:
        actor_role = current_user.get("active_role", "")
        filter_user_id = user_id
        if actor_role not in ("super_admin", "institutional_admin", "hostel_admin"):
            filter_user_id = current_user["id"]

        return RbacService.list_temporary_access(conn, user_id=filter_user_id)
    finally:
        conn.close()


@rbac_router.post("/temporary-access/{grant_id}/revoke", response_model=TemporaryAccessResponse)
def revoke_temporary_access(
    grant_id: int,
    current_user: Dict[str, Any] = Depends(require_any_permission("temporary_access:revoke", "access.temporary.revoke", "roles:manage", "admin:access"))
):
    """Revoke a temporary access grant immediately."""
    conn = get_db_connection()
    try:
        return RbacService.revoke_temporary_access(conn, grant_id, current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 4. PRIVILEGED ACCESS MANAGEMENT (PAM) & BREAK-GLASS
# =========================================================================

@rbac_router.post("/pam/break-glass", response_model=BreakGlassResponse)
def execute_break_glass(
    payload: BreakGlassRequest,
    request: Request,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "institutional_admin", "it_admin"))
):
    """Emergency break-glass administrative access request. Requires mandatory justification and full audit logging."""
    conn = get_db_connection()
    try:
        client_ip = request.client.host if request.client else "127.0.0.1"
        return RbacService.execute_break_glass(conn, payload, current_user, ip_address=client_ip)
    finally:
        conn.close()


@rbac_router.get("/pam/logs", response_model=PrivilegedAccessListResponse)
def list_privileged_logs(
    is_break_glass: Optional[bool] = Query(None, description="Filter for break-glass events only"),
    limit: int = Query(50, ge=1, le=500),
    current_user: Dict[str, Any] = Depends(require_any_permission("pam:logs_read", "pam.logs.read", "audit:read", "admin:access"))
):
    """List privileged access and break-glass event logs."""
    conn = get_db_connection()
    try:
        return RbacService.list_privileged_logs(conn, is_break_glass=is_break_glass, limit=limit)
    finally:
        conn.close()


# =========================================================================
# 5. AUTHORIZATION SECURITY AUDIT LOGS
# =========================================================================

@rbac_router.get("/audit-logs", response_model=AuthorizationAuditListResponse)
def list_authorization_audit_logs(
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    outcome: Optional[str] = Query(None, description="Filter by outcome (ALLOW, DENY)"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_any_permission("rbac:audit_read", "rbac.audit.read", "audit:read", "admin:access"))
):
    """Query authorization security decisions, access denials, and sensitive record views."""
    conn = get_db_connection()
    try:
        return RbacService.list_authorization_audit_logs(
            conn, event_type=event_type, outcome=outcome, user_id=user_id, limit=limit, offset=offset
        )
    finally:
        conn.close()


# =========================================================================
# 6. SEPARATION OF DUTIES (SOD) RULES
# =========================================================================

@rbac_router.get("/sod/rules")
def get_sod_rules(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve active Separation of Duties (SoD) & Maker-Checker rules."""
    return SeparationOfDutiesService.get_active_rules()
