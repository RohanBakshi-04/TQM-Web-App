"""Pydantic Data Transfer Objects for SA-03: Department Management.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time, Poka-Yoke Error Proofing, Zero-Defect Delivery
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# ==========================================
# Module A: Department Registry & CRUD
# ==========================================

class DepartmentCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50, description="Unique department code, e.g. EXEC_ADMIN")
    name: str = Field(..., min_length=2, max_length=150, description="Official department name")
    description: Optional[str] = Field("", max_length=500)
    category: Optional[str] = Field("Administration", max_length=100)
    parent_department_id: Optional[int] = Field(None, description="Optional parent department for multi-tier tree")
    institution_id: Optional[int] = Field(1, description="Associated institution ID")
    campus_id: Optional[int] = Field(None, description="Optional campus location ID")
    head_user_id: Optional[int] = Field(None, description="Current primary head user ID")
    deputy_head_user_id: Optional[int] = Field(None, description="Current deputy head user ID")
    admin_user_id: Optional[int] = Field(None, description="Current departmental admin user ID")
    contact_email: Optional[str] = Field("", max_length=120)
    contact_phone: Optional[str] = Field("", max_length=40)
    physical_location: Optional[str] = Field("", max_length=200)
    operating_hours: Optional[str] = Field("09:00 - 17:00", max_length=100)
    budget_code: Optional[str] = Field("", max_length=50)
    status: Optional[str] = Field("Active", pattern="^(Active|Inactive|Suspended|Under_Review|Archived)$")


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=500)
    category: Optional[str] = Field(None, max_length=100)
    parent_department_id: Optional[int] = None
    campus_id: Optional[int] = None
    head_user_id: Optional[int] = None
    deputy_head_user_id: Optional[int] = None
    admin_user_id: Optional[int] = None
    contact_email: Optional[str] = Field(None, max_length=120)
    contact_phone: Optional[str] = Field(None, max_length=40)
    physical_location: Optional[str] = Field(None, max_length=200)
    operating_hours: Optional[str] = Field(None, max_length=100)
    budget_code: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = Field(None, pattern="^(Active|Inactive|Suspended|Under_Review|Archived)$")


class DepartmentStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Active|Inactive|Suspended|Under_Review|Archived)$")
    reason: Optional[str] = Field("", max_length=300)


class DepartmentResponse(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str] = ""
    category: Optional[str] = "Administration"
    parent_department_id: Optional[int] = None
    parent_department_name: Optional[str] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = None
    campus_name: Optional[str] = None
    head_user_id: Optional[int] = None
    head_user_name: Optional[str] = None
    deputy_head_user_id: Optional[int] = None
    deputy_head_user_name: Optional[str] = None
    admin_user_id: Optional[int] = None
    admin_user_name: Optional[str] = None
    contact_email: Optional[str] = ""
    contact_phone: Optional[str] = ""
    physical_location: Optional[str] = ""
    operating_hours: Optional[str] = "09:00 - 17:00"
    budget_code: Optional[str] = ""
    status: str = "Active"
    is_active: int = 1
    staff_count: int = 0
    sub_departments_count: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class DepartmentDetailResponse(BaseModel):
    department: DepartmentResponse
    sub_departments: List[DepartmentResponse] = []
    leadership_history: List[DepartmentLeadershipRecord] = []
    responsibilities: List[DepartmentResponsibilityRecord] = []
    analytics: Optional[DepartmentAnalyticsResponse] = None


class DepartmentListResponse(BaseModel):
    items: List[DepartmentResponse]
    total: int
    active_count: int
    inactive_count: int
    under_review_count: int


# ==========================================
# Module B: Hierarchy & Tree Structure
# ==========================================

class DepartmentHierarchyNode(BaseModel):
    id: int
    code: str
    name: str
    category: Optional[str] = ""
    head_name: Optional[str] = None
    status: str = "Active"
    staff_count: int = 0
    children: List[DepartmentHierarchyNode] = []


# ==========================================
# Module C: Leadership & Succession Management
# ==========================================

class DepartmentLeadershipAssign(BaseModel):
    user_id: int
    role_type: str = Field("Head", pattern="^(Head|Deputy|Admin|Acting)$")
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    notes: Optional[str] = Field("", max_length=500)


class DepartmentLeadershipRecord(BaseModel):
    id: int
    department_id: int
    department_name: Optional[str] = None
    user_id: int
    user_name: Optional[str] = None
    role_type: str
    appointment_status: str
    start_date: str
    end_date: Optional[str] = None
    notes: Optional[str] = None
    appointed_by_user_id: Optional[int] = None
    appointed_by_name: Optional[str] = None
    created_at: Optional[str] = None


# ==========================================
# Module D: Staff Assignment & Rostering
# ==========================================

class DepartmentStaffAssign(BaseModel):
    user_id: int
    designation: Optional[str] = Field("Staff", max_length=100)
    assignment_type: Optional[str] = Field("Primary", pattern="^(Primary|Secondary|Temporary)$")
    reporting_manager_id: Optional[int] = None
    joining_date: Optional[str] = None


class DepartmentStaffTransfer(BaseModel):
    target_department_id: int
    new_designation: Optional[str] = Field(None, max_length=100)
    reporting_manager_id: Optional[int] = None
    transfer_reason: Optional[str] = Field("", max_length=500)
    keep_secondary_in_origin: bool = False


class DepartmentStaffRecord(BaseModel):
    id: int
    user_id: int
    user_name: Optional[str] = None
    email: Optional[str] = None
    department_id: int
    department_name: Optional[str] = None
    designation: Optional[str] = "Staff"
    assignment_type: str = "Primary"
    reporting_manager_id: Optional[int] = None
    reporting_manager_name: Optional[str] = None
    joining_date: Optional[str] = None
    status: str = "Active"
    transfer_reason: Optional[str] = None
    created_at: Optional[str] = None


class DepartmentStaffListResponse(BaseModel):
    items: List[DepartmentStaffRecord]
    total: int
    primary_count: int
    secondary_count: int


# ==========================================
# Module E: Department Responsibilities
# ==========================================

class DepartmentResponsibilityCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    title: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field("", max_length=500)
    category: Optional[str] = Field("Operations", max_length=100)
    primary_owner_id: Optional[int] = None
    secondary_owner_id: Optional[int] = None
    approval_required: int = Field(0, ge=0, le=1)
    status: Optional[str] = Field("Active", pattern="^(Active|Under_Review|Deprecated)$")
    review_date: Optional[str] = None


class DepartmentResponsibilityUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=500)
    category: Optional[str] = Field(None, max_length=100)
    primary_owner_id: Optional[int] = None
    secondary_owner_id: Optional[int] = None
    approval_required: Optional[int] = Field(None, ge=0, le=1)
    status: Optional[str] = Field(None, pattern="^(Active|Under_Review|Deprecated)$")
    review_date: Optional[str] = None


class DepartmentResponsibilityRecord(BaseModel):
    id: int
    department_id: int
    department_name: Optional[str] = None
    code: str
    title: str
    description: Optional[str] = None
    category: Optional[str] = "Operations"
    primary_owner_id: Optional[int] = None
    primary_owner_name: Optional[str] = None
    secondary_owner_id: Optional[int] = None
    secondary_owner_name: Optional[str] = None
    approval_required: int = 0
    status: str = "Active"
    review_date: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ==========================================
# Module F: Operational Analytics & Health
# ==========================================

class DepartmentAnalyticsResponse(BaseModel):
    department_id: int
    department_code: str
    department_name: str
    status: str
    total_staff: int = 0
    primary_staff_count: int = 0
    secondary_staff_count: int = 0
    active_tasks_count: int = 0
    completed_tasks_count: int = 0
    pending_approvals_count: int = 0
    open_service_requests_count: int = 0
    sla_compliance_rate: float = 100.0
    sub_departments_count: int = 0
    leadership_assigned: bool = False
