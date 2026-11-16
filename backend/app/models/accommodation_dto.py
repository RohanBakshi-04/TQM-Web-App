"""Accommodation, Reservation, Transfer & Occupancy Data Transfer Objects (DTOs).

Phase 09: Enterprise Room Reservation, Transfer, Inspection & Occupancy Management.
Poka-Yoke: Defect-Proof Relational Validation & Overlap Prevention.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator


class ReservationCreate(BaseModel):
    """Payload to create a new room/bed reservation."""
    student_id: Union[int, str] = Field(..., description="Student ID or Enrollment Number")
    hostel_id: int = Field(..., gt=0, description="Hostel ID")
    room_id: int = Field(..., gt=0, description="Room ID")
    bed_id: int = Field(..., gt=0, description="Target Bed ID")
    reservation_category: str = Field(
        default="General",
        description="Category: New Admission, Returning Student, Temporary, Priority, Special Accommodation, General"
    )
    start_date: str = Field(..., description="Start Date (YYYY-MM-DD)")
    end_date: Optional[str] = Field(None, description="End Date (YYYY-MM-DD), optional for long-term")
    expiration_date: Optional[str] = Field(None, description="Reservation expiry date (YYYY-MM-DD)")
    priority: int = Field(default=3, ge=1, le=5, description="Priority rating (1=Highest, 5=Lowest)")
    notes: Optional[str] = Field(None, max_length=500, description="Reservation notes")

    @field_validator("reservation_category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        valid_cats = {
            "New Admission", "Returning Student", "Temporary", 
            "Priority", "Special Accommodation", "General"
        }
        if v not in valid_cats:
            raise ValueError(f"Invalid reservation category. Must be one of: {sorted(list(valid_cats))}")
        return v

    @field_validator("start_date")
    @classmethod
    def validate_start_date(cls, v: str) -> str:
        try:
            datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("start_date must be in YYYY-MM-DD format.")
        return v


class ReservationUpdate(BaseModel):
    """Payload to update an existing draft reservation."""
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    expiration_date: Optional[str] = None
    reservation_category: Optional[str] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    notes: Optional[str] = None


class ReservationReview(BaseModel):
    """Review action on a pending reservation."""
    decision: str = Field(..., description="'Approve', 'Confirm', or 'Reject'")
    remarks: Optional[str] = Field(None, max_length=500, description="Review remarks")
    rejection_reason: Optional[str] = Field(None, max_length=500, description="Mandatory if rejected")

    @field_validator("decision")
    @classmethod
    def validate_decision(cls, v: str) -> str:
        valid_decisions = {"Approve", "Confirm", "Reject"}
        if v.capitalize() not in valid_decisions and v not in valid_decisions:
            raise ValueError(f"Decision must be one of: {sorted(list(valid_decisions))}")
        return v.capitalize() if v.capitalize() in valid_decisions else v


class ReservationCancel(BaseModel):
    """Payload to cancel an active reservation."""
    cancellation_reason: str = Field(..., min_length=3, max_length=500, description="Formal reason for cancellation")


class ReservationResponse(BaseModel):
    """Detailed response model for a reservation."""
    id: int
    reservation_code: str
    student_id: int
    student_enrollment: Optional[str] = None
    student_name: Optional[str] = None
    hostel_id: int
    hostel_name: Optional[str] = None
    room_id: int
    room_number: Optional[str] = None
    bed_id: int
    bed_number: Optional[str] = None
    reservation_category: str
    start_date: str
    end_date: Optional[str] = None
    expiration_date: str
    status: str
    priority: int
    allocation_id: Optional[int] = None
    created_by_user_id: Optional[int] = None
    reviewed_by_user_id: Optional[int] = None
    reviewed_at: Optional[str] = None
    review_remarks: Optional[str] = None
    rejection_reason: Optional[str] = None
    cancellation_reason: Optional[str] = None
    notes: Optional[str] = None
    created_at: str
    updated_at: str


class AvailabilityCheckRequest(BaseModel):
    """Payload to check bed or room availability across date ranges."""
    bed_id: Optional[int] = None
    room_id: Optional[int] = None
    start_date: str
    end_date: Optional[str] = None


class AvailabilityCheckResponse(BaseModel):
    """Result of availability evaluation."""
    is_available: bool
    bed_id: Optional[int] = None
    room_id: Optional[int] = None
    operational_status: str
    conflicting_allocations: int
    conflicting_reservations: int
    details: List[str] = []


class TransferRequestCreate(BaseModel):
    """Payload to request an accommodation transfer."""
    student_id: Union[int, str] = Field(..., description="Student ID or Enrollment Number")
    to_bed_id: int = Field(..., gt=0, description="Destination Bed ID")
    transfer_type: str = Field(
        default="Room Change",
        description="Bed Change, Room Change, Building Transfer, Hostel Transfer, Campus Transfer"
    )
    category: str = Field(
        default="Student Preference",
        description="Medical requirement, Maintenance issue, Roommate conflict, Accessibility requirement, Administrative decision, Student preference"
    )
    reason: str = Field(..., min_length=5, max_length=500, description="Detailed transfer justification")
    priority: int = Field(default=3, ge=1, le=5, description="Priority rating (1=Highest, 5=Lowest)")
    requested_effective_date: Optional[str] = Field(None, description="Requested effective date (YYYY-MM-DD)")
    supporting_documents: Optional[str] = Field(None, description="Attachment reference or URL")


class TransferReviewAction(BaseModel):
    """Review decision on a transfer request."""
    action: str = Field(..., description="'Approve' or 'Reject'")
    remarks: Optional[str] = Field(None, max_length=500, description="Decision remarks")


class WaitlistEntryCreate(BaseModel):
    """Add student to accommodation waitlist."""
    student_id: Union[int, str] = Field(..., description="Student ID or Enrollment Number")
    hostel_id: int = Field(..., gt=0, description="Preferred Hostel ID")
    preferred_room_type: Optional[str] = Field(None, description="Preferred Room Type (Single, Double, Triple, Dormitory)")
    priority: int = Field(default=3, ge=1, le=5, description="Priority (1=High, 5=Normal)")
    notes: Optional[str] = Field(None, max_length=500)


class WaitlistOfferAction(BaseModel):
    """Offer an available bed to a waitlisted student."""
    offered_bed_id: int = Field(..., gt=0, description="Target Bed ID to offer")
    offer_expires_at: str = Field(..., description="Offer validity deadline (YYYY-MM-DD)")
    decision_notes: Optional[str] = Field(None, max_length=500)


class CheckinConfirmationCreate(BaseModel):
    """Confirm student physical checkin and activate bed occupancy."""
    allocation_id: int = Field(..., gt=0, description="Active Allocation ID")
    actual_checkin_date: Optional[str] = Field(None, description="Actual Check-in Date (YYYY-MM-DD)")
    inspection_id: Optional[int] = Field(None, description="Linked pre-occupancy inspection ID")
    remarks: Optional[str] = Field(None, max_length=500)
