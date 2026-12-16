"""Pydantic DTOs for Module 4.10: Transport, Vehicle, Driver, Route & GPS Management.
Provides strong validation for transport services, vehicle fleet, driver/attendant management,
routes and stops, student allocations, on-demand booking requisitions, trips and passenger boarding,
pre-trip vehicle safety checklists, GPS telemetry ingestion, geofencing, vehicle compliance documents,
fuel logs, transport operating expenses, and transport incidents.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


# =============================================================================
# 1. Transport Master Configuration Services
# =============================================================================

class TransportServiceCreateDTO(BaseModel):
    service_code: str = Field(..., min_length=2, max_length=32)
    service_name: str = Field(..., min_length=2, max_length=128)
    category: str = Field(..., description="Student_Transport, Staff_Transport, Hostel_Shuttle, Campus_Shuttle, Emergency_Transport, Administrative_Transport, Institutional_Logistics, Other")
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    operating_days: str = Field(default="Mon,Tue,Wed,Thu,Fri,Sat")
    operating_hours: str = Field(default="06:00-22:00")
    capacity_policy: str = Field(default="Fixed_Seating")
    approval_required: bool = True
    description: Optional[str] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {'Student_Transport', 'Staff_Transport', 'Hostel_Shuttle', 'Campus_Shuttle', 'Emergency_Transport', 'Administrative_Transport', 'Institutional_Logistics', 'Other'}
        if v not in allowed:
            raise ValueError(f"Invalid service category: {v}. Must be one of {allowed}")
        return v


class TransportServiceUpdateDTO(BaseModel):
    service_name: Optional[str] = None
    operating_days: Optional[str] = None
    operating_hours: Optional[str] = None
    capacity_policy: Optional[str] = None
    approval_required: Optional[bool] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None


# =============================================================================
# 2. Vehicle Fleet Management
# =============================================================================

class TransportVehicleCreateDTO(BaseModel):
    vehicle_code: str = Field(..., min_length=2, max_length=32)
    registration_number: str = Field(..., min_length=2, max_length=32)
    vehicle_category: str = Field(..., description="Bus, Mini_Bus, Van, Car, SUV, Ambulance, Electric_Cart, Truck, Other")
    make: str = Field(..., min_length=2, max_length=64)
    model: str = Field(..., min_length=2, max_length=64)
    manufacturing_year: Optional[int] = Field(None, ge=1990, le=2030)
    seating_capacity: int = Field(..., gt=0)
    fuel_type: str = Field(..., description="Diesel, Petrol, CNG, Electric, Hybrid, LPG")
    ownership_type: str = Field(default="Owned", description="Owned, Leased, Contracted, Hired")
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    asset_id: Optional[int] = None  # Link to Prompt 20 fixed_assets
    current_odometer_km: float = Field(default=0.0, ge=0.0)
    operational_status: str = Field(default="Available", description="Available, Assigned, On_Trip, Under_Maintenance, Out_Of_Service, Restricted, Retired")
    assigned_driver_id: Optional[int] = None
    assigned_route_id: Optional[int] = None
    gps_enabled: bool = False
    gps_device_id: Optional[str] = None
    remarks: Optional[str] = None

    @field_validator("vehicle_category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {'Bus', 'Mini_Bus', 'Van', 'Car', 'SUV', 'Ambulance', 'Electric_Cart', 'Truck', 'Other'}
        if v not in allowed:
            raise ValueError(f"Invalid vehicle category: {v}. Must be one of {allowed}")
        return v

    @field_validator("fuel_type")
    @classmethod
    def validate_fuel(cls, v: str) -> str:
        allowed = {'Diesel', 'Petrol', 'CNG', 'Electric', 'Hybrid', 'LPG'}
        if v not in allowed:
            raise ValueError(f"Invalid fuel type: {v}. Must be one of {allowed}")
        return v

    @field_validator("operational_status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {'Available', 'Assigned', 'On_Trip', 'Under_Maintenance', 'Out_Of_Service', 'Restricted', 'Retired'}
        if v not in allowed:
            raise ValueError(f"Invalid operational status: {v}. Must be one of {allowed}")
        return v


class TransportVehicleUpdateDTO(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None
    seating_capacity: Optional[int] = Field(None, gt=0)
    operational_status: Optional[str] = None
    assigned_driver_id: Optional[int] = None
    assigned_route_id: Optional[int] = None
    current_odometer_km: Optional[float] = Field(None, ge=0.0)
    gps_enabled: Optional[bool] = None
    gps_device_id: Optional[str] = None
    remarks: Optional[str] = None


# =============================================================================
# 3. Driver and Attendant Management
# =============================================================================

class TransportDriverCreateDTO(BaseModel):
    driver_code: str = Field(..., min_length=2, max_length=32)
    user_id: int = Field(..., gt=0, description="References existing user account")
    employee_id: Optional[int] = None  # References existing employee_profile
    licence_number: str = Field(..., min_length=4, max_length=64)
    licence_category: str = Field(default="Commercial_Passenger", description="LMV, HMV, HGMV, Commercial_Passenger, Special_Hazardous, Other")
    licence_issue_date: Optional[str] = None
    licence_expiry_date: str = Field(..., description="YYYY-MM-DD")
    assigned_vehicle_id: Optional[int] = None
    badge_number: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    medical_fitness_expiry: Optional[str] = None
    remarks: Optional[str] = None

    @field_validator("licence_category")
    @classmethod
    def validate_lic_cat(cls, v: str) -> str:
        allowed = {'LMV', 'HMV', 'HGMV', 'Commercial_Passenger', 'Special_Hazardous', 'Other'}
        if v not in allowed:
            raise ValueError(f"Invalid licence category: {v}. Must be one of {allowed}")
        return v


class TransportDriverUpdateDTO(BaseModel):
    licence_number: Optional[str] = None
    licence_expiry_date: Optional[str] = None
    duty_status: Optional[str] = None
    assigned_vehicle_id: Optional[int] = None
    medical_fitness_expiry: Optional[str] = None
    remarks: Optional[str] = None


class TransportDriverVerifyDTO(BaseModel):
    licence_verification_status: str = Field(..., description="Verified, Rejected, Expired")
    remarks: Optional[str] = None


class TransportAttendantCreateDTO(BaseModel):
    attendant_code: str = Field(..., min_length=2, max_length=32)
    user_id: int = Field(..., gt=0)
    employee_id: Optional[int] = None
    assigned_vehicle_id: Optional[int] = None
    first_aid_certified: bool = False
    remarks: Optional[str] = None


class TransportAttendantUpdateDTO(BaseModel):
    assigned_vehicle_id: Optional[int] = None
    duty_status: Optional[str] = None
    first_aid_certified: Optional[bool] = None
    remarks: Optional[str] = None


# =============================================================================
# 4. Route Management & Planning
# =============================================================================

class TransportRouteStopDTO(BaseModel):
    stop_order: int = Field(..., ge=1)
    stop_name: str = Field(..., min_length=2, max_length=128)
    landmark: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    scheduled_arrival_offset_mins: int = Field(default=0, ge=0)
    is_pickup_point: bool = True
    is_dropoff_point: bool = True


class TransportFleetRouteCreateDTO(BaseModel):
    route_code: str = Field(..., min_length=2, max_length=32)
    route_name: str = Field(..., min_length=2, max_length=128)
    route_category: str = Field(default="Regular", description="Regular, Shuttle, Emergency, Special_Event, Logistics")
    service_id: Optional[int] = None
    origin: str = Field(..., min_length=2, max_length=128)
    destination: str = Field(..., min_length=2, max_length=128)
    planned_distance_km: float = Field(default=0.0, ge=0.0)
    estimated_duration_minutes: int = Field(default=0, ge=0)
    assigned_vehicle_id: Optional[int] = None
    operating_days: str = Field(default="Mon,Tue,Wed,Thu,Fri")
    scheduled_departure_time: Optional[str] = None
    scheduled_return_time: Optional[str] = None
    max_capacity: int = Field(default=40, gt=0)
    stops: Optional[List[TransportRouteStopDTO]] = None


class TransportFleetRouteUpdateDTO(BaseModel):
    route_name: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    planned_distance_km: Optional[float] = Field(None, ge=0.0)
    estimated_duration_minutes: Optional[int] = Field(None, ge=0)
    assigned_vehicle_id: Optional[int] = None
    scheduled_departure_time: Optional[str] = None
    scheduled_return_time: Optional[str] = None
    max_capacity: Optional[int] = Field(None, gt=0)
    is_active: Optional[bool] = None


# =============================================================================
# 5. Student Transport Allocation
# =============================================================================

class TransportStudentAllocationCreateDTO(BaseModel):
    student_id: int = Field(..., gt=0)
    service_id: Optional[int] = None
    route_id: int = Field(..., gt=0)
    pickup_stop_id: Optional[int] = None
    dropoff_stop_id: Optional[int] = None
    effective_start_date: str = Field(..., description="YYYY-MM-DD")
    effective_end_date: str = Field(..., description="YYYY-MM-DD")
    fee_period: str = Field(default="Monthly")
    fee_amount_paise: int = Field(default=0, ge=0)
    special_instructions: Optional[str] = None


class TransportStudentAllocationUpdateDTO(BaseModel):
    route_id: Optional[int] = None
    pickup_stop_id: Optional[int] = None
    dropoff_stop_id: Optional[int] = None
    allocation_status: Optional[str] = None
    special_instructions: Optional[str] = None


# =============================================================================
# 6. Transport Booking Requests
# =============================================================================

class TransportBookingRequestCreateDTO(BaseModel):
    request_category: str = Field(..., description="Regular_Student, Staff_Transport, Special_Trip, Campus_Event, Emergency_Medical, Administrative, Logistics")
    origin: str = Field(..., min_length=2, max_length=128)
    destination: str = Field(..., min_length=2, max_length=128)
    travel_date: str = Field(..., description="YYYY-MM-DD")
    departure_time: str = Field(..., description="HH:MM")
    estimated_return_time: Optional[str] = None
    passenger_count: int = Field(..., gt=0)
    required_vehicle_category: Optional[str] = None
    purpose: str = Field(..., min_length=3, max_length=500)
    remarks: Optional[str] = None


class TransportBookingRequestActionDTO(BaseModel):
    approval_status: str = Field(..., description="Approved, Rejected, Cancelled")
    assigned_vehicle_id: Optional[int] = None
    assigned_driver_id: Optional[int] = None
    remarks: Optional[str] = None


# =============================================================================
# 7. Trip Scheduling and Execution
# =============================================================================

class TransportTripCreateDTO(BaseModel):
    trip_category: str = Field(default="Scheduled_Route", description="Scheduled_Route, Special_Requisition, Shuttle, Emergency, Maintenance_Run")
    route_id: Optional[int] = None
    vehicle_id: int = Field(..., gt=0)
    driver_id: int = Field(..., gt=0)
    attendant_id: Optional[int] = None
    booking_request_id: Optional[int] = None
    scheduled_departure: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    scheduled_arrival: Optional[str] = None
    start_odometer_km: float = Field(default=0.0, ge=0.0)
    passenger_count: int = Field(default=0, ge=0)
    remarks: Optional[str] = None


class TransportTripUpdateDTO(BaseModel):
    vehicle_id: Optional[int] = None
    driver_id: Optional[int] = None
    attendant_id: Optional[int] = None
    trip_status: Optional[str] = None
    delay_minutes: Optional[int] = Field(None, ge=0)
    delay_reason: Optional[str] = None
    remarks: Optional[str] = None


class TransportTripStartDTO(BaseModel):
    actual_departure: Optional[str] = None
    start_odometer_km: float = Field(..., ge=0.0)
    remarks: Optional[str] = None


class TransportTripCompleteDTO(BaseModel):
    actual_arrival: Optional[str] = None
    end_odometer_km: float = Field(..., ge=0.0)
    passenger_count: Optional[int] = Field(None, ge=0)
    remarks: Optional[str] = None


class TransportTripPassengerBoardDTO(BaseModel):
    student_id: Optional[int] = None
    user_id: Optional[int] = None
    allocation_id: Optional[int] = None
    pickup_stop_id: Optional[int] = None
    dropoff_stop_id: Optional[int] = None
    boarding_status: str = Field(default="Boarded", description="Scheduled, Boarded, Completed, Absent, Cancelled")
    qr_verified: bool = False
    remarks: Optional[str] = None


# =============================================================================
# 8. Vehicle Pre-Trip Safety Inspections
# =============================================================================

class TransportVehicleInspectionCreateDTO(BaseModel):
    vehicle_id: int = Field(..., gt=0)
    trip_id: Optional[int] = None
    odometer_reading_km: float = Field(..., ge=0.0)
    fuel_level_percent: float = Field(default=100.0, ge=0.0, le=100.0)
    tyres_condition: str = Field(default="Good", description="Good, Fair, Worn, Critical")
    brakes_condition: str = Field(default="Good", description="Good, Fair, Defective, Critical")
    lights_indicators: str = Field(default="Good", description="Good, Partial_Fault, Failed")
    mirrors_seatbelts: str = Field(default="Good", description="Good, Faulty")
    emergency_equipment: str = Field(default="Present", description="Present, Missing_FirstAid, Missing_Extinguisher, Missing_All")
    visible_damage_notes: Optional[str] = None
    overall_result: str = Field(..., description="Passed, Passed_With_Defects, Failed")
    is_safe_to_operate: bool = True
    override_authorized_by: Optional[int] = None
    override_reason: Optional[str] = None
    remarks: Optional[str] = None


# =============================================================================
# 9. GPS & Live Tracking Telemetry
# =============================================================================

class TransportGPSDeviceCreateDTO(BaseModel):
    device_imei: str = Field(..., min_length=8, max_length=64)
    device_model: Optional[str] = None
    tracking_provider: str = Field(default="Generic_HTTP", description="Generic_HTTP, Traccar, Teltonika, Queclink, AIS140, Simulated_Test")
    vehicle_id: Optional[int] = None
    sim_card_number: Optional[str] = None


class TransportGPSLocationIngestDTO(BaseModel):
    device_imei: str = Field(..., min_length=8, max_length=64)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    speed_kmh: float = Field(default=0.0, ge=0.0)
    heading_degrees: float = Field(default=0.0, ge=0.0, le=360.0)
    altitude_m: float = Field(default=0.0)
    gps_timestamp: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    trip_id: Optional[int] = None


# =============================================================================
# 10. Geofencing and Location Alerts
# =============================================================================

class TransportGeofenceCreateDTO(BaseModel):
    geofence_code: str = Field(..., min_length=2, max_length=32)
    geofence_name: str = Field(..., min_length=2, max_length=128)
    geofence_type: str = Field(default="Campus", description="Campus, Hostel, Stop, Depot, Restricted_Zone, Custom")
    center_latitude: float = Field(..., ge=-90.0, le=90.0)
    center_longitude: float = Field(..., ge=-180.0, le=180.0)
    radius_meters: float = Field(..., gt=0.0)
    polygon_coordinates_json: Optional[str] = None


class TransportGeofenceUpdateDTO(BaseModel):
    geofence_name: Optional[str] = None
    radius_meters: Optional[float] = Field(None, gt=0.0)
    is_active: Optional[bool] = None


# =============================================================================
# 11. Vehicle Documents & Expiry Compliance
# =============================================================================

class TransportVehicleDocumentCreateDTO(BaseModel):
    vehicle_id: int = Field(..., gt=0)
    document_type: str = Field(..., description="Registration_Certificate, Insurance, Fitness_Certificate, Pollution_PUC, National_Permit, State_Permit, Road_Tax, Speed_Governor_Cert, Other")
    document_number: str = Field(..., min_length=2, max_length=64)
    issuing_authority: Optional[str] = None
    issue_date: str = Field(..., description="YYYY-MM-DD")
    expiry_date: str = Field(..., description="YYYY-MM-DD")
    document_attachment_url: Optional[str] = None
    renewal_reminder_days: int = Field(default=30, ge=1)
    remarks: Optional[str] = None


class TransportVehicleDocumentVerifyDTO(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected, Expired")
    remarks: Optional[str] = None


# =============================================================================
# 12. Fuel & Operational Expenses
# =============================================================================

class TransportFuelLogCreateDTO(BaseModel):
    vehicle_id: int = Field(..., gt=0)
    trip_id: Optional[int] = None
    driver_id: Optional[int] = None
    fuel_type: str = Field(..., description="Diesel, Petrol, CNG, Electric")
    fuel_quantity_litres: float = Field(..., gt=0.0)
    rate_per_litre_paise: int = Field(..., gt=0)
    total_cost_paise: int = Field(..., gt=0)
    odometer_at_fueling_km: float = Field(..., ge=0.0)
    fuel_station_name: Optional[str] = None
    fuel_receipt_no: Optional[str] = None
    fuel_date: Optional[str] = None  # YYYY-MM-DD HH:MM:SS or now


class TransportExpenseCreateDTO(BaseModel):
    vehicle_id: int = Field(..., gt=0)
    trip_id: Optional[int] = None
    expense_category: str = Field(..., description="Toll_Charges, Parking_Fee, Routine_Maintenance, Emergency_Repairs, Driver_Allowance, Cleaning_Washing, Permit_Fees, Other")
    amount_paise: int = Field(..., gt=0)
    expense_date: str = Field(..., description="YYYY-MM-DD")
    invoice_reference: Optional[str] = None
    vendor_name: Optional[str] = None
    remarks: Optional[str] = None


# =============================================================================
# 13. Transport Incidents & Emergencies
# =============================================================================

class TransportIncidentCreateDTO(BaseModel):
    trip_id: Optional[int] = None
    vehicle_id: int = Field(..., gt=0)
    driver_id: Optional[int] = None
    incident_category: str = Field(..., description="Vehicle_Breakdown, Road_Accident, Passenger_Injury, Route_Deviation, Unauthorized_Stop, Vehicle_Damage, Passenger_Mismatch, Transport_Delay, Other")
    severity: str = Field(..., description="Minor, Moderate, Severe, Critical")
    incident_timestamp: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    incident_location: Optional[str] = None
    description: str = Field(..., min_length=5)
    affected_passenger_count: int = Field(default=0, ge=0)
    immediate_action_taken: Optional[str] = None
    dispatch_maintenance_work_order: bool = False


class TransportIncidentUpdateDTO(BaseModel):
    investigation_status: str = Field(..., description="Reported, Investigating, Action_Taken, Resolved, Closed")
    resolution_notes: Optional[str] = None
    investigated_by_user_id: Optional[int] = None
