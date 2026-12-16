from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import List, Optional, Dict, Any

from backend.app.services.auth_dependencies import get_current_user
from backend.app.models.facility_dto import (
    PMScheduleCreateDTO, PMScheduleUpdateDTO, PMScheduleResponseDTO,
    RoomAssetAuditCreateDTO, RoomAssetAuditUpdateDTO, RoomAssetAuditResponseDTO,
    SparePartCreateDTO, SparePartResponseDTO,
    PartConsumptionCreateDTO, PartConsumptionResponseDTO,
    HousekeepingLogCreateDTO, HousekeepingInspectDTO, HousekeepingLogResponseDTO,
    RoomTurnaroundUpdateDTO, RoomTurnaroundResponseDTO,
    LaundryBatchCreateDTO, LaundryBatchUpdateStatusDTO, LaundryBatchResponseDTO,
    LinenInventoryUpdateDTO, LinenInventoryResponseDTO,
    CampusVehicleCreateDTO, CampusVehicleResponseDTO,
    TransportRouteCreateDTO, TransportRouteResponseDTO,
    TransportRequisitionCreateDTO, TransportRequisitionActionDTO, TransportRequisitionResponseDTO,
    SportsEquipmentCreateDTO, SportsEquipmentResponseDTO,
    SportsIssuanceCreateDTO, SportsIssuanceReturnDTO, SportsIssuanceResponseDTO,
    SportsBookingCreateDTO, SportsBookingResponseDTO
)
from backend.app.services import facility_service

router = APIRouter(prefix="/api/v1/facility", tags=["Facility Operations (M4.2)"])

# ============================================================================
# 1. MAINTENANCE & PREVENTIVE SCHEDULES
# ============================================================================

