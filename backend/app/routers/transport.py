"""Transport, Vehicle, Driver, Route & GPS Management REST API Router.
Enterprise Edition v2.4.0 - Prompt 25/60 (Module 4.10).
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.transport_dto import (
    TransportServiceCreateDTO, TransportServiceUpdateDTO,
    TransportVehicleCreateDTO, TransportVehicleUpdateDTO,
    TransportDriverCreateDTO, TransportDriverUpdateDTO, TransportDriverVerifyDTO,
    TransportAttendantCreateDTO,
    TransportFleetRouteCreateDTO, TransportFleetRouteUpdateDTO,
    TransportStudentAllocationCreateDTO, TransportStudentAllocationUpdateDTO,
    TransportBookingRequestCreateDTO, TransportBookingRequestActionDTO,
    TransportTripCreateDTO, TransportTripStartDTO, TransportTripCompleteDTO,
    TransportTripPassengerBoardDTO,
    TransportVehicleInspectionCreateDTO,
    TransportGPSDeviceCreateDTO, TransportGPSLocationIngestDTO,
    TransportGeofenceCreateDTO,
    TransportVehicleDocumentCreateDTO, TransportVehicleDocumentVerifyDTO,
    TransportFuelLogCreateDTO,
    TransportExpenseCreateDTO,
    TransportIncidentCreateDTO, TransportIncidentUpdateDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services import transport_service

router = APIRouter(prefix="/api/v1/transport", tags=["Transport, Fleet & GPS Management"])


# =============================================================================
# 1. Transport Master Configuration Services
# =============================================================================

@router.get("/services", response_model=List[Dict[str, Any]])
def list_transport_services(
    category: Optional[str] = Query(None),
    is_active: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_transport_services(category=category, is_active=is_active)


@router.get("/services/{id}")
def get_transport_service(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_transport_service(id)


@router.post("/services", status_code=status.HTTP_201_CREATED)
def create_transport_service(
    payload: TransportServiceCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.create_transport_service(payload, current_user["id"])


@router.put("/services/{id}")
def update_transport_service(
    id: int,
    payload: TransportServiceUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.update_transport_service(id, payload, current_user["id"])


# =============================================================================
# 2. Vehicle Fleet Management
# =============================================================================

@router.get("/vehicles", response_model=List[Dict[str, Any]])
def list_vehicles(
    vehicle_category: Optional[str] = Query(None),
    operational_status: Optional[str] = Query(None),
    campus_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_vehicles(
        vehicle_category=vehicle_category,
        operational_status=operational_status,
        campus_id=campus_id,
        hostel_id=hostel_id
    )


@router.get("/vehicles/{id}")
def get_vehicle(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_vehicle(id)


@router.post("/vehicles", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: TransportVehicleCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.create_vehicle(payload, current_user["id"])


@router.put("/vehicles/{id}")
def update_vehicle(
    id: int,
    payload: TransportVehicleUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.update_vehicle(id, payload, current_user["id"])


@router.get("/vehicles/{id}/utilization")
def get_vehicle_utilization(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_vehicle_utilization(id)


# =============================================================================
# 3. Driver & Attendant Management
# =============================================================================

@router.get("/drivers", response_model=List[Dict[str, Any]])
def list_drivers(
    duty_status: Optional[str] = Query(None),
    verified_only: bool = Query(False),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_drivers(duty_status=duty_status, verified_only=verified_only)


@router.get("/drivers/{id}")
def get_driver(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_driver(id)


@router.post("/drivers", status_code=status.HTTP_201_CREATED)
def create_driver(
    payload: TransportDriverCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.create_driver(payload, current_user["id"])


@router.put("/drivers/{id}")
def update_driver(
    id: int,
    payload: TransportDriverUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.update_driver(id, payload, current_user["id"])


@router.put("/drivers/{id}/verify")
def verify_driver_licence(
    id: int,
    payload: TransportDriverVerifyDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.verify_driver_licence(id, payload, current_user["id"])


@router.get("/attendants", response_model=List[Dict[str, Any]])
def list_attendants(
    duty_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_attendants(duty_status=duty_status)


@router.post("/attendants", status_code=status.HTTP_201_CREATED)
def create_attendant(
    payload: TransportAttendantCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.create_attendant(payload, current_user["id"])


# =============================================================================
# 4. Route Management & Stops Planning
# =============================================================================

@router.get("/routes", response_model=List[Dict[str, Any]])
def list_routes(
    service_id: Optional[int] = Query(None),
    route_category: Optional[str] = Query(None),
    is_active: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_routes(service_id=service_id, route_category=route_category, is_active=is_active)


@router.get("/routes/{id}")
def get_route(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_route(id)


@router.post("/routes", status_code=status.HTTP_201_CREATED)
def create_route(
    payload: TransportFleetRouteCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.create_route(payload, current_user["id"])


@router.put("/routes/{id}")
def update_route(
    id: int,
    payload: TransportFleetRouteUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.update_route(id, payload, current_user["id"])


# =============================================================================
# 5. Student Transport Allocation
# =============================================================================

@router.get("/allocations", response_model=List[Dict[str, Any]])
def list_student_allocations(
    student_id: Optional[int] = Query(None),
    route_id: Optional[int] = Query(None),
    allocation_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_student_allocations(
        student_id=student_id,
        route_id=route_id,
        allocation_status=allocation_status
    )


@router.get("/allocations/{id}")
def get_student_allocation(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_student_allocation(id)


@router.post("/allocations", status_code=status.HTTP_201_CREATED)
def create_student_allocation(
    payload: TransportStudentAllocationCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "warden"))
) -> Dict[str, Any]:
    return transport_service.create_student_allocation(payload, current_user["id"])


@router.put("/allocations/{id}")
def update_student_allocation(
    id: int,
    payload: TransportStudentAllocationUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.update_student_allocation(id, payload, current_user["id"])


# =============================================================================
# 6. Transport Booking Requests
# =============================================================================

@router.get("/requests", response_model=List[Dict[str, Any]])
def list_booking_requests(
    approval_status: Optional[str] = Query(None),
    request_category: Optional[str] = Query(None),
    requested_by_user_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_booking_requests(
        approval_status=approval_status,
        request_category=request_category,
        requested_by_user_id=requested_by_user_id
    )


@router.get("/requests/{id}")
def get_booking_request(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_booking_request(id)


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def create_booking_request(
    payload: TransportBookingRequestCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.create_booking_request(payload, current_user["id"])


@router.put("/requests/{id}/action")
def action_booking_request(
    id: int,
    payload: TransportBookingRequestActionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "warden"))
) -> Dict[str, Any]:
    return transport_service.action_booking_request(id, payload, current_user["id"])


# =============================================================================
# 7. Trip Scheduling & Execution
# =============================================================================

@router.get("/trips", response_model=List[Dict[str, Any]])
def list_trips(
    vehicle_id: Optional[int] = Query(None),
    driver_id: Optional[int] = Query(None),
    trip_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_trips(
        vehicle_id=vehicle_id,
        driver_id=driver_id,
        trip_status=trip_status
    )


@router.get("/trips/{id}")
def get_trip(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_trip(id)


@router.post("/trips", status_code=status.HTTP_201_CREATED)
def create_trip(
    payload: TransportTripCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.create_trip(payload, current_user["id"])


@router.put("/trips/{id}/start")
def start_trip(
    id: int,
    payload: TransportTripStartDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "warden"))
) -> Dict[str, Any]:
    return transport_service.start_trip(id, payload, current_user["id"])


@router.put("/trips/{id}/complete")
def complete_trip(
    id: int,
    payload: TransportTripCompleteDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "warden"))
) -> Dict[str, Any]:
    return transport_service.complete_trip(id, payload, current_user["id"])


@router.post("/trips/{id}/passengers", status_code=status.HTTP_201_CREATED)
def board_passenger(
    id: int,
    payload: TransportTripPassengerBoardDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "warden"))
) -> Dict[str, Any]:
    return transport_service.board_passenger(id, payload, current_user["id"])


@router.get("/trips/{id}/passengers", response_model=List[Dict[str, Any]])
def list_trip_passengers(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_trip_passengers(id)


# =============================================================================
# 8. Vehicle Pre-Trip Safety Inspections
# =============================================================================

@router.get("/inspections", response_model=List[Dict[str, Any]])
def list_vehicle_inspections(
    vehicle_id: Optional[int] = Query(None),
    trip_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_vehicle_inspections(vehicle_id=vehicle_id, trip_id=trip_id)


@router.post("/inspections", status_code=status.HTTP_201_CREATED)
def create_vehicle_inspection(
    payload: TransportVehicleInspectionCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "warden"))
) -> Dict[str, Any]:
    return transport_service.create_vehicle_inspection(payload, current_user["id"])


# =============================================================================
# 9. GPS & Live Telemetry Tracking Adapter
# =============================================================================

@router.get("/gps/devices", response_model=List[Dict[str, Any]])
def list_gps_devices(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> List[Dict[str, Any]]:
    return transport_service.list_gps_devices()


@router.post("/gps/devices", status_code=status.HTTP_201_CREATED)
def register_gps_device(
    payload: TransportGPSDeviceCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.register_gps_device(payload, current_user["id"])


@router.post("/gps/locations", status_code=status.HTTP_201_CREATED)
def ingest_gps_location(
    payload: TransportGPSLocationIngestDTO
) -> Dict[str, Any]:
    """Ingests raw GPS device telemetry string/JSON payload."""
    return transport_service.ingest_gps_location(payload)


@router.get("/vehicles/{id}/location")
def get_vehicle_live_location(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieves verified live or latest telemetry location for vehicle."""
    return transport_service.get_vehicle_live_location(id)


