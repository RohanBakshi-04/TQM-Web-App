"""System Administration Data Transfer Objects (DTOs).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (< 10ms SLA)
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


# ==================== SYSTEM SETTINGS DTOs ====================

class SystemSettingItem(BaseModel):
    setting_key: str = Field(..., min_length=2, max_length=100)
    setting_value: str = Field(..., max_length=1000)
    category: str = Field("general", max_length=50)
    description: Optional[str] = Field("", max_length=255)
    is_encrypted: bool = False
    updated_at: Optional[str] = None


class SystemSettingsBulkUpdate(BaseModel):
    settings: Dict[str, str] = Field(..., description="Key-value mapping of settings to update")
    reason: Optional[str] = Field("Administrative update", max_length=255)


class SystemSettingHistoryResponse(BaseModel):
    id: int
    setting_key: str
    old_value: Optional[str] = None
    new_value: str
    changed_by: Optional[int] = None
    changed_by_name: Optional[str] = None
    reason: Optional[str] = ""
    created_at: str


# ==================== USER ADMINISTRATION DTOs ====================

class UserAdminSummary(BaseModel):
    id: int
    username: str
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = ""
    is_active: bool
    account_status: Optional[str] = "Active"
    token_version: Optional[int] = 1
    roles: List[str] = Field(default_factory=list)
    linked_student_id: Optional[int] = None
    linked_hostel_id: Optional[int] = None
    failed_login_attempts: int = 0
    locked_until: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None


class UserAdminDetail(UserAdminSummary):
    recent_logins: List[Dict[str, Any]] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)


class UserAdminListResponse(BaseModel):
    items: List[UserAdminSummary]
    total: int
    page: int
    page_size: int


class UserStatusUpdate(BaseModel):
    is_active: Optional[bool] = None
    account_status: Optional[str] = Field(None, description="Active, Suspended, Deactivated, Locked, Pending, Archived")
    reason: Optional[str] = Field("Administrative status toggle", max_length=255)

    @field_validator("account_status")
    def validate_account_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            allowed = {"Active", "Pending", "Suspended", "Deactivated", "Locked", "Archived"}
            if v not in allowed:
                raise ValueError(f"account_status must be one of {sorted(list(allowed))}")
        return v


class UserRolesUpdate(BaseModel):
    roles: List[str] = Field(..., min_items=1, description="List of role names to assign")
    reason: Optional[str] = Field("Role reassignment", max_length=255)


class UserPasswordResetAdmin(BaseModel):
    temporary_password: Optional[str] = Field(None, min_length=8, max_length=100)
    require_change_on_next_login: bool = True
    reason: Optional[str] = Field("Administrative password reset", max_length=255)


class UserRoleAssignRequest(BaseModel):
    role: str = Field(..., description="Role name or code to assign")
    valid_until: Optional[str] = Field(None, description="ISO timestamp for role expiration")
    reason: Optional[str] = Field("Role assignment", max_length=255)


class UserRoleActionRequest(BaseModel):
    reason: Optional[str] = Field("Role status mutation", max_length=255)


class UserScopeAssignRequest(BaseModel):
    scope_type: str = Field(..., description="institution, campus, hostel, block, floor, department, record, gate, financial, global")
    scope_id: str = Field(..., description="Target identifier within the scope type")
    valid_until: Optional[str] = Field(None, description="Optional ISO timestamp expiration")
    notes: Optional[str] = Field(None, max_length=255)

    @field_validator("scope_type")
    def validate_scope_type(cls, v: str) -> str:
        allowed = {"institution", "campus", "hostel", "block", "floor", "department", "record", "gate", "financial", "global"}
        val = v.lower().strip()
        if val not in allowed:
            raise ValueError(f"scope_type must be one of {sorted(list(allowed))}")
        return val


class UserScopeResponse(BaseModel):
    id: int
    user_id: int
    scope_type: str
    scope_id: str
    status: str = "Active"
    assigned_by_user_id: Optional[int] = None
    valid_until: Optional[str] = None
    notes: Optional[str] = None
    assigned_at: Optional[str] = None


class SodRuleResponse(BaseModel):
    id: int
    rule_code: str
    rule_name: str
    description: str
    module: str
    conflicting_action_a: str
    conflicting_action_b: str
    enforcement_level: str
    is_active: bool = True


# ==================== ROLES & PERMISSIONS DTOs ====================

class PermissionResponse(BaseModel):
    id: int
    name: str
    code: Optional[str] = None
    display_name: Optional[str] = None
    module: str
    description: Optional[str] = ""
    action: Optional[str] = "view"
    sensitivity: Optional[str] = "Internal"
    is_active: Optional[bool] = True
    created_at: Optional[str] = None


class RoleDetailResponse(BaseModel):
    id: int
    name: str
    code: Optional[str] = None
    stakeholder_category: Optional[str] = None
    description: Optional[str] = ""
    is_system: bool
    is_system_role: bool = True
    user_count: int = 0
    permissions: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None


class RoleCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=50, description="Internal unique role identifier, e.g. floor_manager")
    code: str = Field(..., min_length=2, max_length=50, description="Canonical uppercase code, e.g. FLOOR_MANAGER")
    description: Optional[str] = Field("", max_length=255)
    stakeholder_category: Optional[str] = Field("Operational / Student Life", max_length=100)
    permissions: List[str] = Field(default_factory=list, description="Initial list of assigned permissions")


class RoleUpdateRequest(BaseModel):
    description: Optional[str] = Field(None, max_length=255)
    stakeholder_category: Optional[str] = Field(None, max_length=100)
    permissions: Optional[List[str]] = None


class RolePermissionsUpdate(BaseModel):
    permission_names: List[str] = Field(..., description="Complete list of permission names to assign to role")
    reason: Optional[str] = Field("Role permissions reconfiguration", max_length=255)


# ==================== AUDIT LOGS DTOs ====================

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    username: str
    action: str
    entity_name: str
    entity_id: Optional[str] = ""
    details: str
    ip_address: Optional[str] = ""
    latency_ms: Optional[float] = 0.0
    created_at: str


class AuditLogListResponse(BaseModel):
    items: List[AuditLogResponse]
    total: int
    page: int
    page_size: int
