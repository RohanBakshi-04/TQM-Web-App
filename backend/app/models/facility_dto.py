from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# ============================================================================
# 1. MAINTENANCE & PREVENTIVE MAINTENANCE DTOs
# ============================================================================

class PMScheduleCreateDTO(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    category: str = Field(..., pattern="^(Electrical|Plumbing|HVAC|Carpentry|Fire_Safety|Civil|General)$")
    frequency: str = Field(..., pattern="^(Daily|Weekly|Biweekly|Monthly|Quarterly|Biannual|Annual)$")
    hostel_id: Optional[int] = None
    next_due_date: str = Field(..., min_length=10, max_length=10)
    assigned_specialist_id: Optional[int] = None

class PMScheduleUpdateDTO(BaseModel):
    last_run_date: Optional[str] = None
    next_due_date: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(Active|Paused|Decommissioned)$")
    assigned_specialist_id: Optional[int] = None

class PMScheduleResponseDTO(BaseModel):
    id: int
    schedule_code: str
    title: str
    category: str
    frequency: str
    hostel_id: Optional[int] = None
    last_run_date: Optional[str] = None
    next_due_date: str
    assigned_specialist_id: Optional[int] = None
    status: str
    created_at: str

class RoomAssetAuditCreateDTO(BaseModel):
    room_id: int = Field(..., gt=0)
    audit_date: str = Field(..., min_length=10, max_length=10)
    fan_condition: str = Field("Good", pattern="^(Good|Faulty|Missing)$")
    lights_condition: str = Field("Good", pattern="^(Good|Faulty|Missing)$")
    switches_condition: str = Field("Good", pattern="^(Good|Faulty|Damaged)$")
    furniture_condition: str = Field("Good", pattern="^(Good|Minor_Wear|Damaged|Broken)$")
    plumbing_condition: str = Field("Good", pattern="^(Good|Leaking|Clogged|Damaged)$")
    overall_rating: str = Field("Good", pattern="^(Excellent|Good|Requires_Maintenance|Critical_Damage)$")
    repair_job_created: bool = False
    notes: Optional[str] = ""

class RoomAssetAuditUpdateDTO(BaseModel):
    room_id: Optional[int] = Field(None, gt=0)
    audit_date: Optional[str] = Field(None, min_length=10, max_length=10)
    fan_condition: Optional[str] = Field(None, pattern="^(Good|Faulty|Missing)$")
    lights_condition: Optional[str] = Field(None, pattern="^(Good|Faulty|Missing)$")
    switches_condition: Optional[str] = Field(None, pattern="^(Good|Faulty|Damaged)$")
    furniture_condition: Optional[str] = Field(None, pattern="^(Good|Minor_Wear|Damaged|Broken)$")
    plumbing_condition: Optional[str] = Field(None, pattern="^(Good|Leaking|Clogged|Damaged)$")
    overall_rating: Optional[str] = Field(None, pattern="^(Excellent|Good|Requires_Maintenance|Critical_Damage)$")
    repair_job_created: Optional[bool] = None
    notes: Optional[str] = Field(None, max_length=1000)

class RoomAssetAuditResponseDTO(BaseModel):
    id: int
    audit_code: str
    room_id: int
    room_number: Optional[str] = None
    hostel_name: Optional[str] = None
    audited_by: int
    auditor_name: Optional[str] = None
    audit_date: str
    fan_condition: str
    lights_condition: str
    switches_condition: str
    furniture_condition: str
    plumbing_condition: str
    overall_rating: str
    repair_job_created: int
    notes: Optional[str] = ""
    updated_by: Optional[int] = None
    updated_by_name: Optional[str] = None
    updated_at: Optional[str] = None
    created_at: str

class SparePartCreateDTO(BaseModel):
    part_name: str = Field(..., min_length=2, max_length=120)
    trade_category: str = Field(..., pattern="^(Electrical|Plumbing|HVAC|Carpentry|Civil|General)$")
    stock_quantity: int = Field(0, ge=0)
    unit_cost_paise: int = Field(0, ge=0)
    reorder_level: int = Field(5, ge=0)
    unit_of_measure: str = Field("Units", min_length=1, max_length=20)

class SparePartResponseDTO(BaseModel):
    id: int
    part_code: str
    part_name: str
    trade_category: str
    stock_quantity: int
    unit_cost_paise: int
    reorder_level: int
    unit_of_measure: str
    is_active: int
    created_at: str

class PartConsumptionCreateDTO(BaseModel):
    task_id: int = Field(..., gt=0)
    part_id: int = Field(..., gt=0)
    quantity: int = Field(1, gt=0)

class PartConsumptionResponseDTO(BaseModel):
    id: int
    task_id: int
    part_id: int
    part_name: Optional[str] = None
    quantity: int
    unit_cost_paise: int
    total_cost_paise: int
    consumed_at: str
    recorded_by: int

# ============================================================================
# 2. HOUSEKEEPING & ROOM TURNAROUND DTOs
# ============================================================================

class HousekeepingLogCreateDTO(BaseModel):
    hostel_id: Optional[int] = None
    area_type: str = Field(..., pattern="^(Student_Room|Washroom|Corridor|Common_Room|Mess_Dining|Staircase|Premises)$")
    room_id: Optional[int] = None
    area_name: str = Field(..., min_length=2, max_length=100)
    assigned_cleaner_id: Optional[int] = None
    cleaning_date: str = Field(..., min_length=10, max_length=10)
    cleaning_shift: str = Field("Morning", pattern="^(Morning|Afternoon|Evening|Night)$")

class HousekeepingInspectDTO(BaseModel):
    cleanliness_rating: int = Field(..., ge=1, le=5)
    status: str = Field("Inspected", pattern="^(Completed|Inspected|Rejected)$")
    inspection_notes: Optional[str] = ""

class HousekeepingLogResponseDTO(BaseModel):
    id: int
    log_code: str
    hostel_id: Optional[int] = None
    area_type: str
    room_id: Optional[int] = None
    area_name: str
    assigned_cleaner_id: Optional[int] = None
    cleaner_name: Optional[str] = None
    cleaning_date: str
    cleaning_shift: str
    status: str
    cleanliness_rating: Optional[int] = None
    supervisor_id: Optional[int] = None
    supervisor_name: Optional[str] = None
    inspection_notes: Optional[str] = ""
    completed_at: Optional[str] = None
    created_at: str

class RoomTurnaroundUpdateDTO(BaseModel):
    room_id: int = Field(..., gt=0)
    turnaround_stage: str = Field(..., pattern="^(Vacant|Deep_Cleaning|Repairs_Needed|Inspected|Ready_For_Allocation)$")
    is_sanitized: bool = False
    readiness_date: Optional[str] = None

class RoomTurnaroundResponseDTO(BaseModel):
    id: int
    room_id: int
    room_number: Optional[str] = None
    hostel_name: Optional[str] = None
    turnaround_stage: str
    is_sanitized: int
    readiness_date: Optional[str] = None
    certified_by: Optional[int] = None
    updated_at: str

# ============================================================================
# 3. LAUNDRY & LINEN DTOs
# ============================================================================

class LaundryBatchCreateDTO(BaseModel):
    student_id: int = Field(..., gt=0)
    hostel_id: int = Field(..., gt=0)
    piece_count: int = Field(..., gt=0)
    weight_kg: float = Field(0.0, ge=0.0)
    special_care_items: Optional[str] = ""

class LaundryBatchUpdateStatusDTO(BaseModel):
    status: str = Field(..., pattern="^(Received|In_Washing|Drying|Ironing|Ready_For_Pickup|Delivered|Disputed)$")

class LaundryBatchResponseDTO(BaseModel):
    id: int
    batch_number: str
    student_id: int
    student_name: Optional[str] = None
    student_roll_no: Optional[str] = None
    hostel_id: int
    piece_count: int
    weight_kg: float
    special_care_items: Optional[str] = ""
    status: str
    intake_staff_id: int
    delivered_staff_id: Optional[int] = None
    received_at: str
    delivered_at: Optional[str] = None

class LinenInventoryUpdateDTO(BaseModel):
    hostel_id: int = Field(..., gt=0)
    linen_type: str = Field(..., pattern="^(Bedsheet|Pillow_Cover|Blanket|Curtain|Mattress_Protector)$")
    total_stock: int = Field(..., ge=0)
    issued_to_students: int = Field(0, ge=0)
    in_laundry: int = Field(0, ge=0)
    condemned_damaged: int = Field(0, ge=0)

class LinenInventoryResponseDTO(BaseModel):
    id: int
    hostel_id: int
    hostel_name: Optional[str] = None
    linen_type: str
    total_stock: int
    issued_to_students: int
    in_laundry: int
    condemned_damaged: int
    last_audited_by: int
    updated_at: str

# ============================================================================
# 4. TRANSPORT DTOs
# ============================================================================

class CampusVehicleCreateDTO(BaseModel):
    vehicle_number: str = Field(..., min_length=3, max_length=30)
    vehicle_model: str = Field(..., min_length=2, max_length=60)
    vehicle_type: str = Field(..., pattern="^(Bus|Mini_Bus|Van|Ambulance|Electric_Shuttle|Utility_Truck)$")
    seating_capacity: int = Field(..., gt=0)
    fuel_type: str = Field("Electric", pattern="^(Electric|Diesel|Petrol|CNG)$")
    assigned_driver_id: Optional[int] = None
    fitness_expiry_date: str = Field(..., min_length=10, max_length=10)
    insurance_expiry_date: str = Field(..., min_length=10, max_length=10)

class CampusVehicleResponseDTO(BaseModel):
    id: int
    vehicle_number: str
    vehicle_model: str
    vehicle_type: str
    seating_capacity: int
    fuel_type: str
    assigned_driver_id: Optional[int] = None
    driver_name: Optional[str] = None
    status: str
    odometer_reading_km: float
    fitness_expiry_date: str
    insurance_expiry_date: str
    created_at: str

class TransportRouteCreateDTO(BaseModel):
    route_name: str = Field(..., min_length=3, max_length=100)
    origin: str = Field(..., min_length=2, max_length=80)
    destination: str = Field(..., min_length=2, max_length=80)
    scheduled_departure: str = Field(..., min_length=4, max_length=10)
    frequency: str = Field("Daily", pattern="^(Daily|Weekdays|Hourly|Special_Schedule)$")
    assigned_vehicle_id: Optional[int] = None

class TransportRouteResponseDTO(BaseModel):
    id: int
    route_code: str
    route_name: str
    origin: str
    destination: str
    scheduled_departure: str
    frequency: str
    assigned_vehicle_id: Optional[int] = None
    vehicle_number: Optional[str] = None
    is_active: int
    created_at: str

class TransportRequisitionCreateDTO(BaseModel):
    purpose_or_event: str = Field(..., min_length=5, max_length=200)
    destination: str = Field(..., min_length=2, max_length=120)
    travel_date: str = Field(..., min_length=10, max_length=10)
    departure_time: str = Field(..., min_length=4, max_length=10)
    estimated_return_time: str = Field(..., min_length=4, max_length=10)
    passenger_count: int = Field(..., gt=0)
    assigned_vehicle_id: Optional[int] = None

class TransportRequisitionActionDTO(BaseModel):
    status: str = Field(..., pattern="^(Approved|Rejected|Cancelled|Completed)$")
    assigned_vehicle_id: Optional[int] = None
    approval_remarks: Optional[str] = ""

class TransportRequisitionResponseDTO(BaseModel):
    id: int
    requisition_code: str
    requested_by: int
    requester_name: Optional[str] = None
    purpose_or_event: str
    destination: str
    travel_date: str
    departure_time: str
    estimated_return_time: str
    passenger_count: int
    assigned_vehicle_id: Optional[int] = None
    vehicle_number: Optional[str] = None
    status: str
    approved_by: Optional[int] = None
    approval_remarks: Optional[str] = ""
    created_at: str

# ============================================================================
# 5. SPORTS & RECREATION DTOs
# ============================================================================

class SportsEquipmentCreateDTO(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    sport_category: str = Field(..., pattern="^(Cricket|Badminton|Football|Table_Tennis|Gym_Weights|Basketball|Volleyball|Chess_Carrom)$")
    total_quantity: int = Field(..., ge=0)
    available_quantity: int = Field(..., ge=0)
    condition_status: str = Field("Good", pattern="^(New|Good|Fair|Needs_Repair)$")

class SportsEquipmentResponseDTO(BaseModel):
    id: int
    equipment_code: str
    name: str
    sport_category: str
    total_quantity: int
    available_quantity: int
    condition_status: str
    is_active: int
    created_at: str

class SportsIssuanceCreateDTO(BaseModel):
    equipment_id: int = Field(..., gt=0)
    student_id: int = Field(..., gt=0)
    quantity: int = Field(1, gt=0)
    expected_return_at: str = Field(..., min_length=10)

class SportsIssuanceReturnDTO(BaseModel):
    return_condition: str = Field("Good", pattern="^(Good|Fair|Damaged|Lost)$")
    penalty_fine_paise: int = Field(0, ge=0)

class SportsIssuanceResponseDTO(BaseModel):
    id: int
    issue_code: str
    equipment_id: int
    equipment_name: Optional[str] = None
    sport_category: Optional[str] = None
    student_id: int
    student_name: Optional[str] = None
    student_roll_no: Optional[str] = None
    quantity: int
    issued_at: str
    expected_return_at: str
    returned_at: Optional[str] = None
    return_condition: Optional[str] = None
    penalty_fine_paise: int
    issued_by: int
    status: str

class SportsBookingCreateDTO(BaseModel):
    facility_name: str = Field(..., pattern="^(Cricket_Ground|Football_Field|Badminton_Court_A|Badminton_Court_B|Table_Tennis_Arena|Gymnasium_Floor|Basketball_Court)$")
    student_id: int = Field(..., gt=0)
    booking_date: str = Field(..., min_length=10, max_length=10)
    start_slot: str = Field(..., min_length=4, max_length=10)
    end_slot: str = Field(..., min_length=4, max_length=10)
    player_count: int = Field(1, gt=0)

class SportsBookingResponseDTO(BaseModel):
    id: int
    booking_code: str
    facility_name: str
    student_id: int
    student_name: Optional[str] = None
    booking_date: str
    start_slot: str
    end_slot: str
    player_count: int
    status: str
    created_at: str
