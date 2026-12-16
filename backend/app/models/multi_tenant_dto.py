"""Multi-Tenant, Multi-Campus & Multi-Hostel Data Transfer Objects (DTOs).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 Zero Defects - Multi-Tenant Isolation & Hierarchical Data Integrity
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, EmailStr


# =============================================================
# 1. INSTITUTION DTOs
# =============================================================

class InstitutionCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, description="Display name of the institution")
    code: str = Field(..., min_length=2, max_length=30, description="Unique institution code (e.g. UCE-01)")
    legal_name: Optional[str] = Field(None, max_length=250, description="Full legal name of the entity")
    established_year: Optional[int] = Field(None, ge=1800, le=2100)
    affiliation: Optional[str] = Field(None, max_length=200)
    website: Optional[str] = Field(None, max_length=200)
    contact_email: Optional[str] = Field(None, max_length=150)
    contact_phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = Field(None, max_length=300)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field("India", max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    logo_url: Optional[str] = Field(None, max_length=300)
    timezone: Optional[str] = Field("Asia/Kolkata", max_length=50)
    academic_year_start: Optional[str] = Field("07-01", max_length=10)
    academic_year_end: Optional[str] = Field("06-30", max_length=10)
    currency: Optional[str] = Field("INR", max_length=10)
    institution_type: Optional[str] = Field("University", max_length=100)
    registration_number: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = Field("Active", max_length=50)


class InstitutionUpdateExt(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    legal_name: Optional[str] = Field(None, max_length=250)
    established_year: Optional[int] = Field(None, ge=1800, le=2100)
    affiliation: Optional[str] = Field(None, max_length=200)
    website: Optional[str] = Field(None, max_length=200)
    contact_email: Optional[str] = Field(None, max_length=150)
    contact_phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = Field(None, max_length=300)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    logo_url: Optional[str] = Field(None, max_length=300)
    timezone: Optional[str] = Field(None, max_length=50)
    academic_year_start: Optional[str] = Field(None, max_length=10)
    academic_year_end: Optional[str] = Field(None, max_length=10)
    currency: Optional[str] = Field(None, max_length=10)
    institution_type: Optional[str] = Field(None, max_length=100)
    registration_number: Optional[str] = Field(None, max_length=100)


class InstitutionStatusUpdate(BaseModel):
    status: str = Field(..., description="Active, Suspended, Archived, Draft")
    reason: Optional[str] = Field(None, description="Administrative justification")


class InstitutionResponseExt(BaseModel):
    id: int
    name: str
    code: str
    legal_name: Optional[str] = None
    established_year: Optional[int] = None
    affiliation: Optional[str] = None
    website: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    logo_url: Optional[str] = None
    timezone: Optional[str] = None
    academic_year_start: Optional[str] = None
    academic_year_end: Optional[str] = None
    currency: Optional[str] = None
    institution_type: Optional[str] = None
    registration_number: Optional[str] = None
    status: Optional[str] = "Active"
    is_active: int = 1
    total_campuses: int = 0
    total_hostels: int = 0
    total_buildings: int = 0
    total_rooms: int = 0
    total_capacity: int = 0
    total_occupancy: int = 0
    total_students: int = 0
    occupancy_rate: float = 0.0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================
# 2. CAMPUS DTOs
# =============================================================

class CampusCreateExt(BaseModel):
    institution_id: int = Field(..., description="Parent institution identifier")
    name: str = Field(..., min_length=2, max_length=150)
    code: str = Field(..., min_length=2, max_length=30)
    address: Optional[str] = Field(None, max_length=300)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field("India", max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    contact_person: Optional[str] = Field(None, max_length=100)
    contact_email: Optional[str] = Field(None, max_length=150)
    contact_phone: Optional[str] = Field(None, max_length=50)
    admin_id: Optional[int] = Field(None, description="Assigned campus administrator user ID")
    emergency_contact: Optional[str] = Field(None, max_length=50)
    operating_status: Optional[str] = Field("Active", max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    geographical_location: Optional[str] = Field(None, max_length=100)
    capacity: Optional[int] = Field(0, ge=0)


class CampusUpdateExt(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    address: Optional[str] = Field(None, max_length=300)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    contact_person: Optional[str] = Field(None, max_length=100)
    contact_email: Optional[str] = Field(None, max_length=150)
    contact_phone: Optional[str] = Field(None, max_length=50)
    admin_id: Optional[int] = None
    emergency_contact: Optional[str] = Field(None, max_length=50)
    operating_status: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    geographical_location: Optional[str] = Field(None, max_length=100)
    capacity: Optional[int] = Field(None, ge=0)


class CampusResponseExt(BaseModel):
    id: int
    institution_id: int
    institution_name: Optional[str] = None
    name: str
    code: str
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    admin_id: Optional[int] = None
    admin_name: Optional[str] = None
    emergency_contact: Optional[str] = None
    operating_status: str = "Active"
    is_active: int = 1
    description: Optional[str] = None
    geographical_location: Optional[str] = None
    capacity: int = 0
    total_hostels: int = 0
    total_buildings: int = 0
    total_rooms: int = 0
    total_beds: int = 0
    total_occupancy: int = 0
    occupancy_rate: float = 0.0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================
# 3. HOSTEL DTOs
# =============================================================

class HostelCreateExt(BaseModel):
    institution_id: int = Field(..., description="Parent institution identifier")
    campus_id: int = Field(..., description="Parent campus identifier")
    name: str = Field(..., min_length=2, max_length=150)
    code: str = Field(..., min_length=2, max_length=30)
    hostel_type: str = Field(..., description="Boys, Girls, Co-Ed, Staff, Guest")
    address: Optional[str] = Field(None, max_length=300)
    warden_id: Optional[int] = None
    assistant_warden_id: Optional[int] = None
    supervisor_id: Optional[int] = None
    contact_phone: Optional[str] = Field(None, max_length=50)
    contact_email: Optional[str] = Field(None, max_length=150)
    category: Optional[str] = Field("General", max_length=50)
    curfew_time: Optional[str] = Field("22:00", max_length=10)
    visitor_hours: Optional[str] = Field("16:00 - 19:00", max_length=50)
    mess_type: Optional[str] = Field("Veg and Non-Veg", max_length=50)
    amenities: Optional[str] = Field("[]", description="JSON array of amenities")
    rules_policies: Optional[str] = Field("", description="Hostel living policies")


class HostelResponseExt(BaseModel):
    id: int
    institution_id: int
    institution_name: Optional[str] = None
    campus_id: int
    campus_name: Optional[str] = None
    name: str
    code: str
    hostel_type: str
    address: Optional[str] = None
    warden_id: Optional[int] = None
    warden_name: Optional[str] = None
    assistant_warden_id: Optional[int] = None
    assistant_warden_name: Optional[str] = None
    supervisor_id: Optional[int] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    category: str = "General"
    curfew_time: str = "22:00"
    visitor_hours: str = "16:00 - 19:00"
    mess_type: str = "Veg and Non-Veg"
    amenities: Optional[str] = "[]"
    rules_policies: Optional[str] = ""
    is_active: int = 1
    total_buildings: int = 0
    total_rooms: int = 0
    total_beds: int = 0
    total_occupancy: int = 0
    occupancy_rate: float = 0.0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================
# 4. HIERARCHY TREE DTO
# =============================================================

class HierarchyNodeResponse(BaseModel):
    id: int
    name: str
    code: str
    type: str  # Institution, Campus, Hostel, Building, Floor, Room, Bed
    capacity: int = 0
    occupancy: int = 0
    status: str = "Active"
    metadata: Dict[str, Any] = {}
    children: List["HierarchyNodeResponse"] = []


# =============================================================
# 5. TRANSFERS DTOs (Student & Staff)
# =============================================================

class InstitutionalTransferCreate(BaseModel):
    transfer_type: str = Field(..., description="student_hostel, student_campus, student_institution, staff_reassignment")
    student_id: Optional[int] = None
    staff_user_id: Optional[int] = None
    to_institution_id: Optional[int] = None
    to_campus_id: Optional[int] = None
    to_hostel_id: Optional[int] = None
    to_bed_id: Optional[int] = None
    reason: str = Field(..., min_length=5, max_length=500, description="Justification for transfer")
    effective_date: Optional[str] = Field(None, description="YYYY-MM-DD")


class InstitutionalTransferReview(BaseModel):
    status: str = Field(..., description="Approved or Rejected")
    remarks: Optional[str] = Field(None, max_length=500)


class InstitutionalTransferResponse(BaseModel):
    id: int
    transfer_type: str
    student_id: Optional[int] = None
    student_name: Optional[str] = None
    student_roll: Optional[str] = None
    staff_user_id: Optional[int] = None
    staff_name: Optional[str] = None
    from_institution_id: Optional[int] = None
    from_institution_name: Optional[str] = None
    to_institution_id: Optional[int] = None
    to_institution_name: Optional[str] = None
    from_campus_id: Optional[int] = None
    from_campus_name: Optional[str] = None
    to_campus_id: Optional[int] = None
    to_campus_name: Optional[str] = None
    from_hostel_id: Optional[int] = None
    from_hostel_name: Optional[str] = None
    to_hostel_id: Optional[int] = None
    to_hostel_name: Optional[str] = None
    from_bed_id: Optional[int] = None
    to_bed_id: Optional[int] = None
    reason: str
    status: str
    approval_step: int = 1
    requested_by_user_id: Optional[int] = None
    approved_by_user_id: Optional[int] = None
    reviewed_at: Optional[str] = None
    effective_date: Optional[str] = None
    remarks: Optional[str] = None
    created_at: Optional[str] = None


# =============================================================
# 6. DOCUMENTS DTOs
# =============================================================

class InstitutionalDocumentCreate(BaseModel):
    institution_id: int
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    document_type: str = Field(..., description="Registration, Fire_Safety, Building_Inspection, Policy, Agreement, Approval")
    title: str = Field(..., min_length=2, max_length=200)
    file_path: str = Field(..., min_length=2, max_length=300)
    file_size: Optional[int] = 0
    mime_type: Optional[str] = "application/pdf"
    version: Optional[str] = "1.0"
    expiry_date: Optional[str] = None
    notes: Optional[str] = None


class InstitutionalDocumentResponse(BaseModel):
    id: int
    institution_id: int
    institution_name: Optional[str] = None
    campus_id: Optional[int] = None
    campus_name: Optional[str] = None
    hostel_id: Optional[int] = None
    hostel_name: Optional[str] = None
    document_type: str
    title: str
    file_path: str
    file_size: int
    mime_type: str
    version: str
    verification_status: str
    expiry_date: Optional[str] = None
    uploaded_by_user_id: Optional[int] = None
    uploaded_by_name: Optional[str] = None
    verified_by_user_id: Optional[int] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None


# =============================================================
# 7. COMPARATIVE ANALYTICS & DASHBOARD DTOs
# =============================================================

class ComparativeItem(BaseModel):
    id: int
    name: str
    code: str
    total_capacity: int = 0
    occupied_beds: int = 0
    vacant_beds: int = 0
    occupancy_rate: float = 0.0
    total_students: int = 0
    fee_collected: float = 0.0
    fee_outstanding: float = 0.0
    active_complaints: int = 0
    maintenance_work_orders: int = 0


class ComparativeAnalyticsResponse(BaseModel):
    entity_type: str  # institution, campus, hostel
    total_entities: int
    items: List[ComparativeItem]
    generated_at: str


class LifecycleReadinessCheckResponse(BaseModel):
    entity_type: str
    entity_id: int
    entity_name: str
    can_suspend: bool
    active_students_count: int
    active_allocations_count: int
    outstanding_dues_amount: float
    pending_complaints_count: int
    active_staff_count: int
    blockers: List[str]