@router.post("/pm-schedules", response_model=PMScheduleResponseDTO, status_code=status.HTTP_201_CREATED)
def create_pm_schedule(dto: PMScheduleCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.create_pm_schedule(dto)

@router.put("/pm-schedules/{schedule_id}", response_model=PMScheduleResponseDTO)
def update_pm_schedule(schedule_id: int, dto: PMScheduleUpdateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.update_pm_schedule(schedule_id, dto)

@router.get("/pm-schedules", response_model=List[PMScheduleResponseDTO])
def list_pm_schedules(
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    return facility_service.list_pm_schedules(category=category, status=status)

@router.post("/room-asset-audits", response_model=RoomAssetAuditResponseDTO, status_code=status.HTTP_201_CREATED)
def record_room_asset_audit(dto: RoomAssetAuditCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.record_room_asset_audit(dto, auditor_id=current_user["id"])

@router.get("/room-asset-audits", response_model=List[RoomAssetAuditResponseDTO])
def list_room_asset_audits(room_id: Optional[int] = Query(None), current_user: dict = Depends(get_current_user)):
    return facility_service.list_room_asset_audits(room_id=room_id)

@router.get("/room-asset-audits/{audit_id}", response_model=RoomAssetAuditResponseDTO)
def get_room_asset_audit(audit_id: int, current_user: dict = Depends(get_current_user)):
    return facility_service.get_room_asset_audit(audit_id)

@router.put("/room-asset-audits/{audit_id}", response_model=RoomAssetAuditResponseDTO)
def update_room_asset_audit(audit_id: int, dto: RoomAssetAuditUpdateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.update_room_asset_audit(audit_id, dto, editor_id=current_user["id"])

@router.delete("/room-asset-audits/{audit_id}")
def delete_room_asset_audit(audit_id: int, current_user: dict = Depends(get_current_user)):
    return facility_service.delete_room_asset_audit(
        audit_id,
        deleter_id=current_user["id"],
        user_roles=current_user.get("roles", [])
    )

@router.post("/spare-parts", response_model=SparePartResponseDTO, status_code=status.HTTP_201_CREATED)
def add_spare_part(dto: SparePartCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.add_spare_part(dto)

@router.get("/spare-parts", response_model=List[SparePartResponseDTO])
def list_spare_parts(trade_category: Optional[str] = Query(None), current_user: dict = Depends(get_current_user)):
    return facility_service.list_spare_parts(trade_category=trade_category)

@router.post("/spare-parts/consume", response_model=PartConsumptionResponseDTO, status_code=status.HTTP_201_CREATED)
def record_part_consumption(dto: PartConsumptionCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.record_part_consumption(dto, recorded_by=current_user["id"])

# ============================================================================
# 2. HOUSEKEEPING & ROOM TURNAROUND
# ============================================================================

@router.post("/housekeeping/logs", response_model=HousekeepingLogResponseDTO, status_code=status.HTTP_201_CREATED)
def create_housekeeping_log(dto: HousekeepingLogCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.create_housekeeping_log(dto)

@router.post("/housekeeping/logs/{log_id}/inspect", response_model=HousekeepingLogResponseDTO)
def inspect_housekeeping_log(log_id: int, dto: HousekeepingInspectDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.inspect_housekeeping_log(log_id, dto, supervisor_id=current_user["id"])

@router.get("/housekeeping/logs", response_model=List[HousekeepingLogResponseDTO])
def list_housekeeping_logs(
    date: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    return facility_service.list_housekeeping_logs(date=date, status=status)

@router.post("/housekeeping/room-turnaround", response_model=RoomTurnaroundResponseDTO)
def update_room_turnaround(dto: RoomTurnaroundUpdateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.update_room_turnaround(dto, certified_by=current_user["id"])

@router.get("/housekeeping/room-turnaround", response_model=List[RoomTurnaroundResponseDTO])
def list_room_turnarounds(current_user: dict = Depends(get_current_user)):
    return facility_service.list_room_turnarounds()

# ============================================================================
# 3. LAUNDRY & LINEN
# ============================================================================

@router.post("/laundry/batches", response_model=LaundryBatchResponseDTO, status_code=status.HTTP_201_CREATED)
def create_laundry_batch(dto: LaundryBatchCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.create_laundry_batch(dto, staff_id=current_user["id"])

@router.patch("/laundry/batches/{batch_id}/status", response_model=LaundryBatchResponseDTO)
def update_laundry_batch_status(batch_id: int, dto: LaundryBatchUpdateStatusDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.update_laundry_batch_status(batch_id, dto, staff_id=current_user["id"])

@router.get("/laundry/batches", response_model=List[LaundryBatchResponseDTO])
def list_laundry_batches(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    return facility_service.list_laundry_batches(student_id=student_id, status=status)

@router.post("/laundry/linen-inventory", response_model=LinenInventoryResponseDTO)
def upsert_linen_inventory(dto: LinenInventoryUpdateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.upsert_linen_inventory(dto, auditor_id=current_user["id"])

@router.get("/laundry/linen-inventory", response_model=List[LinenInventoryResponseDTO])
def list_linen_inventory(hostel_id: Optional[int] = Query(None), current_user: dict = Depends(get_current_user)):
    return facility_service.list_linen_inventory(hostel_id=hostel_id)

# ============================================================================
# 4. TRANSPORT OPERATIONS
# ============================================================================

@router.post("/transport/vehicles", response_model=CampusVehicleResponseDTO, status_code=status.HTTP_201_CREATED)
def create_campus_vehicle(dto: CampusVehicleCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.create_campus_vehicle(dto)

@router.get("/transport/vehicles", response_model=List[CampusVehicleResponseDTO])
def list_campus_vehicles(current_user: dict = Depends(get_current_user)):
    return facility_service.list_campus_vehicles()

@router.post("/transport/routes", response_model=TransportRouteResponseDTO, status_code=status.HTTP_201_CREATED)
def create_transport_route(dto: TransportRouteCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.create_transport_route(dto)

@router.get("/transport/routes", response_model=List[TransportRouteResponseDTO])
def list_transport_routes(current_user: dict = Depends(get_current_user)):
    return facility_service.list_transport_routes()

@router.post("/transport/requisitions", response_model=TransportRequisitionResponseDTO, status_code=status.HTTP_201_CREATED)
def submit_transport_requisition(dto: TransportRequisitionCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.submit_transport_requisition(dto, requested_by=current_user["id"])

@router.post("/transport/requisitions/{req_id}/action", response_model=TransportRequisitionResponseDTO)
def action_transport_requisition(req_id: int, dto: TransportRequisitionActionDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.action_transport_requisition(req_id, dto, approver_id=current_user["id"])

@router.get("/transport/requisitions", response_model=List[TransportRequisitionResponseDTO])
def list_transport_requisitions(current_user: dict = Depends(get_current_user)):
    return facility_service.list_transport_requisitions()

# ============================================================================
# 5. SPORTS & RECREATION
# ============================================================================

@router.post("/sports/equipment", response_model=SportsEquipmentResponseDTO, status_code=status.HTTP_201_CREATED)
def create_sports_equipment(dto: SportsEquipmentCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.create_sports_equipment(dto)

@router.get("/sports/equipment", response_model=List[SportsEquipmentResponseDTO])
def list_sports_equipment(category: Optional[str] = Query(None), current_user: dict = Depends(get_current_user)):
    return facility_service.list_sports_equipment(category=category)

@router.post("/sports/issuances", response_model=SportsIssuanceResponseDTO, status_code=status.HTTP_201_CREATED)
def issue_sports_equipment(dto: SportsIssuanceCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.issue_sports_equipment(dto, issued_by=current_user["id"])

@router.post("/sports/issuances/{issuance_id}/return", response_model=SportsIssuanceResponseDTO)
def return_sports_equipment(issuance_id: int, dto: SportsIssuanceReturnDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.return_sports_equipment(issuance_id, dto, staff_id=current_user["id"])

@router.get("/sports/issuances", response_model=List[SportsIssuanceResponseDTO])
def list_sports_issuances(student_id: Optional[int] = Query(None), current_user: dict = Depends(get_current_user)):
    return facility_service.list_sports_issuances(student_id=student_id)

@router.post("/sports/bookings", response_model=SportsBookingResponseDTO, status_code=status.HTTP_201_CREATED)
def book_sports_facility(dto: SportsBookingCreateDTO, current_user: dict = Depends(get_current_user)):
    return facility_service.book_sports_facility(dto)

@router.get("/sports/bookings", response_model=List[SportsBookingResponseDTO])
def list_sports_facility_bookings(
    facility_name: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    return facility_service.list_sports_facility_bookings(facility_name=facility_name, date=date)
