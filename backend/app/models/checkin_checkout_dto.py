"""Pydantic DTOs for Phase 10: Student Check-In, Check-Out, Clearance & No-Dues Management."""

from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field


class CheckinCreate(BaseModel):
    student_id: Union[int, str] = Field(..., description="Student database ID or enrollment number")
    allocation_id: Optional[int] = Field(None, description="Active room allocation ID")
    scheduled_date: str = Field(..., description="Scheduled check-in date (YYYY-MM-DD)")
    checkin_type: str = Field("Scheduled", description="Scheduled, Walk-in, Early, Delayed")
    remarks: Optional[str] = Field("", description="Check-in initiation notes")


class CheckinVerificationItemUpdate(BaseModel):
    item_key: str = Field(..., description="Checklist item identifier")
    status: str = Field(..., description="Pending, Verified, Rejected, Not_Applicable")
    remarks: Optional[str] = Field("", description="Verification remarks")


class CheckinConfirmRequest(BaseModel):
    remarks: Optional[str] = Field("Physical check-in completed, key delivered.", description="Confirmation remarks")


class CheckoutCreate(BaseModel):
    student_id: Union[int, str] = Field(..., description="Student database ID or enrollment number")
    checkout_category: str = Field(
        "Permanent Hostel Departure",
        description="Permanent Hostel Departure, Temporary Approved Departure, Academic Year Completion, Graduation Departure, Student Withdrawal, Institution Transfer, Hostel Transfer, Administrative Departure"
    )
    requested_departure_date: str = Field(..., description="Requested departure date (YYYY-MM-DD)")
    expected_departure_date: str = Field(..., description="Expected departure date (YYYY-MM-DD)")
    reason: str = Field(..., description="Departure reason or explanation")
    remarks: Optional[str] = Field("", description="Additional notes")


class CheckoutReviewAction(BaseModel):
    action: str = Field(..., description="Approve_Review, Send_For_Clearance, Reject, Cancel")
    remarks: Optional[str] = Field("", description="Review rationale or rejection remarks")


class ClearanceItemUpdate(BaseModel):
    department: str = Field(..., description="Department: Hostel Administration, Finance and Accounts, Inventory and Assets, Library, IT Administration, Security")
    status: str = Field(..., description="Pending, Under Review, Blocked, Cleared, Rejected, Waived")
    pending_obligations: Optional[str] = Field(None, description="List of unreturned items or pending tasks")
    outstanding_dues: Optional[float] = Field(0.0, description="Outstanding dues in Rupees")
    remarks: Optional[str] = Field(None, description="Clearance remarks")
    waiver_justification: Optional[str] = Field(None, description="Mandatory rationale if status is Waived")


class ExitInspectionCreate(BaseModel):
    checkout_id: int = Field(..., description="Checkout request record ID")
    condition_assessment: str = Field(
        "No Damage",
        description="No Damage, Normal Wear and Tear, Damage Requiring Repair, Missing Property, Cleaning Required"
    )
    furniture_condition: str = Field("Good", description="Good, Minor Wear, Damaged, Missing")
    electrical_condition: str = Field("Good", description="Good, Faulty, Damaged")
    civil_sanitary_condition: str = Field("Good", description="Good, Leakage, Broken")
    cleanliness_status: str = Field("Clean", description="Clean, Satisfactory, Needs Deep Cleaning")
    keys_returned: bool = Field(True, description="Whether room and wardrobe keys were returned")
    damage_description: Optional[str] = Field(None, description="Detailed damages description if any")
    estimated_charge: Optional[float] = Field(0.0, description="Estimated repair/replacement charge in INR")
    approved_charge: Optional[float] = Field(0.0, description="Approved charge in INR")
    remarks: Optional[str] = Field("", description="Inspection notes")


class FinalCheckoutExecution(BaseModel):
    remarks: Optional[str] = Field("Final checkout executed, allocation vacated, and No-Dues certificate issued.", description="Final remarks")


class TemporaryDepartureCreate(BaseModel):
    student_id: Union[int, str] = Field(..., description="Student ID or enrollment")
    departure_type: str = Field("Approved Leave", description="Approved Leave, Outpass, Emergency Departure, Academic Fieldwork, Weekend Visit")
    departure_date: str = Field(..., description="Departure date (YYYY-MM-DD)")
    expected_return_date: str = Field(..., description="Expected return date (YYYY-MM-DD)")
    leave_request_id: Optional[int] = Field(None, description="Associated leave request ID if applicable")
    outpass_id: Optional[int] = Field(None, description="Associated outpass ID if applicable")
    remarks: Optional[str] = Field("", description="Departure remarks")


class TemporaryReturnConfirm(BaseModel):
    actual_return_date: Optional[str] = Field(None, description="Return date (defaults to today)")
    remarks: Optional[str] = Field("Student returned to hostel premises.", description="Return notes")
