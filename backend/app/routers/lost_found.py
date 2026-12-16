"""Lost & Found, Student Belongings & Personal Property Management Router.

Milestone: Module 4.15 — Lost & Found, Student Belongings & Personal Property Management (Phase 30)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Chain of Custody, Dispute Prevention & Secure Handover Accountability
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException

from backend.app.models.lost_found_dto import (
    LostFoundCategoryCreate, LostFoundCategoryUpdate,
    LostItemReportCreate, LostItemReportUpdate,
    FoundItemCreate, FoundItemUpdate,
    LostFoundMatchReview,
    CustodyTransferCreate,
    ItemClaimCreate, ItemClaimAction,
    ItemDisputeCreate, ItemDisputeResolve,
    ItemHandoverCreate,
    UnclaimedReviewCreate, UnclaimedReviewAction,
    StudentBelongingCreate, StudentBelongingUpdate,
    LostFoundSecurityEscalationCreate
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.lost_found_service import LostFoundService

router = APIRouter(prefix="/api/v1/lost-found", tags=["Lost & Found & Personal Property Management"])


# =============================================================================
# 1. CATEGORIES
# =============================================================================

@router.get("/categories", response_model=List[Dict[str, Any]])
def list_categories(
    category_type: Optional[str] = Query(None, description="Personal, Electronics, Common, Institutional, High_Value"),
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List lost & found item categories."""
    return LostFoundService.list_categories(category_type=category_type, is_active=is_active)


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    data: LostFoundCategoryCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Create a new item category (Admin only)."""
    return LostFoundService.create_category(data, current_user)


@router.put("/categories/{cat_id}")
def update_category(
    cat_id: int,
    data: LostFoundCategoryUpdate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Update item category."""
    return LostFoundService.update_category(cat_id, data, current_user)


# =============================================================================
# 2. DASHBOARD & OPERATIONAL REPORTS
# =============================================================================

@router.get("/dashboard/metrics")
def get_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Retrieve operational telemetry and recovery metrics."""
    return LostFoundService.get_dashboard_metrics()


@router.get("/reports/{report_name}")
def get_lost_found_report(
    report_name: str,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """Generate any of the 18 operational lost & found reports."""
    return LostFoundService.get_report_data(report_name)


# =============================================================================
# 3. LOST ITEM REPORTS
# =============================================================================

@router.post("/lost-reports", status_code=status.HTTP_201_CREATED)
def create_lost_report(
    data: LostItemReportCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit a report for lost personal belongings."""
    return LostFoundService.create_lost_report(data, current_user)


