"""Visitor Management Data Transfer Objects (DTOs) and Validation Schemas.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (< 10ms)
Module: 4.16 - Visitor, Gate, Vehicle & Contractor Management (Phase 31)
"""

from typing import Optional, List, Union, Dict, Any
from pydantic import BaseModel, Field


# ==========================================
# Legacy Models (Preserved for compatibility)
# ==========================================

class VisitorRegistrationRequest(BaseModel):
    """Payload for registering a new campus visitor and logging their visit."""
    name: str = Field(..., min_length=2, max_length=100, description="Visitor's full legal name")
    phone: str = Field(..., min_length=7, max_length=20, description="Contact phone number")
    id_proof_type: str = Field("Aadhaar", description="Aadhaar, Passport, Driving_License, Voter_ID, Other")
    id_proof_number: str = Field(..., min_length=4, max_length=50, description="Government identity document number")
    address: Optional[str] = Field("", max_length=255)
    student_id: Union[int, str] = Field(..., description="Hostel resident student being visited")
    hostel_id: Optional[int] = Field(None, gt=0)
    room_id: Optional[int] = Field(None, gt=0)
    purpose: str = Field(..., min_length=3, max_length=255, description="Purpose of the visit")
    expected_exit_time: Optional[str] = Field(None, description="Expected exit timestamp (YYYY-MM-DD HH:MM)")
    immediate_checkin: bool = Field(True, description="Immediately check in upon registration at gate")


class VisitorApprovalRequest(BaseModel):
    """Payload for warden approving a pending visitor pass."""
    remarks: Optional[str] = Field("", max_length=255)


class VisitorRejectionRequest(BaseModel):
    """Payload for rejecting a visitor entry request with mandatory reason."""
    reason: str = Field(..., min_length=5, max_length=500, description="Mandatory justification for denying entry")


class VisitorCheckInRequest(BaseModel):
    """Payload for logging visitor arrival and gate ingress."""
    expected_exit_time: Optional[str] = Field(None)
    remarks: Optional[str] = Field("", max_length=255)


class VisitorCheckOutRequest(BaseModel):
    """Payload for logging visitor departure and gate egress."""
    remarks: Optional[str] = Field("", max_length=255)


class VisitorResponse(BaseModel):
    """Secure DTO for a visitor entry log (masks identity document for unauthorized users)."""
    id: int
    pass_number: str
    visitor_id: int
    name: str
    phone: str
    id_proof_type: str
    id_proof_number: str
    student_id: int
    student_name: str
    student_roll_no: str
    hostel_id: Optional[int] = None
    hostel_name: Optional[str] = None
    room_number: Optional[str] = None
    purpose: str
    approval_status: str
    status: str
    check_in_time: Optional[str] = None
    check_out_time: Optional[str] = None
    expected_exit_time: Optional[str] = None
    is_overdue: bool = False
    approved_by: Optional[int] = None
    approved_by_name: Optional[str] = None
    rejection_reason: Optional[str] = None
    remarks: Optional[str] = ""
    created_at: str


# ==========================================
# Phase 31: Advanced Visitor Management DTOs
# ==========================================

class VisitorCategoryCreate(BaseModel):
    category_code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    requires_host_approval: bool = True
    requires_id_verification: bool = True
    max_stay_hours: int = Field(8, ge=1, le=72)
    allowed_start_time: str = Field("08:00")
    allowed_end_time: str = Field("20:00")


class CampusGateCreate(BaseModel):
    gate_code: str = Field(..., min_length=2, max_length=20)
    gate_name: str = Field(..., min_length=2, max_length=100)
    gate_type: str = Field("Main_Gate", description="Main_Gate, Pedestrian_Turnstile, Vehicle_Gate, Service_Gate, Hostel_Gate")
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    is_vehicle_accessible: bool = False


class VisitorPreRegistrationCreate(BaseModel):
    host_type: str = Field(..., description="Student, Staff, Warden, Department")
    host_id: int = Field(..., gt=0)
    visitor_name: str = Field(..., min_length=2, max_length=100)
    visitor_phone: str = Field(..., min_length=7, max_length=20)
    visitor_email: Optional[str] = None
    visitor_category_id: Optional[int] = None
    organization: Optional[str] = None
    visit_purpose: str = Field(..., min_length=3, max_length=255)
    expected_arrival_time: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    expected_departure_time: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    visitor_count: int = Field(1, ge=1, le=50)
    vehicle_number: Optional[str] = None
    special_requirements: Optional[str] = None


class VisitorPreRegistrationApproval(BaseModel):
    remarks: Optional[str] = None


class VisitorPreRegistrationReject(BaseModel):
    reason: str = Field(..., min_length=3, max_length=500)


class VisitorPassIssueRequest(BaseModel):
    pre_reg_id: Optional[int] = None
    visitor_id: Optional[int] = None
    host_type: str = Field("Student")
    host_id: int
    category_id: Optional[int] = None
    hostel_id: Optional[int] = None
    allowed_zone: str = Field("General_Visitor_Lobby")
    valid_hours: int = Field(4, ge=1, le=24)
    is_single_entry: bool = True
    visitor_name: Optional[str] = None
    visitor_phone: Optional[str] = None
    id_proof_type: Optional[str] = "Aadhaar"
    id_proof_number: Optional[str] = None
    purpose: Optional[str] = "Visit"