@router.get("/trips/{id}/trail")
def get_trip_gps_trail(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.get_trip_gps_trail(id)


# =============================================================================
# 10. Geofencing & Alerts
# =============================================================================

@router.get("/geofences", response_model=List[Dict[str, Any]])
def list_geofences(
    is_active: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_geofences(is_active=is_active)


@router.post("/geofences", status_code=status.HTTP_201_CREATED)
def create_geofence(
    payload: TransportGeofenceCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.create_geofence(payload, current_user["id"])


@router.get("/geofences/events", response_model=List[Dict[str, Any]])
def get_geofence_events(
    vehicle_id: Optional[int] = Query(None),
    trip_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.get_geofence_events(vehicle_id=vehicle_id, trip_id=trip_id)


# =============================================================================
# 11. Vehicle Documents & Expiry Compliance
# =============================================================================

@router.get("/documents", response_model=List[Dict[str, Any]])
def list_vehicle_documents(
    vehicle_id: Optional[int] = Query(None),
    expiring_within_days: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_vehicle_documents(
        vehicle_id=vehicle_id,
        expiring_within_days=expiring_within_days
    )


@router.post("/documents", status_code=status.HTTP_201_CREATED)
def create_vehicle_document(
    payload: TransportVehicleDocumentCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "accountant"))
) -> Dict[str, Any]:
    return transport_service.create_vehicle_document(payload, current_user["id"])


@router.put("/documents/{id}/verify")
def verify_vehicle_document(
    id: int,
    payload: TransportVehicleDocumentVerifyDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "accountant"))
) -> Dict[str, Any]:
    return transport_service.verify_vehicle_document(id, payload, current_user["id"])


# =============================================================================
# 12. Fuel & Operational Expenses
# =============================================================================

@router.get("/fuel", response_model=List[Dict[str, Any]])
def list_fuel_logs(
    vehicle_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_fuel_logs(vehicle_id=vehicle_id)


@router.post("/fuel", status_code=status.HTTP_201_CREATED)
def create_fuel_log(
    payload: TransportFuelLogCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "accountant"))
) -> Dict[str, Any]:
    return transport_service.create_fuel_log(payload, current_user["id"])


