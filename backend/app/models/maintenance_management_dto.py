"""DTO models for Preventive, Corrective & Emergency Maintenance Management (Prompt 21).

Enterprise Edition v2.4.0 - Module 4.6
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# =============================================================================
# 1. Maintenance Categories
# =============================================================================
class MaintenanceCategoryCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50, description="Unique code e.g. CAT-ELEC")
    name: str = Field(..., min_length=2, max_length=150, description="Category name")
    description: Optional[str] = Field("", description="Description")
    default_priority: str = Field("Medium", description="Low, Medium, High, Critical")
    sla_response_hours: int = Field(4, ge=1, le=720, description="Target initial response in hours")
    sla_resolution_hours: int = Field(24, ge=1, le=1440, description="Target full resolution in hours")
    is_active: bool = Field(True, description="Whether active")


# =============================================================================
# 2. Maintenance Teams & Members
# =============================================================================
class MaintenanceTeamCreate(BaseModel):
    team_code: str = Field(..., min_length=2, max_length=50, description="Unique team code e.g. MT-ELEC-01")
    team_name: str = Field(..., min_length=2, max_length=150, description="Team display name")
    specialization: str = Field(..., description="Electrical, Plumbing, Carpentry, HVAC, Civil, General")
    supervisor_user_id: Optional[int] = Field(None, description="Supervisor user ID")
    campus_id: Optional[int] = Field(None, description="Campus ID")
    hostel_id: Optional[int] = Field(None, description="Hostel ID")


class MaintenanceTeamMemberAdd(BaseModel):
    team_id: int = Field(..., description="Maintenance team ID")
    user_id: int = Field(..., description="User ID of staff/technician")
    role_in_team: str = Field("Technician", description="Lead_Technician, Technician, Apprentice")
    is_primary: bool = Field(True, description="Is primary team")


# =============================================================================
# 3. Maintenance Requests
# =============================================================================
class MaintenanceRequestCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255, description="Brief summary of issue")
    description: str = Field(..., min_length=5, description="Detailed problem description")
    category_id: Optional[int] = Field(None, description="Maintenance category ID")
    category_name: str = Field("General", description="Category name if not ID")
    subcategory: Optional[str] = Field("", description="Subcategory details")
    request_type: str = Field("Corrective", description="Corrective, Preventive, Emergency, Routine, Inspection")
    priority: str = Field("Medium", description="Low, Medium, High, Critical")
    severity: str = Field("Minor_Repair", description="Life_Safety_Risk, Major_Infrastructure_Failure, Hostel_Service_Disruption, Equipment_Breakdown, Minor_Repair, Routine_Maintenance")
    campus_id: Optional[int] = Field(None, description="Campus ID")
    hostel_id: Optional[int] = Field(None, description="Hostel ID")
    building_id: Optional[int] = Field(None, description="Building ID")
    floor_id: Optional[int] = Field(None, description="Floor ID")
    room_id: Optional[int] = Field(None, description="Room ID")
    bed_id: Optional[int] = Field(None, description="Bed ID")
    asset_id: Optional[int] = Field(None, description="Fixed asset ID")
    preferred_inspection_time: Optional[str] = Field("", description="Preferred inspection window")
    safety_operational_impact: Optional[str] = Field("", description="Impact on students/occupancy")
    attachment_url: Optional[str] = Field("", description="Photo or report attachment URL")
    is_emergency: bool = Field(False, description="Whether flagged as emergency")


class MaintenanceRequestTriage(BaseModel):
    request_id: int = Field(..., description="Maintenance request ID")
    priority: str = Field(..., description="Low, Medium, High, Critical")
    severity: str = Field(..., description="Life_Safety_Risk, Major_Infrastructure_Failure, Hostel_Service_Disruption, Equipment_Breakdown, Minor_Repair, Routine_Maintenance")
    assigned_team_id: Optional[int] = Field(None, description="Assigned team ID")
    assigned_technician_id: Optional[int] = Field(None, description="Assigned technician ID")
    internal_remarks: Optional[str] = Field("", description="Triage remarks")


class MaintenanceRequestDecision(BaseModel):
    request_id: int = Field(..., description="Maintenance request ID")
    decision: str = Field(..., description="Approved, Rejected, Converted_to_Work_Order")
    rejection_reason: Optional[str] = Field("", description="Mandatory if rejected")
    internal_remarks: Optional[str] = Field("", description="Decision remarks")
    create_work_order: bool = Field(True, description="Automatically generate work order if approved")


# =============================================================================
# 4. Preventive Maintenance Plans
# =============================================================================
class PreventiveMaintenancePlanCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255, description="Plan title")
    description: str = Field(..., min_length=5, description="Scope of preventive work")
    category_id: Optional[int] = Field(None, description="Category ID")
    asset_id: Optional[int] = Field(None, description="Fixed asset ID")
    hostel_id: Optional[int] = Field(None, description="Hostel ID")
    building_id: Optional[int] = Field(None, description="Building ID")
    room_id: Optional[int] = Field(None, description="Room ID")
    frequency: str = Field("Monthly", description="Daily, Weekly, Monthly, Quarterly, Half_Yearly, Annually, Custom")
    custom_interval_days: Optional[int] = Field(30, ge=1, description="Interval if frequency is Custom")
    start_date: Optional[str] = Field(None, description="YYYY-MM-DD start date")
    next_due_date: Optional[str] = Field(None, description="YYYY-MM-DD next scheduled date")
    assigned_team_id: Optional[int] = Field(None, description="Assigned team ID")
    assigned_user_id: Optional[int] = Field(None, description="Assigned technician ID")
    vendor_id: Optional[int] = Field(None, description="External vendor supplier ID")
    estimated_duration_hours: float = Field(2.0, ge=0.25, description="Estimated duration in hours")
    estimated_cost_paise: int = Field(0, ge=0, description="Estimated budget in paise")
    required_tools_notes: Optional[str] = Field("", description="Required tools or parts list")
    instructions: Optional[str] = Field("", description="Step-by-step maintenance SOP")
    checklist_id: Optional[int] = Field(None, description="Linked checklist ID")


class PreventivePlanPostpone(BaseModel):
    plan_id: int = Field(..., description="Plan ID")
    new_due_date: str = Field(..., description="New scheduled YYYY-MM-DD date")
    reason: str = Field(..., min_length=5, description="Mandatory justification for postponement")


class PreventiveScheduleRunRequest(BaseModel):
    cutoff_date: Optional[str] = Field(None, description="Generate tasks due on or before YYYY-MM-DD")
    hostel_id: Optional[int] = Field(None, description="Optional hostel filter")
    category_id: Optional[int] = Field(None, description="Optional category filter")


# =============================================================================
# 5. Work Orders
# =============================================================================
class WorkOrderCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255, description="Work order title")
    description: str = Field(..., min_length=5, description="Scope and work instructions")
    work_type: str = Field("Corrective", description="Corrective, Preventive, Emergency, Routine, Inspection")
    category: str = Field("General", description="Category name")
    priority: str = Field("Medium", description="Low, Medium, High, Critical")
    severity: str = Field("Minor_Repair", description="Severity level")
    maintenance_request_id: Optional[int] = Field(None, description="Linked request ID")
    preventive_plan_id: Optional[int] = Field(None, description="Linked preventive plan ID")
    asset_id: Optional[int] = Field(None, description="Fixed asset ID")
    campus_id: Optional[int] = Field(None, description="Campus ID")
    hostel_id: Optional[int] = Field(None, description="Hostel ID")
    building_id: Optional[int] = Field(None, description="Building ID")
    floor_id: Optional[int] = Field(None, description="Floor ID")
    room_id: Optional[int] = Field(None, description="Room ID")
    bed_id: Optional[int] = Field(None, description="Bed ID")
    assigned_team_id: Optional[int] = Field(None, description="Assigned team ID")
    assigned_technician_id: Optional[int] = Field(None, description="Assigned technician ID")
    vendor_id: Optional[int] = Field(None, description="Vendor ID")
    planned_start_date: Optional[str] = Field(None, description="Planned start YYYY-MM-DD")
    planned_completion_date: Optional[str] = Field(None, description="Planned completion YYYY-MM-DD")
    estimated_labor_cost_paise: int = Field(0, ge=0, description="Estimated labor cost in paise")
    estimated_parts_cost_paise: int = Field(0, ge=0, description="Estimated parts cost in paise")
    estimated_vendor_cost_paise: int = Field(0, ge=0, description="Estimated vendor cost in paise")
    safety_precautions: Optional[str] = Field("", description="Safety measures")


class WorkOrderAssign(BaseModel):
    work_order_id: int = Field(..., description="Work order ID")
    assigned_team_id: Optional[int] = Field(None, description="Team ID")
    assigned_technician_id: Optional[int] = Field(None, description="Technician user ID")
    vendor_id: Optional[int] = Field(None, description="Vendor ID")
    priority: Optional[str] = Field(None, description="Updated priority")
    planned_start_date: Optional[str] = Field(None, description="Planned start")
    planned_completion_date: Optional[str] = Field(None, description="Target completion")
    remarks: Optional[str] = Field("", description="Assignment instructions")


class WorkOrderStatusUpdate(BaseModel):
    work_order_id: int = Field(..., description="Work order ID")
    new_status: str = Field(..., description="Accepted, In_Progress, On_Hold, Awaiting_Parts, Awaiting_Vendor, Awaiting_Inspection, Cancelled")
    reason_or_notes: str = Field(..., min_length=2, description="Reason or technician notes")


class WorkOrderComplete(BaseModel):
    work_order_id: int = Field(..., description="Work order ID")
    actual_labor_cost_paise: int = Field(0, ge=0, description="Actual labor in paise")
    actual_parts_cost_paise: int = Field(0, ge=0, description="Actual parts in paise")
    actual_vendor_cost_paise: int = Field(0, ge=0, description="Actual vendor in paise")
    labor_hours: float = Field(0.0, ge=0.0, description="Technician hours worked")
    downtime_hours: float = Field(0.0, ge=0.0, description="Equipment downtime in hours")
    root_cause_analysis: Optional[str] = Field("", description="Root cause findings")
    completion_notes: str = Field(..., min_length=5, description="Work completed notes")
    completion_photo_url: Optional[str] = Field("", description="Proof of completion photo URL")


class WorkOrderVerify(BaseModel):
    work_order_id: int = Field(..., description="Work order ID")
    approved: bool = Field(True, description="True to close, False to require rework")
    inspection_notes: Optional[str] = Field("", description="Verification remarks")
    override_checklist_failures: bool = Field(False, description="Formal override if any checklist failed")
    override_reason: Optional[str] = Field("", description="Mandatory if overriding checklist failures")


# =============================================================================
# 6. Checklists & Inspection
# =============================================================================
class ChecklistItemCreate(BaseModel):
    sequence_order: int = Field(1, ge=1, description="Order in checklist")
    item_description: str = Field(..., min_length=3, description="Inspection point")
    expected_condition: str = Field("Normal / Functional", description="Expected standard")
    is_mandatory: bool = Field(True, description="Must be verified")
    failure_severity: str = Field("Minor", description="Minor, Major, Critical")


class ChecklistCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50, description="Checklist code")
    title: str = Field(..., min_length=3, max_length=150, description="Checklist title")
    checklist_type: str = Field("Preventive", description="Preventive, Corrective_Verification, Emergency_Repair, Post_Maintenance_Quality, Asset_Condition")
    category_id: Optional[int] = Field(None, description="Category ID")
    items: List[ChecklistItemCreate] = Field(default_factory=list, description="Checklist items")


class WorkOrderInspectionSubmit(BaseModel):
    work_order_id: int = Field(..., description="Work order ID")
    checklist_item_id: Optional[int] = Field(None, description="Checklist item ID")
    item_description: str = Field(..., min_length=2, description="Inspection item description")
    actual_condition: str = Field(..., description="Observed condition")
    status: str = Field("Pass", description="Pass, Fail, Not_Applicable")
    remarks: Optional[str] = Field("", description="Inspector remarks")
    photo_url: Optional[str] = Field("", description="Photo URL")


# =============================================================================
# 7. Spare Parts & Inventory Integration
# =============================================================================
class WorkOrderPartReserve(BaseModel):
    work_order_id: int = Field(..., description="Work order ID")
    inventory_item_id: int = Field(..., description="Inventory item ID")
    quantity_planned: float = Field(..., gt=0.0, description="Quantity to reserve")


class WorkOrderPartIssue(BaseModel):
    part_order_id: int = Field(..., description="Work order parts row ID")
    quantity_to_issue: float = Field(..., gt=0.0, description="Quantity to issue from inventory")


class WorkOrderPartConsume(BaseModel):
    part_order_id: int = Field(..., description="Work order parts row ID")
    quantity_consumed: float = Field(..., gt=0.0, description="Quantity actually consumed")
    unit_cost_paise: Optional[int] = Field(None, description="Unit cost in paise (defaults to stock price)")


class WorkOrderPartReturn(BaseModel):
    part_order_id: int = Field(..., description="Work order parts row ID")
    quantity_returned: float = Field(..., gt=0.0, description="Quantity returned to inventory")


# =============================================================================
# 8. Emergency Maintenance & Escalation
# =============================================================================
class EmergencyRequestCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255, description="Emergency title")
    description: str = Field(..., min_length=5, description="Nature of life safety or structural emergency")
    category_id: Optional[int] = Field(None, description="Category ID")
    hostel_id: int = Field(..., description="Hostel ID")
    building_id: Optional[int] = Field(None, description="Building ID")
    room_id: Optional[int] = Field(None, description="Room ID")
    asset_id: Optional[int] = Field(None, description="Asset ID")
    safety_precautions: str = Field(..., min_length=5, description="Immediate access restrictions or isolations")
    assigned_technician_id: Optional[int] = Field(None, description="Direct technician dispatch")


class EmergencyEscalationCreate(BaseModel):
    work_order_id: Optional[int] = Field(None, description="Work order ID")
    maintenance_request_id: Optional[int] = Field(None, description="Maintenance request ID")
    escalation_level: str = Field(..., description="Level_1_Supervisor, Level_2_Warden, Level_3_Estate_Manager, Level_4_Executive")
    escalated_to_user_id: int = Field(..., description="User ID to escalate to")
    escalation_reason: str = Field(..., min_length=5, description="Justification for escalation")


# =============================================================================
# 9. SLA Policy
# =============================================================================
class MaintenanceSLAPolicyCreate(BaseModel):
    policy_name: str = Field(..., min_length=3, max_length=150, description="Policy name")
    priority: str = Field(..., description="Low, Medium, High, Critical")
    severity: str = Field(..., description="Life_Safety_Risk, Major_Infrastructure_Failure, Hostel_Service_Disruption, Equipment_Breakdown, Minor_Repair, Routine_Maintenance")
    target_response_hours: int = Field(4, ge=1, description="Response target in hours")
    target_resolution_hours: int = Field(24, ge=1, description="Resolution target in hours")
    escalation_threshold_hours: int = Field(18, ge=1, description="Escalate if unassigned/unresolved in hours")
    business_hours_only: bool = Field(False, description="Count only 9am-6pm working hours")