@router.get("/lost-reports", response_model=List[Dict[str, Any]])
def list_lost_reports(
    category_id: Optional[int] = Query(None),
    status_val: Optional[str] = Query(None, alias="status"),
    hostel_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List lost item reports with RBAC filtering."""
    return LostFoundService.list_lost_reports(
        category_id=category_id,
        status_val=status_val,
        hostel_id=hostel_id,
        search=search,
        current_user=current_user
    )


@router.get("/lost-reports/{report_id}")
def get_lost_report(
    report_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single lost item report."""
    return LostFoundService.get_lost_report(report_id, current_user)


@router.put("/lost-reports/{report_id}")
def update_lost_report(
    report_id: int,
    data: LostItemReportUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Update lost item report details."""
    return LostFoundService.update_lost_report(report_id, data, current_user)


# =============================================================================
# 4. FOUND ITEMS & SECURE CUSTODY REGISTRY
# =============================================================================

@router.post("/found-items", status_code=status.HTTP_201_CREATED)
def register_found_item(
    data: FoundItemCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Register a found item in institutional custody."""
    return LostFoundService.register_found_item(data, current_user)


@router.get("/found-items", response_model=List[Dict[str, Any]])
def list_found_items(
    category_id: Optional[int] = Query(None),
    status_val: Optional[str] = Query(None, alias="status"),
    hostel_id: Optional[int] = Query(None),
    is_high_value: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List found items with public privacy masking for students."""
    return LostFoundService.list_found_items(
        category_id=category_id,
        status_val=status_val,
        hostel_id=hostel_id,
        is_high_value=is_high_value,
        search=search,
        current_user=current_user
    )


@router.get("/found-items/{item_id}")
def get_found_item(
    item_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get found item details with role-based masking."""
    return LostFoundService.get_found_item(item_id, current_user)


@router.put("/found-items/{item_id}")
def update_found_item(
    item_id: int,
    data: FoundItemUpdate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Update found item details."""
    return LostFoundService.update_found_item(item_id, data, current_user)


@router.get("/found-items/qr/{qr_token}")
def get_found_item_by_qr(
    qr_token: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Look up found item custody record via scanned QR token."""
    return LostFoundService.get_found_item_by_qr(qr_token, current_user)


# =============================================================================
# 5. MATCHING ENGINE
# =============================================================================

@router.get("/matches", response_model=List[Dict[str, Any]])
def list_matches(
    lost_report_id: Optional[int] = Query(None),
    found_item_id: Optional[int] = Query(None),
    status_val: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """List advisory matches between lost reports and found items."""
    return LostFoundService.list_matches(lost_report_id, found_item_id, status_val)


@router.put("/matches/{match_id}/review")
def review_match(
    match_id: int,
    data: LostFoundMatchReview,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Review and action an advisory match (Confirmed, Rejected, Investigating)."""
    return LostFoundService.review_match(match_id, data, current_user)


# =============================================================================
# 6. CUSTODY TRANSFERS
# =============================================================================

@router.post("/custody/transfers", status_code=status.HTTP_201_CREATED)
def transfer_custody(
    data: CustodyTransferCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Record an item custody transfer between staff custodians/lockers."""
    return LostFoundService.transfer_custody(data, current_user)


@router.get("/found-items/{item_id}/custody-history")
def get_custody_history(
    item_id: int,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """View chain-of-custody transfer history for a found item."""
    return LostFoundService.get_custody_history(item_id)


# =============================================================================
# 7. CLAIMS & OWNERSHIP VERIFICATION
# =============================================================================

@router.post("/claims", status_code=status.HTTP_201_CREATED)
def submit_claim(
    data: ItemClaimCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit an ownership claim on a found item."""
    return LostFoundService.submit_claim(data, current_user)


@router.get("/claims", response_model=List[Dict[str, Any]])
def list_claims(
    found_item_id: Optional[int] = Query(None),
    status_val: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List ownership claims."""
    return LostFoundService.list_claims(found_item_id, status_val, current_user)


@router.get("/claims/{claim_id}")
def get_claim(
    claim_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get claim details."""
    return LostFoundService.get_claim(claim_id, current_user)


@router.put("/claims/{claim_id}/verify")
def verify_claim(
    claim_id: int,
    data: ItemClaimAction,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Verify and action an ownership claim (Enforces Maker-Checker SoD)."""
    return LostFoundService.verify_claim(claim_id, data, current_user)


# =============================================================================
# 8. DISPUTED OWNERSHIP
# =============================================================================

@router.post("/disputes", status_code=status.HTTP_201_CREATED)
def create_dispute(
    data: ItemDisputeCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Log an ownership dispute between competing claimants."""
    return LostFoundService.create_dispute(data, current_user)


@router.get("/disputes", response_model=List[Dict[str, Any]])
def list_disputes(
    found_item_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """List ownership disputes."""
    return LostFoundService.list_disputes(found_item_id)


@router.get("/disputes/{dispute_id}")
def get_dispute(
    dispute_id: int,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Get dispute investigation details."""
    return LostFoundService.get_dispute(dispute_id)


@router.put("/disputes/{dispute_id}/resolve")
def resolve_dispute(
    dispute_id: int,
    data: ItemDisputeResolve,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Resolve an ownership dispute or escalate."""
    return LostFoundService.resolve_dispute(dispute_id, data, current_user)


# =============================================================================
# 9. HANDOVERS & RELEASE CONFIRMATIONS
# =============================================================================

@router.post("/handovers", status_code=status.HTTP_201_CREATED)
def execute_handover(
    data: ItemHandoverCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Execute official item release and handover confirmation."""
    return LostFoundService.execute_handover(data, current_user)


@router.get("/handovers", response_model=List[Dict[str, Any]])
def list_handovers(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """List handover release records."""
    return LostFoundService.list_handovers()


@router.get("/handovers/{handover_id}")
def get_handover(
    handover_id: int,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Get handover release receipt details."""
    return LostFoundService.get_handover(handover_id)


# =============================================================================
# 10. UNCLAIMED PROPERTY MANAGEMENT
# =============================================================================

@router.post("/unclaimed/reviews", status_code=status.HTTP_201_CREATED)
def submit_unclaimed_review(
    data: UnclaimedReviewCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Submit an unclaimed property review."""
    return LostFoundService.submit_unclaimed_review(data, current_user)


@router.get("/unclaimed/reviews", response_model=List[Dict[str, Any]])
def list_unclaimed_reviews(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """List unclaimed property reviews."""
    return LostFoundService.list_unclaimed_reviews()


@router.get("/unclaimed/reviews/{review_id}")
def get_unclaimed_review(
    review_id: int,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Get single unclaimed review details."""
    return LostFoundService.get_unclaimed_review(review_id)


@router.put("/unclaimed/reviews/{review_id}/action")
def action_unclaimed_review(
    review_id: int,
    data: UnclaimedReviewAction,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Approve or execute unclaimed property disposal (Maker-Checker enforced)."""
    return LostFoundService.action_unclaimed_review(review_id, data, current_user)


# =============================================================================
# 11. STUDENT PERSONAL BELONGINGS VOLUNTARY REGISTRY
# =============================================================================

@router.post("/belongings", status_code=status.HTTP_201_CREATED)
def register_belonging(
    data: StudentBelongingCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Register student personal property for voluntary identification."""
    return LostFoundService.register_belonging(data, current_user)


@router.get("/belongings", response_model=List[Dict[str, Any]])
def list_belongings(
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List registered student belongings."""
    return LostFoundService.list_belongings(student_id, current_user)


@router.get("/belongings/{bel_id}")
def get_belonging(
    bel_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single registered belonging record."""
    return LostFoundService.get_belonging(bel_id, current_user)


@router.put("/belongings/{bel_id}")
def update_belonging(
    bel_id: int,
    data: StudentBelongingUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Update registered personal belonging."""
    return LostFoundService.update_belonging(bel_id, data, current_user)


# =============================================================================
# 12. SECURITY INCIDENT ESCALATION
# =============================================================================

@router.post("/escalate-security/{item_type}/{item_id}", status_code=status.HTTP_201_CREATED)
def escalate_to_security(
    item_type: str,
    item_id: int,
    data: LostFoundSecurityEscalationCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Escalate a lost or found case to a formal security incident."""
    return LostFoundService.escalate_to_security(item_type, item_id, data, current_user)
