"""Utilities, Electricity, Water & Facility Consumption Management REST API Router.
Enterprise Edition v2.4.0 - Prompt 24/60 (Module 4.9).
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.utility_dto import (
    UtilityTypeCreateDTO, UtilityTypeUpdateDTO,
    UtilityTariffCreateDTO, UtilityTariffUpdateDTO,
    UtilityMeterCreateDTO, UtilityMeterUpdateDTO,
    UtilityMeterReplacementDTO,
    UtilityReadingCreateDTO, UtilityReadingVerifyDTO, UtilityReadingCorrectionDTO,
    UtilityAnomalyCreateDTO, UtilityAnomalyUpdateDTO,
    UtilityWaterDeliveryCreateDTO,
    UtilityGeneratorLogCreateDTO,
    UtilitySolarLogCreateDTO,
    UtilityBillCreateDTO, UtilityBillUpdateDTO, UtilityBillPaymentDTO,
    UtilityCostAllocationCreateDTO,
    UtilityConservationTargetCreateDTO, UtilityConservationTargetUpdateDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services import utility_service

router = APIRouter(prefix="/api/v1/utilities", tags=["Utilities & Consumption Management"])


# =============================================================================
# 1. Utility Master Types
# =============================================================================

@router.get("/types", response_model=List[Dict[str, Any]])
def list_utility_types(
    category: Optional[str] = Query(None),
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_utility_types(category=category, active_only=active_only)


@router.get("/types/{id}")
def get_utility_type(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.get_utility_type(id)


@router.post("/types", status_code=status.HTTP_201_CREATED)
def create_utility_type(
    payload: UtilityTypeCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.create_utility_type(payload, current_user["id"])


@router.put("/types/{id}")
def update_utility_type(
    id: int,
    payload: UtilityTypeUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.update_utility_type(id, payload, current_user["id"])


# =============================================================================
# 2. Utility Tariffs & Rate Calculation
# =============================================================================

@router.get("/tariffs", response_model=List[Dict[str, Any]])
def list_tariffs(
    utility_type_id: Optional[int] = Query(None),
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_tariffs(utility_type_id=utility_type_id, active_only=active_only)


@router.get("/tariffs/{id}")
def get_tariff(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.get_tariff(id)


@router.post("/tariffs", status_code=status.HTTP_201_CREATED)
def create_tariff(
    payload: UtilityTariffCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.create_tariff(payload, current_user["id"])


@router.put("/tariffs/{id}")
def update_tariff(
    id: int,
    payload: UtilityTariffUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.update_tariff(id, payload, current_user["id"])


@router.get("/tariffs/{id}/calculate")
def calculate_tariff_cost(
    id: int,
    consumption: float = Query(..., ge=0.0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.calculate_tariff_cost(id, consumption)


# =============================================================================
# 3. Utility Meters & Replacement Lifecycle
# =============================================================================

@router.get("/meters", response_model=List[Dict[str, Any]])
def list_meters(
    utility_type_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    meter_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_meters(
        utility_type_id=utility_type_id,
        hostel_id=hostel_id,
        meter_type=meter_type,
        status=status
    )


@router.get("/meters/{id}")
def get_meter(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.get_meter(id)


@router.post("/meters", status_code=status.HTTP_201_CREATED)
def create_meter(
    payload: UtilityMeterCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "electrician", "plumber"))
) -> Dict[str, Any]:
    return utility_service.create_meter(payload, current_user["id"])


@router.put("/meters/{id}")
def update_meter(
    id: int,
    payload: UtilityMeterUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "electrician", "plumber"))
) -> Dict[str, Any]:
    return utility_service.update_meter(id, payload, current_user["id"])


@router.post("/meters/{id}/replace", status_code=status.HTTP_201_CREATED)
def replace_meter(
    id: int,
    payload: UtilityMeterReplacementDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "electrician", "plumber"))
) -> Dict[str, Any]:
    return utility_service.replace_meter(id, payload, current_user["id"])


# =============================================================================
# 4. Meter Readings, Verification & Corrections
# =============================================================================

@router.get("/readings", response_model=List[Dict[str, Any]])
def list_meter_readings(
    meter_id: Optional[int] = Query(None),
    verification_status: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_meter_readings(
        meter_id=meter_id,
        verification_status=verification_status,
        limit=limit
    )


@router.get("/readings/{id}")
def get_reading(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.get_reading(id)


@router.post("/readings", status_code=status.HTTP_201_CREATED)
def record_meter_reading(
    payload: UtilityReadingCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager", "electrician", "plumber", "maintenance_staff"))
) -> Dict[str, Any]:
    return utility_service.record_meter_reading(payload, current_user["id"])


@router.put("/readings/{id}/verify")
def verify_meter_reading(
    id: int,
    payload: UtilityReadingVerifyDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "accountant"))
) -> Dict[str, Any]:
    return utility_service.verify_meter_reading(id, payload, current_user["id"])


@router.put("/readings/{id}/correct")
def correct_meter_reading(
    id: int,
    payload: UtilityReadingCorrectionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    return utility_service.correct_meter_reading(id, payload, current_user["id"])


# =============================================================================
# 5. Anomalies & Leakage Incidents
# =============================================================================

@router.get("/anomalies", response_model=List[Dict[str, Any]])
def list_anomalies(
    meter_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_anomalies(
        meter_id=meter_id,
        status=status,
        severity=severity
    )


@router.get("/anomalies/{id}")
def get_anomaly(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.get_anomaly(id)


@router.post("/anomalies", status_code=status.HTTP_201_CREATED)
def create_anomaly(
    payload: UtilityAnomalyCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "electrician", "plumber", "warden"))
) -> Dict[str, Any]:
    return utility_service.create_anomaly(payload, current_user["id"])


@router.put("/anomalies/{id}")
def update_anomaly(
    id: int,
    payload: UtilityAnomalyUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "electrician", "plumber"))
) -> Dict[str, Any]:
    return utility_service.update_anomaly(id, payload, current_user["id"])


# =============================================================================
# 6. Water Deliveries, Generator & Solar PV Logs
# =============================================================================

@router.get("/water/deliveries", response_model=List[Dict[str, Any]])
def list_water_deliveries(
    hostel_id: Optional[int] = Query(None),
    quality_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_water_deliveries(hostel_id=hostel_id, quality_status=quality_status)


@router.post("/water/deliveries", status_code=status.HTTP_201_CREATED)
def create_water_delivery(
    payload: UtilityWaterDeliveryCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "plumber"))
) -> Dict[str, Any]:
    return utility_service.create_water_delivery(payload, current_user["id"])


@router.get("/generator/logs", response_model=List[Dict[str, Any]])
def list_generator_logs(
    generator_asset_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_generator_logs(generator_asset_id=generator_asset_id)


@router.post("/generator/logs", status_code=status.HTTP_201_CREATED)
def create_generator_log(
    payload: UtilityGeneratorLogCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "electrician"))
) -> Dict[str, Any]:
    return utility_service.create_generator_log(payload, current_user["id"])


@router.get("/solar/logs", response_model=List[Dict[str, Any]])
def list_solar_logs(
    solar_plant_asset_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_solar_logs(solar_plant_asset_id=solar_plant_asset_id)


@router.post("/solar/logs", status_code=status.HTTP_201_CREATED)
def create_solar_log(
    payload: UtilitySolarLogCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager", "electrician"))
) -> Dict[str, Any]:
    return utility_service.create_solar_log(payload, current_user["id"])


# =============================================================================
# 7. Utility Bills & Settlement
# =============================================================================

@router.get("/bills", response_model=List[Dict[str, Any]])
def list_utility_bills(
    utility_type_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    payment_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_utility_bills(
        utility_type_id=utility_type_id,
        hostel_id=hostel_id,
        payment_status=payment_status
    )


@router.get("/bills/{id}")
def get_utility_bill(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.get_utility_bill(id)


@router.post("/bills", status_code=status.HTTP_201_CREATED)
def create_utility_bill(
    payload: UtilityBillCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.create_utility_bill(payload, current_user["id"])


@router.put("/bills/{id}")
def update_utility_bill(
    id: int,
    payload: UtilityBillUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.update_utility_bill(id, payload, current_user["id"])


@router.post("/bills/{id}/payment")
def record_bill_payment(
    id: int,
    payload: UtilityBillPaymentDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.record_bill_payment(id, payload, current_user["id"])


# =============================================================================
# 8. Cost Allocation
# =============================================================================

@router.get("/allocations", response_model=List[Dict[str, Any]])
def list_cost_allocations(
    utility_bill_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_cost_allocations(
        utility_bill_id=utility_bill_id,
        hostel_id=hostel_id
    )


@router.post("/allocations", status_code=status.HTTP_201_CREATED)
def create_cost_allocation(
    payload: UtilityCostAllocationCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
) -> Dict[str, Any]:
    return utility_service.create_cost_allocation(payload, current_user["id"])


# =============================================================================
# 9. Conservation Targets & Executive Dashboard
# =============================================================================

@router.get("/targets", response_model=List[Dict[str, Any]])
def list_conservation_targets(
    utility_type_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return utility_service.list_conservation_targets(
        utility_type_id=utility_type_id,
        hostel_id=hostel_id,
        status=status
    )


@router.post("/targets", status_code=status.HTTP_201_CREATED)
def create_conservation_target(
    payload: UtilityConservationTargetCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager"))
) -> Dict[str, Any]:
    return utility_service.create_conservation_target(payload, current_user["id"])


@router.put("/targets/{id}")
def update_conservation_target(
    id: int,
    payload: UtilityConservationTargetUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "maintenance_manager"))
) -> Dict[str, Any]:
    return utility_service.update_conservation_target(id, payload, current_user["id"])


@router.get("/dashboard")
def get_utility_dashboard(
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return utility_service.get_utility_dashboard(hostel_id=hostel_id)
