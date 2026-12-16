"""Pydantic DTOs for Module 4.9: Utilities, Electricity, Water & Facility Consumption Management.
Provides strong validation for utility types, tariffs, meters, meter readings,
anomalies, water deliveries, generator/fuel logs, solar generation, bills, allocations, and targets.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


# =============================================================================
# 1. Utility Types Master
# =============================================================================

class UtilityTypeCreateDTO(BaseModel):
    utility_code: str = Field(..., min_length=2, max_length=32, description="Unique code e.g. UTL-ELEC-GRID")
    utility_name: str = Field(..., min_length=2, max_length=128)
    category: str = Field(..., description="Electricity, Water, LPG, Diesel, Petrol, Solar_Energy, Generator_Fuel, Other")
    default_unit: str = Field(..., description="kWh, Litres, Kilolitres, Kg, Cylinders, Units")
    billing_method: str = Field(default="Per_Unit", description="Per_Unit, Fixed_Charge, Slab_Based, Time_Of_Use, Free_Allowance")
    default_rate_paise: int = Field(default=0, ge=0, description="Rate in integer paise (1 INR = 100 paise)")
    description: Optional[str] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {'Electricity', 'Water', 'LPG', 'Diesel', 'Petrol', 'Solar_Energy', 'Generator_Fuel', 'Other'}
        if v not in allowed:
            raise ValueError(f"Invalid category: {v}. Must be one of {allowed}")
        return v

    @field_validator("default_unit")
    @classmethod
    def validate_unit(cls, v: str) -> str:
        allowed = {'kWh', 'Litres', 'Kilolitres', 'Kg', 'Cylinders', 'Units'}
        if v not in allowed:
            raise ValueError(f"Invalid default_unit: {v}. Must be one of {allowed}")
        return v


class UtilityTypeUpdateDTO(BaseModel):
    utility_name: Optional[str] = None
    default_unit: Optional[str] = None
    billing_method: Optional[str] = None
    default_rate_paise: Optional[int] = Field(None, ge=0)
    description: Optional[str] = None
    is_active: Optional[bool] = None


# =============================================================================
# 2. Utility Tariffs
# =============================================================================

class UtilityTariffCreateDTO(BaseModel):
    tariff_code: str = Field(..., min_length=2, max_length=32)
    utility_type_id: int = Field(..., gt=0)
    tariff_name: str = Field(..., min_length=2, max_length=128)
    rate_type: str = Field(default="Flat_Rate", description="Flat_Rate, Slab_Based, Time_Of_Use")
    fixed_charge_paise: int = Field(default=0, ge=0)
    unit_rate_paise: int = Field(default=0, ge=0)
    slab_config: Optional[str] = None  # JSON string of slab tiers
    tax_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    effective_from: str = Field(..., description="YYYY-MM-DD")
    effective_to: Optional[str] = None

    @field_validator("rate_type")
    @classmethod
    def validate_rate_type(cls, v: str) -> str:
        allowed = {'Flat_Rate', 'Slab_Based', 'Time_Of_Use'}
        if v not in allowed:
            raise ValueError(f"Invalid rate_type: {v}. Must be one of {allowed}")
        return v


class UtilityTariffUpdateDTO(BaseModel):
    tariff_name: Optional[str] = None
    fixed_charge_paise: Optional[int] = Field(None, ge=0)
    unit_rate_paise: Optional[int] = Field(None, ge=0)
    slab_config: Optional[str] = None
    tax_percent: Optional[float] = Field(None, ge=0.0, le=100.0)
    effective_to: Optional[str] = None
    is_active: Optional[bool] = None


# =============================================================================
# 3. Utility Meters & Replacements
# =============================================================================

class UtilityMeterCreateDTO(BaseModel):
    meter_code: str = Field(..., min_length=2, max_length=32)
    meter_serial: str = Field(..., min_length=2, max_length=64)
    utility_type_id: int = Field(..., gt=0)
    meter_category: str = Field(default="Main_Incoming", description="Main_Incoming, Submeter, Check_Meter, Virtual_Meter")
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    room_id: Optional[int] = None
    facility_name: Optional[str] = None
    asset_id: Optional[int] = None
    parent_meter_id: Optional[int] = None
    meter_multiplier: float = Field(default=1.0, gt=0.0)
    initial_reading: float = Field(default=0.0, ge=0.0)
    responsible_department: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("meter_category")
    @classmethod
    def validate_meter_category(cls, v: str) -> str:
        allowed = {'Main_Incoming', 'Submeter', 'Check_Meter', 'Virtual_Meter'}
        if v not in allowed:
            raise ValueError(f"Invalid meter_category: {v}. Must be one of {allowed}")
        return v


class UtilityMeterUpdateDTO(BaseModel):
    meter_serial: Optional[str] = None
    meter_category: Optional[str] = None
    hostel_id: Optional[int] = None
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    room_id: Optional[int] = None
    facility_name: Optional[str] = None
    asset_id: Optional[int] = None
    parent_meter_id: Optional[int] = None
    meter_multiplier: Optional[float] = Field(None, gt=0.0)
    status: Optional[str] = None
    responsible_department: Optional[str] = None
    next_reading_date: Optional[str] = None
    notes: Optional[str] = None


class UtilityMeterReplacementDTO(BaseModel):
    new_meter_id: int = Field(..., gt=0)
    old_meter_final_reading: float = Field(..., ge=0.0)
    new_meter_initial_reading: float = Field(default=0.0, ge=0.0)
    reason: str = Field(..., min_length=5)
    notes: Optional[str] = None


# =============================================================================
# 4. Utility Meter Readings
# =============================================================================

class UtilityReadingCreateDTO(BaseModel):
    meter_id: int = Field(..., gt=0)
    reading_value: float = Field(..., ge=0.0)
    reading_date: Optional[str] = None  # YYYY-MM-DD HH:MM:SS or defaults to now
    reading_method: str = Field(default="Manual_Entry", description="Manual_Entry, Bulk_Import, API_Integration, Smart_Meter_IoT")
    is_rollover: bool = False
    remarks: Optional[str] = None
    photo_url: Optional[str] = None

    @field_validator("reading_method")
    @classmethod
    def validate_method(cls, v: str) -> str:
        allowed = {'Manual_Entry', 'Bulk_Import', 'API_Integration', 'Smart_Meter_IoT'}
        if v not in allowed:
            raise ValueError(f"Invalid reading_method: {v}. Must be one of {allowed}")
        return v


class UtilityReadingVerifyDTO(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected")
    remarks: Optional[str] = None


class UtilityReadingCorrectionDTO(BaseModel):
    corrected_value: float = Field(..., ge=0.0)
    reason_for_correction: str = Field(..., min_length=5)


# =============================================================================
# 5. Anomalies & Leakage Detection
# =============================================================================

class UtilityAnomalyCreateDTO(BaseModel):
    meter_id: int = Field(..., gt=0)
    reading_id: Optional[int] = None
    anomaly_type: str = Field(..., description="Sudden_Spike, Water_Leak_Suspected, Overnight_Excess, Unexpected_Drop, Negative_Consumption, Historical_Deviation")
    severity: str = Field(default="Medium", description="Low, Medium, High, Critical")
    expected_units: float = Field(default=0.0, ge=0.0)
    actual_units: float = Field(..., ge=0.0)
    investigation_notes: Optional[str] = None

    @field_validator("anomaly_type")
    @classmethod
    def validate_anomaly_type(cls, v: str) -> str:
        allowed = {'Sudden_Spike', 'Water_Leak_Suspected', 'Overnight_Excess', 'Unexpected_Drop', 'Negative_Consumption', 'Historical_Deviation'}
        if v not in allowed:
            raise ValueError(f"Invalid anomaly_type: {v}. Must be one of {allowed}")
        return v


class UtilityAnomalyUpdateDTO(BaseModel):
    status: str = Field(..., description="Investigating, Confirmed_Leak, Confirmed_Fault, False_Alarm, Resolved, Closed")
    assigned_user_id: Optional[int] = None
    investigation_notes: Optional[str] = None
    dispatch_maintenance: bool = False
    maintenance_description: Optional[str] = None


# =============================================================================
# 6. Water Deliveries
# =============================================================================

class UtilityWaterDeliveryCreateDTO(BaseModel):
    hostel_id: int = Field(..., gt=0)
    supplier_id: Optional[int] = None
    source_type: str = Field(default="Tanker_Supply", description="Municipal_Supply, Borewell, Tanker_Supply, Rainwater_Harvesting, Bottled_Water")
    quantity_kilolitres: float = Field(..., gt=0.0)
    cost_paise: int = Field(default=0, ge=0)
    delivery_date: Optional[str] = None
    vehicle_number: Optional[str] = None
    delivery_challan_no: Optional[str] = None
    bill_reference: Optional[str] = None
    remarks: Optional[str] = None


# =============================================================================
# 7. Generator & Fuel Logs
# =============================================================================

class UtilityGeneratorLogCreateDTO(BaseModel):
    generator_asset_id: int = Field(..., gt=0)
    hostel_id: int = Field(..., gt=0)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    running_hours: float = Field(..., ge=0.0)
    fuel_consumed_litres: float = Field(default=0.0, ge=0.0)
    energy_generated_kwh: float = Field(default=0.0, ge=0.0)
    fuel_cost_paise: int = Field(default=0, ge=0)
    maintenance_reference: Optional[str] = None
    remarks: Optional[str] = None


# =============================================================================
# 8. Solar Energy Generation
# =============================================================================

class UtilitySolarLogCreateDTO(BaseModel):
    solar_asset_id: int = Field(..., gt=0)
    hostel_id: int = Field(..., gt=0)
    generation_date: Optional[str] = None
    gross_generation_kwh: float = Field(..., ge=0.0)
    self_consumption_kwh: float = Field(default=0.0, ge=0.0)
    grid_export_kwh: float = Field(default=0.0, ge=0.0)
    grid_import_kwh: float = Field(default=0.0, ge=0.0)
    irradiance_peak_hours: Optional[float] = Field(default=0.0, ge=0.0)
    remarks: Optional[str] = None


# =============================================================================
# 9. Utility Bills & Settlement
# =============================================================================

class UtilityBillCreateDTO(BaseModel):
    bill_number: str = Field(..., min_length=2, max_length=64)
    utility_type_id: int = Field(..., gt=0)
    supplier_id: Optional[int] = None
    meter_id: Optional[int] = None
    hostel_id: Optional[int] = None
    billing_period_start: str = Field(..., description="YYYY-MM-DD")
    billing_period_end: str = Field(..., description="YYYY-MM-DD")
    billed_consumption: float = Field(default=0.0, ge=0.0)
    tariff_id: Optional[int] = None
    fixed_charges_paise: int = Field(default=0, ge=0)
    consumption_charges_paise: int = Field(default=0, ge=0)
    additional_charges_paise: int = Field(default=0, ge=0)
    taxes_paise: int = Field(default=0, ge=0)
    total_amount_paise: int = Field(..., ge=0)
    due_date: str = Field(..., description="YYYY-MM-DD")


class UtilityBillUpdateDTO(BaseModel):
    verification_status: Optional[str] = None
    payment_status: Optional[str] = None
    payment_reference: Optional[str] = None
    payment_date: Optional[str] = None


class UtilityBillPaymentDTO(BaseModel):
    payment_reference: str = Field(..., min_length=2)
    payment_date: Optional[str] = None
    payment_notes: Optional[str] = None


# =============================================================================
# 10. Cost & Consumption Allocations
# =============================================================================

class UtilityCostAllocationCreateDTO(BaseModel):
    bill_id: int = Field(..., gt=0)
    target_entity_type: str = Field(..., description="Hostel, Building, Floor, Department, Mess, Common_Area")
    target_entity_id: int = Field(..., gt=0)
    allocation_method: str = Field(default="Submeter_Reading", description="Submeter_Reading, Fixed_Percentage, Floor_Area, Occupancy_Beds, Custom_Ratio")
    allocation_basis_value: float = Field(default=1.0, gt=0.0)
    allocated_percentage: float = Field(..., ge=0.0, le=100.0)
    allocated_units: float = Field(default=0.0, ge=0.0)
    allocated_cost_paise: int = Field(..., ge=0)
    allocation_period: str = Field(..., description="YYYY-MM or YYYY-QX")


# =============================================================================
# 11. Conservation Targets
# =============================================================================

class UtilityConservationTargetCreateDTO(BaseModel):
    utility_type_id: int = Field(..., gt=0)
    hostel_id: int = Field(..., gt=0)
    target_period: str = Field(..., description="YYYY-MM or YYYY-QX")
    target_units: float = Field(..., gt=0.0)
    budget_limit_paise: int = Field(default=0, ge=0)
    remarks: Optional[str] = None


class UtilityConservationTargetUpdateDTO(BaseModel):
    target_units: Optional[float] = Field(None, gt=0.0)
    budget_limit_paise: Optional[int] = Field(None, ge=0)
    status: Optional[str] = None
    remarks: Optional[str] = None
