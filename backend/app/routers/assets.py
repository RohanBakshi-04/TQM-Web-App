"""
Fixed Asset, Equipment & Institutional Asset Lifecycle Management Router
Module 4.5
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, Path, status

from backend.app.services.auth_dependencies import get_current_user
from backend.app.models.asset_dto import (
    AssetCategoryCreate, AssetCategoryUpdate,
    FixedAssetCreate, FixedAssetUpdate, AssetCapitalizationDecision,
    AssetAssignmentCreate, AssetAssignmentReturn,
    AssetTransferRequest, AssetTransferReview, AssetTransferDispatch, AssetTransferReceive,
    AssetWarrantyCreate, AssetInsuranceCreate,
    AssetMaintenanceRecordCreate,
    AssetVerificationSessionCreate, AssetVerificationRecordItem,
    AssetDepreciationRunRequest,
    AssetDisposalRequest, AssetDisposalDecision,
    AssetIncidentReport, AssetIncidentUpdate,
    AssetReservationRequest, AssetReservationCheckOut, AssetReservationCheckIn
)
from backend.app.services.asset_service import AssetService

assets_router = APIRouter(prefix="/api/v1/assets", tags=["Fixed Assets & Equipment Management"])


# =========================================================================
# 1. Categories
# =========================================================================
@assets_router.get("/categories", response_model=List[Dict[str, Any]])
def list_categories(
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.list_asset_categories(is_active=is_active)


@assets_router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    payload: AssetCategoryCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.create_asset_category(payload)


@assets_router.get("/categories/{category_id}")
def get_category(
    category_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.get_asset_category(category_id)


# =========================================================================
# 2. Fixed Assets Register
# =========================================================================
@assets_router.get("", response_model=List[Dict[str, Any]])
def list_fixed_assets(
    category_id: Optional[int] = Query(None),
    classification: Optional[str] = Query(None),
    operational_status: Optional[str] = Query(None),
    asset_condition: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None),
    room_id: Optional[int] = Query(None),
    assigned_user_id: Optional[int] = Query(None),
    capitalization_status: Optional[str] = Query(None),
    is_reservable: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.list_fixed_assets(
        category_id=category_id,
        classification=classification,
        operational_status=operational_status,
        asset_condition=asset_condition,
        hostel_id=hostel_id,
        room_id=room_id,
        assigned_user_id=assigned_user_id,
        capitalization_status=capitalization_status,
        is_reservable=is_reservable,
        search=search
    )


@assets_router.post("", status_code=status.HTTP_201_CREATED)
def create_fixed_asset(
    payload: FixedAssetCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.create_fixed_asset(payload, current_user)


@assets_router.get("/dashboard")
def get_asset_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.get_asset_dashboard()


@assets_router.post("/from-procurement", status_code=status.HTTP_201_CREATED)
def register_asset_from_procurement(
    po_id: int = Query(...),
    grn_id: int = Query(...),
    item_name: str = Query(...),
    category_id: int = Query(...),
    classification: str = Query(...),
    serial_number: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.register_asset_from_procurement(
        po_id=po_id,
        grn_id=grn_id,
        item_name=item_name,
        category_id=category_id,
        classification=classification,
        serial_number=serial_number,
        current_user=current_user
    )


@assets_router.get("/{asset_id}")
def get_fixed_asset(
    asset_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.get_fixed_asset(asset_id)


@assets_router.post("/{asset_id}/capitalize")
def decide_capitalization(
    asset_id: int,
    payload: AssetCapitalizationDecision,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.asset_id = asset_id
    return AssetService.decide_capitalization(payload, current_user)


# =========================================================================
# 3. Assignments & Transfers
# =========================================================================
@assets_router.post("/{asset_id}/assignments")
def assign_asset(
    asset_id: int,
    payload: AssetAssignmentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.asset_id = asset_id
    return AssetService.assign_fixed_asset(payload, current_user)


@assets_router.post("/assignments/return")
def return_assigned_asset(
    payload: AssetAssignmentReturn,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.return_assigned_asset(payload, current_user)


@assets_router.post("/transfers", status_code=status.HTTP_201_CREATED)
def request_asset_transfer(
    payload: AssetTransferRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.request_asset_transfer(payload, current_user)


@assets_router.post("/transfers/{transfer_id}/review")
def review_asset_transfer(
    transfer_id: int,
    payload: AssetTransferReview,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.transfer_id = transfer_id
    return AssetService.review_asset_transfer(payload, current_user)


@assets_router.post("/transfers/{transfer_id}/dispatch")
def dispatch_asset_transfer(
    transfer_id: int,
    payload: AssetTransferDispatch,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.transfer_id = transfer_id
    return AssetService.dispatch_asset_transfer(payload, current_user)


@assets_router.post("/transfers/{transfer_id}/receive")
def receive_asset_transfer(
    transfer_id: int,
    payload: AssetTransferReceive,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.transfer_id = transfer_id
    return AssetService.receive_asset_transfer(payload, current_user)


# =========================================================================
# 4. Warranty & Insurance
# =========================================================================
@assets_router.post("/{asset_id}/warranties")
def add_asset_warranty(
    asset_id: int,
    payload: AssetWarrantyCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.asset_id = asset_id
    return AssetService.add_asset_warranty(payload, current_user)


@assets_router.post("/{asset_id}/insurances")
def add_asset_insurance(
    asset_id: int,
    payload: AssetInsuranceCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.asset_id = asset_id
    return AssetService.add_asset_insurance(payload, current_user)


# =========================================================================
# 5. Maintenance Records
# =========================================================================
@assets_router.post("/{asset_id}/maintenance")
def record_asset_maintenance(
    asset_id: int,
    payload: AssetMaintenanceRecordCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.asset_id = asset_id
    return AssetService.record_asset_maintenance(payload, current_user)


# =========================================================================
# 6. Physical Verification
# =========================================================================
@assets_router.post("/verifications/sessions", status_code=status.HTTP_201_CREATED)
def create_verification_session(
    payload: AssetVerificationSessionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.create_verification_session(payload, current_user)


@assets_router.post("/verifications/records")
def record_verification_audit_item(
    payload: AssetVerificationRecordItem,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.record_verification_audit_item(payload, current_user)


# =========================================================================
# 7. Depreciation & Valuation
# =========================================================================
@assets_router.post("/depreciation/calculate")
def calculate_depreciation(
    payload: AssetDepreciationRunRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.calculate_depreciation_for_period(payload, current_user)


# =========================================================================
# 8. Disposals
# =========================================================================
@assets_router.post("/disposals", status_code=status.HTTP_201_CREATED)
def request_asset_disposal(
    payload: AssetDisposalRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.request_asset_disposal(payload, current_user)


@assets_router.post("/disposals/{disposal_id}/decide")
def decide_asset_disposal(
    disposal_id: int,
    payload: AssetDisposalDecision,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.disposal_id = disposal_id
    return AssetService.decide_asset_disposal(payload, current_user)


# =========================================================================
# 9. Incidents (Lost/Stolen/Damaged)
# =========================================================================
@assets_router.post("/incidents", status_code=status.HTTP_201_CREATED)
def report_asset_incident(
    payload: AssetIncidentReport,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.report_asset_incident(payload, current_user)


@assets_router.put("/incidents/{incident_id}")
def update_asset_incident(
    incident_id: int,
    payload: AssetIncidentUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.incident_id = incident_id
    return AssetService.update_asset_incident(payload, current_user)


# =========================================================================
# 10. Reservations
# =========================================================================
@assets_router.post("/reservations", status_code=status.HTTP_201_CREATED)
def request_asset_reservation(
    payload: AssetReservationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return AssetService.request_asset_reservation(payload, current_user)


@assets_router.post("/reservations/{reservation_id}/checkout")
def checkout_asset_reservation(
    reservation_id: int,
    payload: AssetReservationCheckOut,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.reservation_id = reservation_id
    return AssetService.checkout_asset_reservation(payload, current_user)


@assets_router.post("/reservations/{reservation_id}/checkin")
def checkin_asset_reservation(
    reservation_id: int,
    payload: AssetReservationCheckIn,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.reservation_id = reservation_id
    return AssetService.checkin_asset_reservation(payload, current_user)
