"""Laundry Management and QR-Based Tracking REST API Router (Module 4.8 / Phase 23).
Enterprise Edition v2.4.0 - Prompt 23/60.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.laundry_dto import (
    LaundryServiceCreateDTO, LaundryServiceUpdateDTO,
    LaundryOrderCreateDTO, LaundryOrderIntakeDTO, LaundryOrderUpdateDTO,
    LaundryQRGenerateDTO, LaundryScanEventDTO,
    LaundryBatchCreateDTO, LaundryBatchUpdateDTO,
    LaundryQualityInspectionDTO,
    LaundryDeliveryCreateDTO,
    LaundryExceptionCaseCreateDTO, LaundryExceptionCaseUpdateDTO,
    LaundryInvoiceCreateDTO, LaundryInvoiceUpdateDTO,
    LaundryEquipmentAssignmentCreateDTO, LaundryEquipmentCheckinDTO,
    LaundryMaterialRequestDTO, LaundryMaterialIssueDTO, LaundryMaterialReturnDTO,
    LaundrySLAPolicyCreateDTO, LaundrySLAPolicyUpdateDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services import laundry_service

router = APIRouter(prefix="/api/v1/laundry", tags=["Laundry & QR Tracking Management"])


# =============================================================================
# 1. Laundry Services & Pricing
# =============================================================================

@router.get("/services", response_model=List[Dict[str, Any]])
def list_services(
    category: Optional[str] = Query(None),
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return laundry_service.list_services(category=category, active_only=active_only)


@router.get("/services/{id}")
def get_service(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return laundry_service.get_service(id)


@router.post("/services", status_code=status.HTTP_201_CREATED)
def create_service(
    payload: LaundryServiceCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    return laundry_service.create_service(payload, current_user["id"])


@router.put("/services/{id}")
def update_service(
    id: int,
    payload: LaundryServiceUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    return laundry_service.update_service(id, payload, current_user["id"])


# =============================================================================
# 2. Laundry Orders & Tracking
# =============================================================================

@router.get("/orders")
def list_orders(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None),
    priority: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    # Students can only view their own orders unless administrative role
    if current_user.get("role") == "student":
        student_id = current_user.get("student_id") or current_user.get("id")
    return laundry_service.list_orders(
        student_id=student_id,
        status=status,
        hostel_id=hostel_id,
        priority=priority,
        limit=limit,
        offset=offset
    )


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: LaundryOrderCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff", "student"))
) -> Dict[str, Any]:
    # If student, ensure creating for self
    if current_user.get("role") == "student":
        student_id = current_user.get("student_id") or current_user.get("id")
        if payload.student_id != student_id:
            payload.student_id = student_id
    return laundry_service.create_order(payload, current_user["id"])


@router.get("/orders/{id}")
def get_order(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return laundry_service.get_order_details(id)


@router.post("/orders/{id}/intake")
def intake_order(
    id: int,
    payload: LaundryOrderIntakeDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.intake_order(id, payload, current_user["id"])


@router.put("/orders/{id}/status")
def update_order_status(
    id: int,
    status: str = Query(...),
    notes: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.update_order_status(id, status, current_user["id"], notes=notes)


@router.post("/orders/{id}/cancel")
def cancel_order(
    id: int,
    reason: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "student"))
) -> Dict[str, Any]:
    return laundry_service.cancel_order(id, current_user["id"], reason=reason)


# =============================================================================
# 3. QR Identifiers & Scan Events
# =============================================================================

@router.post("/qr/generate", status_code=status.HTTP_201_CREATED)
def generate_qr(
    payload: LaundryQRGenerateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.generate_qr_token(payload.entity_type, payload.entity_id, payload.label_text, current_user["id"])


@router.get("/qr/{qr_token}")
def get_qr_info(
    qr_token: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return laundry_service.get_qr_info(qr_token)


@router.post("/qr/scan")
def process_scan(
    payload: LaundryScanEventDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.process_scan_event(payload, current_user["id"])


# =============================================================================
# 4. Processing Batches
# =============================================================================

@router.get("/batches")
def list_batches(
    station: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.list_batches(station=station, status=status, limit=limit, offset=offset)


@router.post("/batches", status_code=status.HTTP_201_CREATED)
def create_batch(
    payload: LaundryBatchCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.create_batch(payload, current_user["id"])


@router.get("/batches/{id}")
def get_batch(
    id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.get_batch_details(id)


@router.put("/batches/{id}")
def update_batch(
    id: int,
    payload: LaundryBatchUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.update_batch(id, payload, current_user["id"])


# =============================================================================
# 5. Quality Inspections
# =============================================================================

@router.get("/inspections")
def list_inspections(
    order_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> List[Dict[str, Any]]:
    return laundry_service.list_inspections(order_id=order_id, limit=limit, offset=offset)


@router.post("/inspections", status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: LaundryQualityInspectionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.create_quality_inspection(payload, current_user["id"])


# =============================================================================
# 6. Deliveries
# =============================================================================

@router.get("/deliveries")
def list_deliveries(
    student_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    if current_user.get("role") == "student":
        student_id = current_user.get("student_id") or current_user.get("id")
    return laundry_service.list_deliveries(student_id=student_id, limit=limit, offset=offset)


@router.post("/deliveries", status_code=status.HTTP_201_CREATED)
def create_delivery(
    payload: LaundryDeliveryCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.create_delivery(payload, current_user["id"])


# =============================================================================
# 7. Exception Cases & Lost/Damaged
# =============================================================================

@router.get("/exceptions")
def list_exceptions(
    status: Optional[str] = Query(None),
    student_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    if current_user.get("role") == "student":
        student_id = current_user.get("student_id") or current_user.get("id")
    return laundry_service.list_exceptions(status=status, student_id=student_id, limit=limit, offset=offset)


@router.post("/exceptions", status_code=status.HTTP_201_CREATED)
def create_exception(
    payload: LaundryExceptionCaseCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "student"))
) -> Dict[str, Any]:
    return laundry_service.create_exception_case(payload, current_user["id"])


@router.put("/exceptions/{id}")
def update_exception(
    id: int,
    payload: LaundryExceptionCaseUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return laundry_service.update_exception_case(id, payload, current_user["id"])


# =============================================================================
# 8. Invoices & Billing
# =============================================================================

@router.get("/invoices")
def list_invoices(
    student_id: Optional[int] = Query(None),
    payment_status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    if current_user.get("role") == "student":
        student_id = current_user.get("student_id") or current_user.get("id")
    return laundry_service.list_invoices(student_id=student_id, payment_status=payment_status, limit=limit, offset=offset)


@router.post("/invoices", status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: LaundryInvoiceCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.create_invoice(payload, current_user["id"])


@router.get("/invoices/{id}")
def get_invoice(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return laundry_service.get_invoice(id)


@router.put("/invoices/{id}/payment")
def update_invoice_payment(
    id: int,
    payload: LaundryInvoiceUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    return laundry_service.update_invoice_payment(id, payload, current_user["id"])


# =============================================================================
# 9. Equipment & Machinery
# =============================================================================

@router.get("/equipment/assignments")
def list_equipment_assignments(
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> List[Dict[str, Any]]:
    return laundry_service.list_equipment_assignments(status=status, limit=limit, offset=offset)


@router.post("/equipment/assignments", status_code=status.HTTP_201_CREATED)
def assign_equipment(
    payload: LaundryEquipmentAssignmentCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.assign_equipment(payload, current_user["id"])


@router.post("/equipment/assignments/{id}/checkin")
def checkin_equipment(
    id: int,
    payload: LaundryEquipmentCheckinDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.checkin_equipment(id, payload, current_user["id"])


# =============================================================================
# 10. Materials & Inventory
# =============================================================================

@router.get("/materials")
def list_materials(
    order_id: Optional[int] = Query(None),
    batch_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> List[Dict[str, Any]]:
    return laundry_service.list_materials(order_id=order_id, batch_id=batch_id)


@router.post("/materials/request", status_code=status.HTTP_201_CREATED)
def request_material(
    payload: LaundryMaterialRequestDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.request_material(payload, current_user["id"])


@router.post("/materials/{id}/issue")
def issue_material(
    id: int,
    payload: LaundryMaterialIssueDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    return laundry_service.issue_material(id, payload, current_user["id"])


@router.post("/materials/{id}/return")
def return_material(
    id: int,
    payload: LaundryMaterialReturnDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.return_material(id, payload, current_user["id"])


# =============================================================================
# 11. SLA Policies
# =============================================================================

@router.get("/sla/policies")
def list_sla_policies(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return laundry_service.list_sla_policies()


@router.post("/sla/policies", status_code=status.HTTP_201_CREATED)
def create_sla_policy(
    payload: LaundrySLAPolicyCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    return laundry_service.create_sla_policy(payload, current_user["id"])


@router.put("/sla/policies/{id}")
def update_sla_policy(
    id: int,
    payload: LaundrySLAPolicyUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    return laundry_service.update_sla_policy(id, payload, current_user["id"])


# =============================================================================
# 12. Dashboard & Analytics
# =============================================================================

@router.get("/dashboard")
def get_dashboard(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "laundry_staff"))
) -> Dict[str, Any]:
    return laundry_service.get_laundry_dashboard_kpis()
