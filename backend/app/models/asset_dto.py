"""
Fixed Asset, Equipment & Institutional Asset Lifecycle Management DTOs
Module 4.5
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# =========================================================================
# 1. Asset Category DTOs
# =========================================================================
class AssetCategoryCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=150)
    classification: str = Field(..., description="Classification category")
    depreciation_method: str = Field("Straight_Line", description="Straight_Line, Written_Down_Value, None")
    default_useful_life_years: float = Field(5.0, gt=0)
    default_salvage_value_pct: float = Field(5.0, ge=0, lt=100)
    gl_asset_account_id: Optional[int] = None
    gl_depreciation_account_id: Optional[int] = None
    gl_accumulated_depreciation_account_id: Optional[int] = None


class AssetCategoryUpdate(BaseModel):
    name: Optional[str] = None
    classification: Optional[str] = None
    depreciation_method: Optional[str] = None
    default_useful_life_years: Optional[float] = None
    default_salvage_value_pct: Optional[float] = None
    gl_asset_account_id: Optional[int] = None
    gl_depreciation_account_id: Optional[int] = None
    gl_accumulated_depreciation_account_id: Optional[int] = None
    is_active: Optional[bool] = None


# =========================================================================
# 2. Fixed Asset Register DTOs
# =========================================================================
class FixedAssetCreate(BaseModel):
    asset_tag: Optional[str] = Field(None, description="Auto-generated if not provided")
    name: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = ""
    category_id: int
    subcategory: Optional[str] = ""
    classification: str = Field(..., description="Classification: Furniture, Electrical, IT_Hardware, etc.")
    manufacturer: Optional[str] = ""
    model_number: Optional[str] = ""
    serial_number: Optional[str] = ""
    barcode: Optional[str] = ""
    acquisition_date: str = Field(..., description="YYYY-MM-DD")
    acquisition_cost_paise: int = Field(..., ge=0)
    installation_cost_paise: int = Field(0, ge=0)
    asset_condition: str = Field("Good", description="New, Excellent, Good, Fair, Damaged, Under_Repair, etc.")
    operational_status: str = Field("Available", description="Available, Assigned, In_Use, Under_Maintenance, etc.")
    ownership_status: str = Field("Owned", description="Owned, Leased, Rented, Donated, Grant_Funded")
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    building_id: Optional[int] = None
    floor: Optional[int] = None
    room_id: Optional[int] = None
    department_id: Optional[int] = None
    assigned_to_user_id: Optional[int] = None
    supplier_id: Optional[int] = None
    po_id: Optional[int] = None
    invoice_id: Optional[int] = None
    grn_id: Optional[int] = None
    is_reservable: bool = False
    created_by_user_id: int


class FixedAssetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    subcategory: Optional[str] = None
    manufacturer: Optional[str] = None
    model_number: Optional[str] = None
    serial_number: Optional[str] = None
    barcode: Optional[str] = None
    asset_condition: Optional[str] = None
    operational_status: Optional[str] = None
    ownership_status: Optional[str] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    building_id: Optional[int] = None
    floor: Optional[int] = None
    room_id: Optional[int] = None
    department_id: Optional[int] = None
    assigned_to_user_id: Optional[int] = None
    is_reservable: Optional[bool] = None


class AssetCapitalizationDecision(BaseModel):
    asset_id: int
    decision: str = Field(..., description="Capitalized, Rejected")
    capitalization_date: Optional[str] = None
    depreciation_start_date: Optional[str] = None
    useful_life_years: Optional[float] = None
    salvage_value_paise: Optional[int] = None
    gl_asset_account_id: Optional[int] = None
    post_journal_voucher: bool = True
    approver_user_id: int
    remarks: Optional[str] = ""


# =========================================================================
# 3. Asset Assignment & Location DTOs
# =========================================================================
class AssetAssignmentCreate(BaseModel):
    asset_id: int
    assignment_type: str = Field(..., description="Location, Room, Department, Employee, Temporary")
    new_campus_id: Optional[int] = None
    new_hostel_id: Optional[int] = None
    new_building_id: Optional[int] = None
    new_floor: Optional[int] = None
    new_room_id: Optional[int] = None
    new_department_id: Optional[int] = None
    new_user_id: Optional[int] = None
    assigned_date: Optional[str] = None
    expected_return_date: Optional[str] = None
    assignment_reason: Optional[str] = ""
    assigned_by_user_id: int


class AssetAssignmentReturn(BaseModel):
    assignment_id: int
    return_date: Optional[str] = None
    asset_condition: str = Field("Good", description="Condition on return")
    return_remarks: Optional[str] = ""
    processed_by_user_id: int


# =========================================================================
# 4. Asset Transfer DTOs
# =========================================================================
class AssetTransferRequest(BaseModel):
    asset_id: int
    destination_hostel_id: Optional[int] = None
    destination_room_id: Optional[int] = None
    destination_custodian_id: Optional[int] = None
    transfer_reason: str = Field(..., min_length=5)
    condition_before_dispatch: str = "Good"
    requested_by_user_id: int


class AssetTransferReview(BaseModel):
    transfer_id: int
    action: str = Field(..., description="Approved, Rejected")
    approval_notes: Optional[str] = ""
    approver_user_id: int


class AssetTransferDispatch(BaseModel):
    transfer_id: int
    dispatch_date: Optional[str] = None
    dispatched_by_user_id: int
    notes: Optional[str] = ""


class AssetTransferReceive(BaseModel):
    transfer_id: int
    receiving_date: Optional[str] = None
    condition_on_receipt: str = Field(..., description="Condition observed at destination")
    receiving_remarks: Optional[str] = ""
    received_by_user_id: int


# =========================================================================
# 5. Warranty & Insurance DTOs
# =========================================================================
class AssetWarrantyCreate(BaseModel):
    asset_id: int
    provider_name: str = Field(..., min_length=2)
    contract_reference: Optional[str] = ""
    warranty_type: str = "Standard"
    start_date: str = Field(..., description="YYYY-MM-DD")
    expiry_date: str = Field(..., description="YYYY-MM-DD")
    terms_description: Optional[str] = ""
    service_contact_name: Optional[str] = ""
    service_contact_phone: Optional[str] = ""
    service_contact_email: Optional[str] = ""


class AssetInsuranceCreate(BaseModel):
    asset_id: int
    policy_number: str = Field(..., min_length=3)
    insurer_name: str = Field(..., min_length=2)
    coverage_type: str = "Comprehensive"
    insured_value_paise: int = Field(..., ge=0)
    annual_premium_paise: int = Field(0, ge=0)
    start_date: str = Field(..., description="YYYY-MM-DD")
    expiry_date: str = Field(..., description="YYYY-MM-DD")


class AssetInsuranceClaim(BaseModel):
    insurance_id: int
    claim_reference: str
    claim_amount_paise: int = Field(..., ge=0)
    incident_description: str
    filed_by_user_id: int


# =========================================================================
# 6. Asset Maintenance Record DTOs
# =========================================================================
class AssetMaintenanceRecordCreate(BaseModel):
    asset_id: int
    maintenance_task_id: Optional[int] = None
    maintenance_type: str = Field(..., description="Preventive, Corrective, Breakdown, Inspection, Calibration, Overhaul")
    performed_date: Optional[str] = None
    service_provider_vendor_id: Optional[int] = None
    technician_name: Optional[str] = ""
    work_performed: str = Field(..., min_length=5)
    parts_replaced_notes: Optional[str] = ""
    labor_cost_paise: int = 0
    parts_cost_paise: int = 0
    downtime_hours: float = 0.0
    operational_status_after: str = "Available"
    next_maintenance_due_date: Optional[str] = None
    logged_by_user_id: int


# =========================================================================
# 7. Asset Physical Verification DTOs
# =========================================================================
class AssetVerificationSessionCreate(BaseModel):
    title: str = Field(..., min_length=3)
    verification_type: str = Field("Annual", description="Annual, Quarterly, Monthly, Hostel_Level, Campus_Level, Department_Level, Risk_Based")
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    department_id: Optional[int] = None
    scheduled_start_date: str
    scheduled_end_date: str
    lead_verifier_user_id: int


class AssetVerificationRecordItem(BaseModel):
    session_id: int
    asset_id: int
    scanned_tag: Optional[str] = ""
    found_location_str: Optional[str] = ""
    found_custodian_id: Optional[int] = None
    condition_found: str = "Good"
    verification_outcome: str = Field(..., description="Verified, Location_Mismatch, Custodian_Mismatch, Condition_Mismatch, Missing, Damaged, Duplicate_Record, Pending_Investigation")
    notes: Optional[str] = ""
    verified_by_user_id: int


# =========================================================================
# 8. Depreciation & Valuation DTOs
# =========================================================================
class AssetDepreciationProfileCreate(BaseModel):
    asset_id: int
    depreciation_method: str = Field("Straight_Line", description="Straight_Line, Written_Down_Value, None")
    useful_life_years: float = Field(..., gt=0)
    salvage_value_paise: int = Field(0, ge=0)
    depreciation_frequency: str = Field("Monthly", description="Monthly, Quarterly, Annual")
    depreciation_start_date: str = Field(..., description="YYYY-MM-DD")
    gl_depreciation_expense_account_id: Optional[int] = None
    gl_accumulated_depreciation_account_id: Optional[int] = None


class AssetDepreciationRunRequest(BaseModel):
    fiscal_year: str = Field(..., description="e.g. 2026-2027")
    period_sequence: int = Field(..., ge=1, le=12)
    period_name: str = Field(..., description="e.g. Month 01 - Apr 2026")
    calculation_date: Optional[str] = None
    post_to_gl: bool = False
    approved_by_user_id: int


# =========================================================================
# 9. Asset Disposal DTOs
# =========================================================================
class AssetDisposalRequest(BaseModel):
    asset_id: int
    disposal_reason: str = Field(..., min_length=5)
    disposal_method: str = Field(..., description="Sale, Auction, Scrap, Donation, Write_Off, Lost_Stolen, Beyond_Repair, External_Transfer")
    disposal_proceeds_paise: int = Field(0, ge=0)
    buyer_recipient_name: Optional[str] = ""
    requested_by_user_id: int


class AssetDisposalDecision(BaseModel):
    disposal_id: int
    action: str = Field(..., description="Approved, Rejected")
    approval_remarks: Optional[str] = ""
    post_to_gl: bool = True
    approver_user_id: int


# =========================================================================
# 10. Asset Incidents DTOs
# =========================================================================
class AssetIncidentReport(BaseModel):
    asset_id: int
    incident_type: str = Field(..., description="Lost, Stolen, Accidental_Damage, Fire_Disaster, Misuse_Negligence, Unauthorized_Movement")
    incident_date: str = Field(..., description="YYYY-MM-DD")
    last_known_location: Optional[str] = ""
    assigned_custodian_id: Optional[int] = None
    description: str = Field(..., min_length=5)
    police_complaint_number: Optional[str] = ""
    insurance_policy_id: Optional[int] = None
    reported_by_user_id: int


class AssetIncidentUpdate(BaseModel):
    incident_id: int
    investigation_status: str = Field(..., description="Reported, Investigating, Recovered, Claim_Filed, Written_Off, Closed")
    investigator_notes: Optional[str] = ""
    final_decision: Optional[str] = ""
    resolver_user_id: int


# =========================================================================
# 11. Asset Reservation DTOs
# =========================================================================
class AssetReservationRequest(BaseModel):
    asset_id: int
    reserved_by_user_id: int
    purpose: str = Field(..., min_length=3)
    start_time: str
    end_time: str


class AssetReservationCheckOut(BaseModel):
    reservation_id: int
    condition_before_checkout: str = "Good"
    checked_out_by_user_id: int


class AssetReservationCheckIn(BaseModel):
    reservation_id: int
    condition_on_return: str = "Good"
    checked_in_by_user_id: int
    notes: Optional[str] = ""
