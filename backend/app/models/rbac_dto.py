"""Pydantic Data Transfer Objects for Advanced RBAC, PAM, Delegation, and Security Auditing.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Security Defects & Sub-10ms Authorization Checks
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# =========================================================================
# 1. DELEGATIONS DTOs
# =========================================================================

class DelegationCreateRequest(BaseModel):
    """Payload to delegate an active role or authority to another user."""
    delegatee_user_id: int = Field(..., description="Target user receiving delegated authority")
    role_id: Optional[int] = Field(None, description="Role ID being delegated")
    permissions: Optional[List[str]] = Field(default=None, description="Optional list of specific permission codes")
    scope_type: Optional[str] = Field("hostel", description="Scope boundary (campus, hostel, department, global)")
    scope_id: Optional[str] = Field(None, description="Target scope identifier")
    start_date: str = Field(..., description="Start timestamp (YYYY-MM-DD HH:MM:SS)")
    end_date: str = Field(..., description="Expiry timestamp (YYYY-MM-DD HH:MM:SS)")
    reason: str = Field(..., min_length=5, description="Business justification for delegation")


class DelegationResponse(BaseModel):
    id: int
    delegator_user_id: int
    delegator_name: Optional[str] = None
    delegatee_user_id: int
    delegatee_name: Optional[str] = None
    role_id: Optional[int] = None
    role_name: Optional[str] = None
    permissions_json: Optional[str] = None
    scope_type: Optional[str] = None
    scope_id: Optional[str] = None
    start_date: str
    end_date: str
    status: str
    reason: str
    approved_by_user_id: Optional[int] = None
    revoked_by_user_id: Optional[int] = None
    revoked_at: Optional[str] = None
    created_at: Optional[str] = None


class DelegationListResponse(BaseModel):
    total: int
    delegations: List[DelegationResponse]


# =========================================================================
# 2. TEMPORARY ACCESS GRANTS DTOs
# =========================================================================

class TemporaryAccessCreateRequest(BaseModel):
    """Payload to grant time-bound granular access privilege."""
    user_id: int = Field(..., description="Target user receiving temporary access")
    role_id: Optional[int] = Field(None, description="Optional temporary role ID")
    permission_id: Optional[int] = Field(None, description="Optional temporary permission ID")
    start_time: str = Field(..., description="Start timestamp (YYYY-MM-DD HH:MM:SS)")
    end_time: str = Field(..., description="Expiry timestamp (YYYY-MM-DD HH:MM:SS)")
    justification: str = Field(..., min_length=5, description="Auditable justification")


class TemporaryAccessResponse(BaseModel):
    id: int
    user_id: int
    username: Optional[str] = None
    role_id: Optional[int] = None
    role_name: Optional[str] = None
    permission_id: Optional[int] = None
    permission_name: Optional[str] = None
    start_time: str
    end_time: str
    status: str
    granted_by_user_id: int
    granted_by_name: Optional[str] = None
    justification: str
    created_at: Optional[str] = None


class TemporaryAccessListResponse(BaseModel):
    total: int
    grants: List[TemporaryAccessResponse]


# =========================================================================
# 3. PRIVILEGED ACCESS MANAGEMENT (PAM) & BREAK-GLASS DTOs
# =========================================================================

class BreakGlassRequest(BaseModel):
    """Emergency break-glass privileged access request."""
    action: str = Field(..., description="Critical emergency action to be performed")
    resource_type: str = Field(..., description="Target sensitive resource category")
    resource_id: Optional[str] = Field("ALL", description="Specific resource identifier")
    justification: str = Field(..., min_length=15, description="Comprehensive mandatory emergency justification")
    step_up_secret: Optional[str] = Field(None, description="MFA or second-factor confirmation code")


class BreakGlassResponse(BaseModel):
    status: str = "EMERGENCY_ACCESS_GRANTED"
    session_id: str
    user_id: int
    username: str
    timestamp: str
    audit_log_id: int
    warning: str = "All actions are recorded in immutable break-glass security logs."


class PrivilegedAccessLogResponse(BaseModel):
    id: int
    user_id: int
    username: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    is_break_glass: bool
    justification: str
    step_up_verified: bool
    ip_address: Optional[str] = None
    created_at: str


class PrivilegedAccessListResponse(BaseModel):
    total: int
    logs: List[PrivilegedAccessLogResponse]


# =========================================================================
# 4. AUTHORIZATION AUDIT LOGS DTOs
# =========================================================================

class AuthorizationAuditLogItem(BaseModel):
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    event_type: str
    requested_resource: str
    requested_action: str
    active_role: Optional[str] = None
    target_id: Optional[str] = None
    outcome: str
    reason: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: str


class AuthorizationAuditListResponse(BaseModel):
    total: int
    logs: List[AuthorizationAuditLogItem]


# =========================================================================
# 5. PERMISSION MATRIX, CATALOG & ROLE COMPARISON DTOs
# =========================================================================

class PermissionCatalogItem(BaseModel):
    id: int
    name: str
    code: str
    module: str
    description: str
    action: str
    sensitivity: str


class ModulePermissionsGroup(BaseModel):
    module: str
    total_permissions: int
    permissions: List[PermissionCatalogItem]


class RoleMatrixItem(BaseModel):
    role_id: int
    role_name: str
    role_code: str
    stakeholder_category: str
    description: str
    is_system_role: bool
    total_permissions: int
    permissions: List[str]


class RoleCompareRequest(BaseModel):
    role_names: List[str] = Field(..., min_length=2, max_length=5, description="Roles to compare side-by-side")


class RoleCompareResponse(BaseModel):
    roles_evaluated: List[str]
    common_permissions: List[str]
    unique_permissions_by_role: Dict[str, List[str]]
    comparison_summary: str


class UserPermissionsDetailResponse(BaseModel):
    user_id: int
    username: str
    primary_role: str
    all_assigned_roles: List[str]
    active_role: str
    effective_permissions: List[str]
    active_delegations: List[DelegationResponse]
    active_temporary_grants: List[TemporaryAccessResponse]
    assigned_scopes: List[Dict[str, Any]]
