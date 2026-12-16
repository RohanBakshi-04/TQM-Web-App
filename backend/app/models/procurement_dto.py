"""
Pydantic DTOs for Phase 19: Procurement, Vendor & Purchase Order Management
Module 4.4
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


# =====================================================================
# 1. Vendor Master & Document DTOs
# =====================================================================
class VendorCreate(BaseModel):
    name: str = Field(..., description="Legal vendor / supplier name")
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    category: str = Field(default="General Supplies", description="Primary supply category")
    business_type: str = Field(default="Proprietorship", description="Proprietorship, Partnership, Private Limited, Public Limited, LLP")
    pan_number: Optional[str] = None
    gstin: Optional[str] = None
    tax_classification: str = Field(default="Registered", description="Registered, Composition, Unregistered, Overseas")
    registration_number: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_holder: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_ifsc: Optional[str] = None
    bank_branch: Optional[str] = None
    payment_terms: str = Field(default="Net 30", description="Net 15, Net 30, Net 45, Immediate, Advance")
    credit_period_days: int = Field(default=30)
    onboarding_status: str = Field(default="Draft", description="Draft, Submitted, Under_Verification, Approved, Active, Suspended, Blacklisted, Archived")


class VendorUpdate(BaseModel):
    name: Optional[str] = None
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    category: Optional[str] = None
    business_type: Optional[str] = None
    pan_number: Optional[str] = None
    gstin: Optional[str] = None
    tax_classification: Optional[str] = None
    registration_number: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_holder: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_ifsc: Optional[str] = None
    bank_branch: Optional[str] = None
    payment_terms: Optional[str] = None
    credit_period_days: Optional[int] = None
    vendor_rating: Optional[float] = None
    onboarding_status: Optional[str] = None
    is_active: Optional[bool] = None


class VendorDocumentCreate(BaseModel):
    supplier_id: int
    document_type: str = Field(..., description="Business_Registration, PAN_Card, GST_Certificate, Cancelled_Cheque, MSME_Certificate")
    document_name: str
    document_url: str


class VendorVerificationAction(BaseModel):
    supplier_id: int
    verification_type: str = Field(..., description="Business, Tax_PAN_GST, Bank_Account, Onboarding_Approval")
    status: str = Field(..., description="Approved or Rejected")
    verification_method: str = Field(default="Manual_Document_Review", description="Manual_Document_Review, Government_Portal_Check, Bank_Penny_Drop")
    remarks: Optional[str] = None
    verified_by_user_id: int = 1


# =====================================================================
# 2. Procurement Categories DTOs
# =====================================================================
class ProcurementCategoryCreate(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    inventory_category_id: Optional[int] = None
    gl_expense_account_id: Optional[int] = None


# =====================================================================
# 3. Purchase Requisition DTOs
# =====================================================================
class PurchaseRequisitionItemDTO(BaseModel):
    item_id: Optional[int] = None
    item_name: str
    specifications: Optional[str] = None
    quantity_requested: float = Field(..., gt=0)
    unit_of_measure: str = "Unit"
    estimated_unit_price_paise: int = Field(default=0, ge=0)


class PurchaseRequisitionCreate(BaseModel):
    title: str
    description: Optional[str] = None
    requisition_type: str = Field(default="Operational", description="Stock_Replenishment, Operational, Maintenance, Capital, Emergency, Service")
    priority: str = Field(default="Medium", description="Low, Medium, High, Urgent")
    requesting_department_id: Optional[int] = None
    requesting_user_id: int = 1
    hostel_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    budget_category_id: Optional[int] = 4
    cost_centre_id: Optional[int] = 1
    required_by_date: Optional[str] = None
    justification: Optional[str] = None
    items: List[PurchaseRequisitionItemDTO]


class PurchaseRequisitionReview(BaseModel):
    requisition_id: int
    stage: str = Field(default="Department_Review", description="Department_Review, Finance_Budget_Review, Procurement_Review")
    action: str = Field(..., description="Approved, Rejected, Returned_For_Clarification")
    comments: Optional[str] = None
    reviewer_user_id: int = 1


# =====================================================================
# 4. Request for Quotations (RFQ) DTOs
# =====================================================================
class RFQCreate(BaseModel):
    title: str
    description: Optional[str] = None
    requisition_id: Optional[int] = None
    procurement_category_id: Optional[int] = None
    rfq_type: str = Field(default="Competitive", description="Single_Vendor, Multi_Vendor, Competitive, Direct_Purchase, Emergency")
    delivery_location: str = "Central Campus Stores"
    submission_deadline: str
    invited_supplier_ids: List[int] = []
    created_by_user_id: int = 1


class RFQVendorInvite(BaseModel):
    rfq_id: int
    supplier_ids: List[int]


# =====================================================================
# 5. Vendor Quotations & Evaluation DTOs
# =====================================================================
class VendorQuotationItemDTO(BaseModel):
    requisition_item_id: Optional[int] = None
    item_id: Optional[int] = None
    item_name: str
    quantity: float = Field(..., gt=0)
    unit_price_paise: int = Field(..., ge=0)
    tax_pct: float = Field(default=0.0)


class VendorQuotationCreate(BaseModel):
    rfq_id: int
    supplier_id: int
    submission_date: Optional[str] = None
    validity_date: str
    delivery_timeline_days: int = Field(default=7)
    payment_terms: str = Field(default="Net 30")
    warranty_terms: Optional[str] = None
    delivery_charges_paise: int = 0
    discount_paise: int = 0
    document_url: Optional[str] = None
    items: List[VendorQuotationItemDTO]


class QuotationEvaluationCreate(BaseModel):
    rfq_id: int
    selected_quotation_id: int
    evaluator_user_id: int = 1
    technical_score: float = Field(default=85.0, ge=0.0, le=100.0)
    commercial_score: float = Field(default=90.0, ge=0.0, le=100.0)
    selection_justification: str
    committee_notes: Optional[str] = None


# =====================================================================
# 6. Purchase Order & Amendment DTOs
# =====================================================================
class PurchaseOrderCreateFromRequisition(BaseModel):
    requisition_id: int
    supplier_id: int
    quotation_id: Optional[int] = None
    hostel_id: Optional[int] = 1
    expected_delivery_date: str
    delivery_address: str = "Main Campus Central Hostel Stores"
    payment_terms: str = "Net 30 days after inspection"
    terms_and_conditions: Optional[str] = "All items subject to quality inspection upon delivery."
    warranty_terms: Optional[str] = None
    created_by_user_id: int = 1


class PurchaseOrderDecision(BaseModel):
    po_id: int
    action: str = Field(..., description="Approved or Cancelled")
    approved_by_user_id: int = 1
    remarks: Optional[str] = None


class PurchaseOrderAmendmentCreate(BaseModel):
    po_id: int
    change_reason: str
    changes_json: str = Field(..., description="JSON serialized items/quantities changes")
    new_total_paise: int
    requested_by_user_id: int = 1


# =====================================================================
# 7. Goods Receipt Note (GRN) & Quality Inspection DTOs
# =====================================================================
class GoodsReceiptItemDTO(BaseModel):
    po_item_id: int
    item_id: Optional[int] = None
    item_name: str
    delivered_quantity: float = Field(..., ge=0)
    accepted_quantity: float = Field(..., ge=0)
    rejected_quantity: float = Field(default=0.0, ge=0)
    unit_price_paise: int
    rejection_reason: Optional[str] = None


class GoodsReceiptCreate(BaseModel):
    po_id: int
    receipt_date: Optional[str] = None
    delivery_challan_number: Optional[str] = None
    delivery_challan_date: Optional[str] = None
    received_by_user_id: int = 1
    hostel_id: Optional[int] = 1
    general_remarks: Optional[str] = None
    items: List[GoodsReceiptItemDTO]


class QualityInspectionCreate(BaseModel):
    grn_id: int
    inspector_user_id: int = 1
    defect_classification: str = Field(default="None", description="None, Minor, Major, Critical")
    action_taken: str = Field(default="Accepted", description="Accepted, Return_To_Vendor, Replacement_Requested, Credit_Note_Requested")
    checklist_results_json: Optional[str] = None
    inspector_notes: Optional[str] = None
    vendor_notified: bool = True


# =====================================================================
# 8. Purchase Return & Vendor Claim DTOs
# =====================================================================
class PurchaseReturnItemDTO(BaseModel):
    grn_item_id: Optional[int] = None
    item_id: Optional[int] = None
    item_name: str
    quantity_returned: float = Field(..., gt=0)
    unit_price_paise: int
    condition_notes: Optional[str] = None


class PurchaseReturnCreate(BaseModel):
    po_id: Optional[int] = None
    grn_id: Optional[int] = None
    supplier_id: int
    return_reason: str = Field(..., description="Damaged, Defective, Excess_Supply, Incorrect_Item, Expired, Warranty_Claim")
    processed_by_user_id: int = 1
    items: List[PurchaseReturnItemDTO]


class PurchaseReturnCreditNote(BaseModel):
    return_id: int
    credit_note_reference: str
    credit_note_amount_paise: int
    action_status: str = Field(default="Credit_Note_Received", description="Credit_Note_Received, Replaced, Refunded")
    approved_by_user_id: int = 1


# =====================================================================
# 9. Vendor Contracts & Rate Agreements DTOs
# =====================================================================
class VendorContractCreate(BaseModel):
    supplier_id: int
    title: str
    contract_type: str = Field(default="Rate_Agreement", description="Rate_Agreement, Annual_Maintenance, Fixed_Scope, Supply_Contract")
    start_date: str
    end_date: str
    total_contract_value_paise: int = 0
    payment_terms: str = "Net 30"
    sla_terms: Optional[str] = None
    renewal_conditions: Optional[str] = None
    document_url: Optional[str] = None
    approved_by_user_id: int = 1


# =====================================================================
# 10. Vendor Performance Review DTOs
# =====================================================================
class VendorPerformanceReviewCreate(BaseModel):
    supplier_id: int
    evaluation_period: str = Field(..., description="e.g. 2026-11 or 2026-Q3")
    timeliness_score: float = Field(default=95.0, ge=0.0, le=100.0)
    quality_score: float = Field(default=95.0, ge=0.0, le=100.0)
    quantity_accuracy_score: float = Field(default=100.0, ge=0.0, le=100.0)
    pricing_score: float = Field(default=90.0, ge=0.0, le=100.0)
    remarks: Optional[str] = None
    recommendation: str = Field(default="Preferred", description="Preferred, Acceptable, Probation, Suspension_Recommended")
    reviewer_user_id: int = 1
