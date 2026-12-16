"""Pydantic DTOs for Module 4.7: Housekeeping, Cleaning & Hygiene Management.
Provides strong validation for locations, tasks, schedules, checklists, inspections,
deep cleaning, complaints, materials, equipment, pest control, and SLAs.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


# =============================================================================
# Housekeeping Locations
# =============================================================================

class HousekeepingLocationCreateDTO(BaseModel):
    location_code: str = Field(..., min_length=2, max_length=64, description="Unique location identifier")
    location_name: str = Field(..., min_length=2, max_length=128, description="Human readable area title")
    location_type: str = Field(..., description="Student_Accommodation, Washroom, Kitchen, Dining_Hall, Corridor, Staircase, Common_Room, Office, Outdoor_Area, Special_Facility")
    cleaning_category: str = Field(default="Standard", description="Standard, Sanitary, Food_Contact, High_Traffic, Biohazard, Outdoor")
    cleaning_frequency: str = Field(default="Daily", description="Daily, Twice_Daily, Weekly, Bi_Weekly, Monthly, On_Demand")
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    room_id: Optional[int] = None
    parent_location_id: Optional[int] = None
    assigned_team_id: Optional[int] = None
    inspection_required: bool = True
    special_instructions: Optional[str] = None

    @field_validator("location_type")
    @classmethod
    def validate_location_type(cls, v: str) -> str:
        allowed = {
            "Student_Accommodation", "Washroom", "Kitchen", "Dining_Hall",
            "Corridor", "Staircase", "Common_Room", "Office", "Outdoor_Area", "Special_Facility"
        }
        if v not in allowed:
            raise ValueError(f"Invalid location_type: {v}. Must be one of {allowed}")
        return v

    @field_validator("cleaning_category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {"Standard", "Sanitary", "Food_Contact", "High_Traffic", "Biohazard", "Outdoor"}
        if v not in allowed:
            raise ValueError(f"Invalid cleaning_category: {v}. Must be one of {allowed}")
        return v


class HousekeepingLocationUpdateDTO(BaseModel):
    location_name: Optional[str] = None
    cleaning_category: Optional[str] = None
    cleaning_frequency: Optional[str] = None
    assigned_team_id: Optional[int] = None
    current_cleanliness_status: Optional[str] = None
    special_instructions: Optional[str] = None
    is_active: Optional[bool] = None


# =============================================================================
# Housekeeping Teams & Members
# =============================================================================

class HousekeepingTeamCreateDTO(BaseModel):
    team_code: str = Field(..., min_length=2, max_length=32)
    team_name: str = Field(..., min_length=2, max_length=128)
    hostel_id: Optional[int] = None
    supervisor_id: Optional[int] = None
    shift: str = Field(default="Morning", description="Morning, Afternoon, Evening, Night, Rotational")


class HousekeepingTeamMemberAddDTO(BaseModel):
    user_id: int
    role_in_team: str = Field(default="Cleaner", description="Cleaner, Lead_Cleaner, Sanitation_Specialist, Supervisor_Assistant")
    is_primary: bool = True


# =============================================================================
# Cleaning Checklists
# =============================================================================

class CleaningChecklistCheckpointDTO(BaseModel):
    item_order: int = 1
    checkpoint_name: str = Field(..., min_length=2, max_length=128)
    checkpoint_description: Optional[str] = None
    item_type: str = Field(default="Check", description="Check, Visual, Measurement, Rating")
    expected_value: Optional[str] = None
    is_critical: bool = False


class CleaningChecklistCreateDTO(BaseModel):
    checklist_code: str = Field(..., min_length=2, max_length=32)
    title: str = Field(..., min_length=2, max_length=128)
    location_type: str = Field(..., description="Target location type")
    cleaning_category: str = Field(default="Standard")
    description: Optional[str] = None
    items: List[CleaningChecklistCheckpointDTO] = []


# =============================================================================
# Cleaning Schedules
# =============================================================================

class CleaningScheduleCreateDTO(BaseModel):
    schedule_code: str = Field(..., min_length=2, max_length=32)
    title: str = Field(..., min_length=2, max_length=128)
    location_id: int
    cleaning_category: str = Field(default="Standard")
    task_type: str = Field(default="Routine", description="Routine, Deep_Cleaning, Sanitation, Complaint_Response, Event_Based, Special")
    frequency: str = Field(default="Daily", description="Daily, Twice_Daily, Weekly, Bi_Weekly, Monthly, Quarterly, Custom")
    shift: str = Field(default="Morning")
    start_time: str = Field(default="08:00")
    duration_minutes: int = Field(default=60, ge=10, le=480)
    required_staff_count: int = Field(default=1, ge=1)
    assigned_team_id: Optional[int] = None
    assigned_staff_id: Optional[int] = None
    checklist_id: Optional[int] = None
    priority: str = Field(default="Medium")
    inspection_frequency: str = Field(default="Daily_Random")
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: Optional[str] = None


class CleaningSchedulePostponeDTO(BaseModel):
    new_next_run_date: str = Field(..., description="YYYY-MM-DD")
    reason: str = Field(..., min_length=5, description="Mandatory reason for postponement")


# =============================================================================
# Cleaning Tasks
# =============================================================================

class CleaningTaskCreateDTO(BaseModel):
    title: str = Field(..., min_length=2, max_length=128)
    description: Optional[str] = None
    location_id: int
    cleaning_category: str = Field(default="Standard")
    task_type: str = Field(default="Routine")
    priority: str = Field(default="Medium")
    scheduled_date: str = Field(..., description="YYYY-MM-DD")
    shift: str = Field(default="Morning")
    scheduled_start_time: Optional[str] = None
    expected_duration_minutes: int = 60
    assigned_team_id: Optional[int] = None
    assigned_staff_id: Optional[int] = None
    checklist_id: Optional[int] = None
    complaint_id: Optional[int] = None
    schedule_id: Optional[int] = None


class CleaningTaskAssignDTO(BaseModel):
    assigned_team_id: Optional[int] = None
    assigned_staff_id: Optional[int] = None
    shift: Optional[str] = None
    instructions: Optional[str] = None


class CleaningTaskStatusUpdateDTO(BaseModel):
    status: str = Field(..., description="Scheduled, Assigned, Accepted, In_Progress, Completed, Awaiting_Inspection, Rework_Required, Verified, Cancelled")
    staff_remarks: Optional[str] = None
    evidence_url: Optional[str] = None


class CleaningTaskInspectItemDTO(BaseModel):
    checklist_item_id: int
    status: str = Field(..., description="Pass, Fail, Not_Applicable")
    measured_value: Optional[str] = None
    remarks: Optional[str] = None
    evidence_url: Optional[str] = None


class CleaningTaskCompleteDTO(BaseModel):
    staff_remarks: Optional[str] = None
    evidence_url: Optional[str] = None
    inspection_items: Optional[List[CleaningTaskInspectItemDTO]] = None


# =============================================================================
# Housekeeping Inspections
# =============================================================================

class HousekeepingInspectionCreateDTO(BaseModel):
    task_id: Optional[int] = None
    location_id: int
    inspection_type: str = Field(default="Task_Verification", description="Task_Verification, Random_Audit, Scheduled_Quality_Check, Complaint_Verification, Deep_Clean_Signoff")
    cleanliness_score: float = Field(..., ge=0.0, le=100.0)
    result: str = Field(..., description="Pass, Fail, Rework_Required, Conditional_Pass")
    defects_identified: Optional[str] = None
    corrective_instructions: Optional[str] = None
    rework_deadline: Optional[str] = None
    evidence_url: Optional[str] = None


class HousekeepingInspectionReworkDTO(BaseModel):
    reason: str = Field(..., min_length=5)
    corrective_instructions: str = Field(..., min_length=5)
    rework_deadline: Optional[str] = None
    assigned_staff_id: Optional[int] = None


# =============================================================================
# Deep Cleaning Plans
# =============================================================================

class DeepCleaningPlanCreateDTO(BaseModel):
    title: str = Field(..., min_length=2, max_length=128)
    location_id: int
    frequency: str = Field(default="Monthly", description="Monthly, Quarterly, Half_Yearly, Annual, Special")
    target_date: str = Field(..., description="YYYY-MM-DD")
    required_materials: Optional[str] = None
    required_equipment: Optional[str] = None
    assigned_team_id: Optional[int] = None
    supervisor_id: Optional[int] = None


class DeepCleaningPlanUpdateDTO(BaseModel):
    status: Optional[str] = None
    completion_evidence: Optional[str] = None
    inspection_id: Optional[int] = None


# =============================================================================
# Hygiene Complaints
# =============================================================================

class HygieneComplaintCreateDTO(BaseModel):
    location_id: Optional[int] = None
    hostel_id: Optional[int] = None
    room_id: Optional[int] = None
    category: str = Field(..., description="Dirty_Washroom, Unclean_Room, Overflowing_Bin, Unclean_Dining, Bad_Odor, Pest_Observation, Spillage_Contamination, Missed_Cleaning, Other")
    description: str = Field(..., min_length=5, description="Detailed description of hygiene defect")
    priority: str = Field(default="Medium", description="Critical, High, Medium, Low")
    evidence_url: Optional[str] = None


class HygieneComplaintUpdateDTO(BaseModel):
    status: Optional[str] = None
    assigned_supervisor_id: Optional[int] = None
    resolution_notes: Optional[str] = None
    cleaning_task_id: Optional[int] = None


class HygieneComplaintEscalateDTO(BaseModel):
    reason: str = Field(..., min_length=5)
    new_priority: Optional[str] = None


# =============================================================================
# Cleaning Consumable Materials
# =============================================================================

class CleaningMaterialRequestDTO(BaseModel):
    inventory_item_id: int
    quantity: float = Field(..., gt=0.0)


class CleaningMaterialIssueDTO(BaseModel):
    material_record_id: int
    quantity_issued: float = Field(..., gt=0.0)


class CleaningMaterialReturnDTO(BaseModel):
    material_record_id: int
    quantity_returned: float = Field(..., gt=0.0)
    remarks: Optional[str] = None


# =============================================================================
# Cleaning Equipment Assignments
# =============================================================================

class CleaningEquipmentAssignDTO(BaseModel):
    asset_id: int
    task_id: Optional[int] = None
    assigned_team_id: Optional[int] = None
    assigned_staff_id: Optional[int] = None
    condition_at_checkout: str = Field(default="Good")
    notes: Optional[str] = None


class CleaningEquipmentReturnDTO(BaseModel):
    condition_at_checkin: str = Field(default="Good")
    notes: Optional[str] = None
    report_fault: bool = False
    fault_description: Optional[str] = None


# =============================================================================
# Pest Control Records
# =============================================================================

class PestControlRecordCreateDTO(BaseModel):
    location_id: int
    observation_date: str = Field(..., description="YYYY-MM-DD")
    pest_type: str = Field(..., description="Cockroaches, Rodents, Bedbugs, Termites, Mosquitoes, Ants, Flies, Other")
    severity: str = Field(default="Medium", description="Low, Medium, High, Severe")
    description: str = Field(..., min_length=5)
    evidence_url: Optional[str] = None
    priority: str = Field(default="Medium")
    supervisor_id: Optional[int] = None
    vendor_id: Optional[int] = None
    purchase_order_id: Optional[int] = None


class PestControlTreatmentDTO(BaseModel):
    treatment_date: str = Field(..., description="YYYY-MM-DD")
    treatment_details: str = Field(..., min_length=5)
    follow_up_inspection_date: Optional[str] = None
    status: str = Field(default="Treated", description="Treated, Inspected_Cleared, Recurrence_Reported, Closed")
    cost_paise: int = 0


# =============================================================================
# SLA Policies
# =============================================================================

class HousekeepingSLAPolicyDTO(BaseModel):
    priority: str
    category: str = "General"
    response_target_hours: float
    resolution_target_hours: float
    inspection_target_hours: float
    escalation_level_1_hours: float
    escalation_level_2_hours: float
    is_active: bool = True