@router.get("/expenses", response_model=List[Dict[str, Any]])
def list_expenses(
    vehicle_id: Optional[int] = Query(None),
    trip_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_expenses(vehicle_id=vehicle_id, trip_id=trip_id)


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: TransportExpenseCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "accountant"))
) -> Dict[str, Any]:
    return transport_service.create_expense(payload, current_user["id"])


# =============================================================================
# 13. Transport Incidents & Emergencies
# =============================================================================

@router.get("/incidents", response_model=List[Dict[str, Any]])
def list_incidents(
    vehicle_id: Optional[int] = Query(None),
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return transport_service.list_incidents(vehicle_id=vehicle_id, severity=severity, status=status)


@router.post("/incidents", status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: TransportIncidentCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor", "warden"))
) -> Dict[str, Any]:
    return transport_service.create_incident(payload, current_user["id"])


@router.put("/incidents/{id}")
def update_incident(
    id: int,
    payload: TransportIncidentUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "transport_supervisor"))
) -> Dict[str, Any]:
    return transport_service.update_incident(id, payload, current_user["id"])


# =============================================================================
# 14. Executive Dashboard & Telemetry KPIs
# =============================================================================

@router.get("/dashboard")
def get_transport_dashboard(
    institution_id: Optional[int] = Query(None),
    campus_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return transport_service.get_transport_dashboard(institution_id=institution_id, campus_id=campus_id)
