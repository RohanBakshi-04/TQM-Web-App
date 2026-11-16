"""Pydantic DTOs for Phase 08:
Advanced Room, Bed, Infrastructure & Facility Management Module (M3.1)
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# -------------------------------------------------------------
# 1. Infrastructure Categories DTOs
# -------------------------------------------------------------

class InfrastructureCategoryCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50, description="Unique category code")
    name: str = Field(..., min_length=2, max_length=150, description="Display name")
    description: Optional[str] = Field(None, max_length=500)
    is_active: bool = Field(True)


class InfrastructureCategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = Field(None)


class InfrastructureCategoryResponse(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str]
    is_active: bool
    created_at: str


# -------------------------------------------------------------
# 2. Facility Blocking DTOs
# -------------------------------------------------------------

class FacilityBlockCreate(BaseModel):
    entity_type: str = Field(..., description="hostel | building | floor | room | bed")
    entity_id: int = Field(..., description="ID of the entity being blocked")
    reason: str = Field(..., min_length=5, max_length=500, description="Reason for blocking facility")
    block_type: str = Field("Maintenance", description="Maintenance | Damage | Renovation | Disciplinary | Pest_Control | Administrative_Hold | Safety_Hazard")
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    expected_restoration_date: Optional[str] = None


class FacilityBlockResolve(BaseModel):
    unblock_remarks: Optional[str] = Field(None, max_length=500, description="Resolution notes")


class FacilityBlockResponse(BaseModel):
    id: int
    block_reference: str
    entity_type: str
    entity_id: int
    reason: str
    block_type: str
    effective_date: str
    expected_restoration_date: Optional[str]
    actual_restoration_date: Optional[str]
    status: str
    blocked_by_user_id: int
    unblocked_by_user_id: Optional[int]
    unblock_remarks: Optional[str]
    has_active_allocations_impact: bool
    affected_students_count: int
    created_at: str
    updated_at: str


# -------------------------------------------------------------
# 3. Facility Operational Status History
# -------------------------------------------------------------

class FacilityOperationalStatusUpdate(BaseModel):
    new_status: str = Field(..., description="New operational status")
    reason: str = Field(..., min_length=3, max_length=300)
    remarks: Optional[str] = Field(None, max_length=500)


class FacilityOperationalStatusHistoryResponse(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    previous_status: Optional[str]
    new_status: str
    reason: str
    remarks: Optional[str]
    changed_by_user_id: Optional[int]
    created_at: str


# -------------------------------------------------------------
# 4. Infrastructure Inspections DTOs
# -------------------------------------------------------------

class InfrastructureInspectionCreate(BaseModel):
    entity_type: str = Field(..., description="hostel | building | floor | room | bed | common_area")
    entity_id: int = Field(..., description="ID of the entity inspected")
    inspection_date: str = Field(default_factory=lambda: date.today().isoformat())
    condition_rating: str = Field(..., description="Excellent | Good | Fair | Poor | Critical | Not Inspected")
    risk_level: str = Field("Low", description="Low | Medium | High | Critical")
    cleanliness_score: Optional[int] = Field(None, ge=1, le=5)
    safety_compliance_score: Optional[int] = Field(None, ge=1, le=5)
    findings: Optional[str] = Field(None, max_length=1000)
    defects_identified: Optional[str] = Field(None, max_length=1000)
    recommended_action: Optional[str] = Field(None, max_length=1000)
    checklist: List[Dict[str, Any]] = Field(default_factory=list)
    evidence_urls: List[str] = Field(default_factory=list)
    next_inspection_date: Optional[str] = None


class InfrastructureInspectionUpdate(BaseModel):
    status: Optional[str] = Field(None, description="Scheduled | In_Progress | Completed | Follow_Up_Required | Closed")
    recommended_action: Optional[str] = None
    findings: Optional[str] = None
    next_inspection_date: Optional[str] = None


class InfrastructureInspectionResponse(BaseModel):
    id: int
    inspection_code: str
    entity_type: str
    entity_id: int
    inspection_date: str
    inspector_user_id: int
    condition_rating: str
    risk_level: str
    cleanliness_score: Optional[int]
    safety_compliance_score: Optional[int]
    findings: Optional[str]
    defects_identified: Optional[str]
    recommended_action: Optional[str]
    checklist: List[Dict[str, Any]]
    evidence_urls: List[str]
    maintenance_task_id: Optional[int]
    next_inspection_date: Optional[str]
    status: str
    created_at: str
    updated_at: str


# -------------------------------------------------------------
# 5. Room Amenities Inventory DTOs
# -------------------------------------------------------------

class RoomAmenityCreate(BaseModel):
    item_code: str = Field(..., min_length=2, max_length=50)
    item_name: str = Field(..., min_length=2, max_length=150)
    category: str = Field(..., description="Furniture | Bedding | Electrical | Fixtures | HVAC | Safety | Networking | Plumbing")
    quantity: int = Field(1, ge=1)
    condition_rating: str = Field("Good", description="Excellent | Good | Fair | Poor | Damaged | Missing")
    installation_date: Optional[str] = None
    responsible_department: str = Field("Maintenance")
    asset_tag: Optional[str] = None
    maintenance_status: str = Field("Operational")
    notes: Optional[str] = None


class RoomAmenityUpdate(BaseModel):
    quantity: Optional[int] = Field(None, ge=1)
    condition_rating: Optional[str] = None
    maintenance_status: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class RoomAmenityResponse(BaseModel):
    id: int
    room_id: int
    item_code: str
    item_name: str
    category: str
    quantity: int
    condition_rating: str
    installation_date: Optional[str]
    responsible_department: str
    asset_tag: Optional[str]
    maintenance_status: str
    notes: Optional[str]
    is_active: bool
    created_at: str
    updated_at: str


# -------------------------------------------------------------
# 6. Advanced Room & Bed Configuration DTOs
# -------------------------------------------------------------

class RoomConfigurationUpdate(BaseModel):
    room_type: Optional[str] = Field(None, description="Single | Double | Triple | Dormitory")
    capacity: Optional[int] = Field(None, ge=1, le=10)
    base_fee: Optional[float] = Field(None, ge=0.0)
    accessibility_type: Optional[str] = Field(None, description="Standard | Wheelchair_Accessible | Ground_Floor_Priority | Sensory_Adapted")
    occupancy_type: Optional[str] = Field(None, description="General | Single_Occupancy | Shared | Special_Needs | Guest_Faculty | Quarantine")
    special_purpose: Optional[str] = None
    is_ac: Optional[bool] = None
    attached_washroom: Optional[bool] = None
    condition_rating: Optional[str] = None


class BedConfigurationUpdate(BaseModel):
    bed_number: Optional[str] = Field(None, min_length=1, max_length=30)
    bed_category: Optional[str] = Field(None, description="Standard | Bunk_Lower | Bunk_Upper | Single_Cot | Orthopedic | Special_Access")
    bed_condition: Optional[str] = Field(None, description="Excellent | Good | Fair | Poor | Damaged | Under_Repair")
    monthly_rate: Optional[float] = Field(None, ge=0.0)
    status: Optional[str] = Field(None, description="Available | Occupied | Maintenance | Under Maintenance | Reserved | Blocked | Out of Service | Temporarily Unavailable")


# -------------------------------------------------------------
# 7. Infrastructure Analytics & Capacity DTOs
# -------------------------------------------------------------

class InfrastructureAnalyticsOverviewResponse(BaseModel):
    total_institutions: int
    total_campuses: int
    total_hostels: int
    total_buildings: int
    total_floors: int
    total_rooms: int
    total_beds: int
    approved_bed_capacity: int
    occupied_beds: int
    available_beds: int
    blocked_beds: int
    maintenance_beds: int
    occupancy_rate_pct: float
    utilization_rate_pct: float
    condition_distribution: Dict[str, int]
    active_facility_blocks_count: int
    affected_students_by_blocks: int
    overdue_inspections_count: int
    hostel_breakdowns: List[Dict[str, Any]]
    campus_breakdowns: List[Dict[str, Any]]
