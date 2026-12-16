"""
FastAPI Router for Phase 19: Procurement, Vendor & Purchase Order Management
Module 4.4
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional, List, Dict, Any

from backend.app.models.procurement_dto import (
    VendorCreate, VendorUpdate, VendorDocumentCreate, VendorVerificationAction,
    ProcurementCategoryCreate,
    PurchaseRequisitionCreate, PurchaseRequisitionReview,
    RFQCreate, RFQVendorInvite,
    VendorQuotationCreate, QuotationEvaluationCreate,
    PurchaseOrderCreateFromRequisition, PurchaseOrderDecision, PurchaseOrderAmendmentCreate,
    GoodsReceiptCreate, QualityInspectionCreate,
    PurchaseReturnCreate, PurchaseReturnCreditNote,
    VendorContractCreate,
    VendorPerformanceReviewCreate
)
from backend.app.services.procurement_service import ProcurementService
from backend.app.services.auth_dependencies import get_current_user, require_roles

router = APIRouter(
    prefix="/api/v1/procurement",
    tags=["Procurement & Vendor Management"],
    dependencies=[Depends(require_roles(
        "super_admin", "hostel_admin", "institutional_admin",
        "procurement_manager", "inventory_manager", "accountant",
        "auditor", "mess_manager", "head_chef"
    ))],
)


# =====================================================================
# 1. Vendor Master Endpoints
# =====================================================================
@router.get("/vendors")
def list_vendors(status: Optional[str] = None, search: Optional[str] = None):
    """List vendors with optional status filter and search query."""
    return ProcurementService.list_vendors(status, search)


@router.post("/vendors", status_code=status.HTTP_201_CREATED)
def create_vendor(payload: VendorCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Register a new vendor with duplicate check."""
    try:
        return ProcurementService.create_vendor(payload, current_user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/vendors/{supplier_id}")
def get_vendor(supplier_id: int):
    """Get complete vendor profile, documents, and performance records."""
    return ProcurementService.get_vendor(supplier_id)


@router.put("/vendors/{supplier_id}")
def update_vendor(supplier_id: int, payload: VendorUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Update vendor master information."""
    return ProcurementService.update_vendor(supplier_id, payload, current_user)


@router.post("/vendors/documents", status_code=status.HTTP_201_CREATED)
def upload_vendor_document(payload: VendorDocumentCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Upload verification document for vendor."""
    return ProcurementService.upload_vendor_document(payload, current_user)


@router.post("/vendors/verify")
def verify_vendor(payload: VendorVerificationAction, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Perform formal verification and status update for vendor."""
    return ProcurementService.verify_vendor(payload, current_user)


# =====================================================================
# 2. Procurement Categories Endpoints
# =====================================================================
@router.get("/categories")
def list_procurement_categories():
    """List active procurement categories."""
    return ProcurementService.list_procurement_categories()


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_procurement_category(payload: ProcurementCategoryCreate):
    """Create a new procurement category."""
    return ProcurementService.create_procurement_category(payload)


# =====================================================================
# 3. Purchase Requisitions Endpoints
# =====================================================================
@router.get("/requisitions")
def list_purchase_requisitions(status: Optional[str] = None, department_id: Optional[int] = None):
    """List purchase requisitions."""
    return ProcurementService.list_purchase_requisitions(status, department_id)


@router.post("/requisitions", status_code=status.HTTP_201_CREATED)
def create_purchase_requisition(payload: PurchaseRequisitionCreate):
    """Create and submit a purchase requisition."""
    try:
        return ProcurementService.create_purchase_requisition(payload, {"id": payload.requesting_user_id})
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/requisitions/{requisition_id}")
def get_purchase_requisition(requisition_id: int):
    """Get purchase requisition details and line items."""
    return ProcurementService.get_purchase_requisition(requisition_id)


@router.post("/requisitions/review")
def review_purchase_requisition(payload: PurchaseRequisitionReview):
    """Maker-Checker multi-stage review for purchase requisition."""
    try:
        return ProcurementService.review_purchase_requisition(payload, {"id": payload.reviewer_user_id})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 4. Request for Quotations (RFQ) Endpoints
# =====================================================================
@router.get("/rfqs")
def list_rfqs(status: Optional[str] = None):
    """List requests for quotations."""
    return ProcurementService.list_rfqs(status)


@router.post("/rfqs", status_code=status.HTTP_201_CREATED)
def create_rfq(payload: RFQCreate):
    """Create and publish an RFQ."""
    return ProcurementService.create_rfq(payload, {"id": payload.created_by_user_id})


@router.get("/rfqs/{rfq_id}")
def get_rfq(rfq_id: int):
    """Get RFQ details, invitations, and received bids."""
    return ProcurementService.get_rfq(rfq_id)


@router.post("/rfqs/invite")
def invite_vendors_to_rfq(payload: RFQVendorInvite, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Invite suppliers to an active RFQ."""
    return ProcurementService.invite_vendors_to_rfq(payload, current_user)


@router.get("/rfqs/{rfq_id}/comparison")
def get_quotation_comparison(rfq_id: int):
    """Get comparative quotation evaluation matrix for an RFQ."""
    return ProcurementService.get_quotation_comparison(rfq_id)


# =====================================================================
# 5. Vendor Quotations Endpoints
# =====================================================================
@router.post("/quotations", status_code=status.HTTP_201_CREATED)
def submit_vendor_quotation(payload: VendorQuotationCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Submit vendor quotation for an RFQ."""
    return ProcurementService.submit_vendor_quotation(payload, current_user)


@router.post("/quotations/evaluate")
def evaluate_quotations(payload: QuotationEvaluationCreate):
    """Evaluate and award quotation for an RFQ."""
    return ProcurementService.evaluate_quotations(payload, {"id": payload.evaluator_user_id})


# =====================================================================
# 6. Purchase Orders Endpoints
# =====================================================================
@router.get("/purchase-orders")
def list_purchase_orders(status: Optional[str] = None, supplier_id: Optional[int] = None):
    """List purchase orders."""
    return ProcurementService.list_purchase_orders(status, supplier_id)


@router.post("/purchase-orders/from-requisition", status_code=status.HTTP_201_CREATED)
def create_purchase_order_from_requisition(payload: PurchaseOrderCreateFromRequisition):
    """Generate PO from approved requisition and update budget commitment."""
    return ProcurementService.create_purchase_order_from_requisition(payload, {"id": payload.created_by_user_id})


@router.get("/purchase-orders/{po_id}")
def get_purchase_order(po_id: int):
    """Get purchase order details and fulfillment tracking."""
    return ProcurementService.get_purchase_order(po_id)


@router.post("/purchase-orders/decision")
def decide_purchase_order(payload: PurchaseOrderDecision):
    """Approve or cancel purchase order and sync budget commitments."""
    return ProcurementService.decide_purchase_order(payload, {"id": payload.approved_by_user_id})


@router.post("/purchase-orders/amend", status_code=status.HTTP_201_CREATED)
def create_po_amendment(payload: PurchaseOrderAmendmentCreate):
    """Record purchase order amendment with versioning."""
    return ProcurementService.create_po_amendment(payload, {"id": payload.requested_by_user_id})


# =====================================================================
# 7. Goods Receipt Notes (GRN) & Quality Inspection Endpoints
# =====================================================================
@router.post("/goods-receipts", status_code=status.HTTP_201_CREATED)
def create_goods_receipt(payload: GoodsReceiptCreate):
    """Create goods receipt note (GRN)."""
    return ProcurementService.create_goods_receipt(payload, {"id": payload.received_by_user_id})


@router.post("/goods-receipts/inspect")
def execute_quality_inspection(payload: QualityInspectionCreate):
    """Perform quality inspection and update inventory stock for accepted goods."""
    return ProcurementService.execute_quality_inspection(payload, {"id": payload.inspector_user_id})


# =====================================================================
# 8. Purchase Returns Endpoints
# =====================================================================
@router.post("/returns", status_code=status.HTTP_201_CREATED)
def create_purchase_return(payload: PurchaseReturnCreate):
    """Record purchase return and deduct returned quantities from inventory."""
    return ProcurementService.create_purchase_return(payload, {"id": payload.processed_by_user_id})


@router.post("/returns/settle-credit-note")
def settle_purchase_return_credit_note(payload: PurchaseReturnCreditNote):
    """Settle purchase return with vendor credit note."""
    return ProcurementService.settle_purchase_return_credit_note(payload, {"id": payload.approved_by_user_id})


# =====================================================================
# 9. Vendor Contracts Endpoints
# =====================================================================
@router.get("/contracts")
def list_vendor_contracts(supplier_id: Optional[int] = None, status: Optional[str] = None):
    """List vendor contracts and rate agreements."""
    return ProcurementService.list_vendor_contracts(supplier_id, status)


@router.post("/contracts", status_code=status.HTTP_201_CREATED)
def create_vendor_contract(payload: VendorContractCreate):
    """Create vendor contract or rate agreement."""
    return ProcurementService.create_vendor_contract(payload, {"id": payload.approved_by_user_id})


# =====================================================================
# 10. Vendor Performance Reviews Endpoints
# =====================================================================
@router.get("/performance")
def list_vendor_performance_reviews(supplier_id: Optional[int] = None):
    """List vendor performance evaluation reviews."""
    return ProcurementService.list_vendor_performance_reviews(supplier_id)


@router.post("/performance", status_code=status.HTTP_201_CREATED)
def create_vendor_performance_review(payload: VendorPerformanceReviewCreate):
    """Record periodic vendor evaluation and update vendor star rating."""
    return ProcurementService.create_vendor_performance_review(payload, {"id": payload.reviewer_user_id})


# =====================================================================
# 11. Dashboard & Reports Endpoints
# =====================================================================
@router.get("/dashboard")
def get_procurement_dashboard():
    """Get procurement executive metrics and counts."""
    return ProcurementService.get_procurement_dashboard()