class VisitorPassVerifyRequest(BaseModel):
    qr_token: Optional[str] = None
    pass_number: Optional[str] = None
    gate_id: int
    direction: str = Field("Entry", description="Entry or Exit")
    verification_method: str = Field("QR_Scan", description="QR_Scan, RFID_Tap, Manual_Desk, ANPR_Visual")


class VisitorIdVerificationCreate(BaseModel):
    visitor_id: int
    pass_id: Optional[int] = None
    id_document_type: str = Field("Aadhaar", description="Aadhaar, Passport, Driving_License, Voter_ID, College_ID, Other")
    id_document_number: str = Field(..., min_length=4, max_length=50)
    verification_status: str = Field("Verified", description="Verified, Pending, Rejected, Bypassed_Authorized")
    verification_remarks: Optional[str] = None


class GateMovementRecord(BaseModel):
    gate_id: int
    entity_type: str = Field(..., description="Visitor, Vehicle, Contractor, Delivery, Group_Attendee")
    entity_reference_id: int
    direction: str = Field(..., description="Entry, Exit")
    verification_method: str = Field("Manual_Desk", description="QR_Scan, RFID_Tap, Manual_Desk, ANPR_Visual")
    pass_id: Optional[int] = None
    entry_decision: str = Field("Allowed", description="Allowed, Denied")
    denial_reason: Optional[str] = None
    remarks: Optional[str] = None


class ParkingZoneCreate(BaseModel):
    zone_code: str
    zone_name: str
    zone_type: str = Field("Visitor_Parking", description="Visitor_Parking, Staff_Parking, Student_Parking, Commercial_Loading, Emergency_Only")
    total_slots: int = Field(10, ge=1)
    hostel_id: Optional[int] = None


class ParkingSlotCreate(BaseModel):
    slot_code: str
    parking_zone_id: int
    slot_type: str = Field("Standard", description="Standard, Accessible, VIP, EV_Charging, Emergency")


class GateVehicleCreate(BaseModel):
    registration_number: str
    vehicle_category: str = Field("Car", description="Two_Wheeler, Car, Bus, Delivery_Vehicle, Commercial_Vehicle, Service_Vehicle, Emergency_Vehicle")
    make_model: Optional[str] = None
    colour: Optional[str] = None
    driver_name: str
    driver_phone: str
    driver_license_number: Optional[str] = None
    visitor_id: Optional[int] = None
    employee_id: Optional[int] = None
    pass_id: Optional[int] = None
    purpose: str
    entry_gate_id: int
    parking_slot_id: Optional[int] = None


class ParkingAllocateRequest(BaseModel):
    parking_slot_id: int
    vehicle_id: int


class ParkingReleaseRequest(BaseModel):
    allocation_id: int


class ContractorOrgCreate(BaseModel):
    org_code: str
    name: str
    trade_category: str
    contact_person: str
    contact_phone: str
    contact_email: Optional[str] = None
    license_number: Optional[str] = None
    contract_reference: Optional[str] = None
    contract_start_date: Optional[str] = None
    contract_end_date: Optional[str] = None


class ContractorPersonnelCreate(BaseModel):
    contractor_org_id: int
    badge_number: str
    full_name: str
    phone: str
    id_document_type: str
    id_document_number: str
    trade_skill: str
    safety_briefing_date: Optional[str] = None
    police_verification_status: str = Field("Verified", description="Verified, Pending, Exempt")


class ContractorPermitCreate(BaseModel):
    contractor_org_id: int
    personnel_id: int
    work_order_id: Optional[int] = None
    authorized_areas: str
    supervising_employee_id: Optional[int] = None
    valid_from: str
    valid_until: str
    is_hazardous_work: bool = False
    safety_permit_reference: Optional[str] = None


class ContractorAttendanceRecord(BaseModel):
    personnel_id: int
    permit_id: int
    gate_id: int
    direction: str = Field("Entry", description="Entry or Exit")
    supervisor_signoff_user_id: Optional[int] = None


class DeliveryRecordCreate(BaseModel):
    courier_agency: str
    tracking_number: Optional[str] = None
    delivery_person_name: str
    delivery_person_phone: str
    recipient_type: str = Field("Student", description="Student, Staff")
    recipient_student_id: Optional[int] = None
    recipient_user_id: Optional[int] = None
    package_category: str = Field("Personal_Parcel", description="Electronics, Medicines, Documents_Books, Apparel, Perishable_Food, Personal_Parcel")
    entry_gate_id: int
    storage_location: str = "Gate_Security_Locker"


class DeliveryCollectRequest(BaseModel):
    collected_by_name: str
    collection_id_verified: bool = True
    remarks: Optional[str] = None


class VisitorRestrictionCreate(BaseModel):
    visitor_name: str
    phone: str
    id_number: Optional[str] = None
    restriction_scope: str = Field("Campus_Wide", description="Campus_Wide, Hostel_Specific, Night_Curfew_Only")
    hostel_id: Optional[int] = None
    reason_for_restriction: str
    severity: str = Field("Warning", description="Warning, Temporary_Denial, Indefinite_Bar")
    start_date: str
    end_date: Optional[str] = None
    review_date: Optional[str] = None


class GroupVisitCreate(BaseModel):
    event_title: str
    organizing_body: str
    lead_visitor_name: str
    lead_contact_phone: str
    venue_location: str
    scheduled_arrival: str
    scheduled_departure: str
    approved_headcount: int = Field(10, ge=1)
    attendees: Optional[List[Dict[str, str]]] = None


class EmergencySnapshotTrigger(BaseModel):
    reason: Optional[str] = "Routine Safety Audit"
