"""Pydantic DTOs for Module 4.8: Laundry Management & QR-Based Tracking.
Provides strong validation for services, orders, garments, QR identifiers, scan events,
processing batches, quality inspections, deliveries, exceptions, and invoices.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


# =============================================================================
# Laundry Services & Pricing
# =============================================================================

class LaundryServiceCreateDTO(BaseModel):
    service_code: str = Field(..., min_length=2, max_length=32, description="Unique code e.g. SRV-WASH-REG")
    service_name: str = Field(..., min_length=2, max_length=128, description="Display title for service")
    service_category: str = Field(..., description="Regular_Wash, Wash_And_Iron, Iron_Only, Dry_Clean, Delicate, Heavy_Linen, Special_Treatment")
    pricing_method: str = Field(default="Per_Item", description="Per_Item, Per_Kg, Per_Order, Fixed_Charge, Complimentary")
    unit_price_paise: int = Field(default=0, ge=0, description="Price in integer paise (1 INR = 100 paise)")
    estimated_hours: float = Field(default=24.0, gt=0, description="Standard turnaround hours")
    description: Optional[str] = None
    applicable_item_types: Optional[str] = None

    @field_validator("service_category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {'Regular_Wash', 'Wash_And_Iron', 'Iron_Only', 'Dry_Clean', 'Delicate', 'Heavy_Linen', 'Special_Treatment'}
        if v not in allowed:
            raise ValueError(f"Invalid service_category: {v}. Must be one of {allowed}")
        return v

    @field_validator("pricing_method")
    @classmethod
    def validate_pricing_method(cls, v: str) -> str:
        allowed = {'Per_Item', 'Per_Kg', 'Per_Order', 'Fixed_Charge', 'Complimentary'}
        if v not in allowed:
            raise ValueError(f"Invalid pricing_method: {v}. Must be one of {allowed}")
        return v


class LaundryServiceUpdateDTO(BaseModel):
    service_name: Optional[str] = None
    unit_price_paise: Optional[int] = Field(None, ge=0)
    estimated_hours: Optional[float] = Field(None, gt=0)
    description: Optional[str] = None
    applicable_item_types: Optional[str] = None
    is_active: Optional[bool] = None


# =============================================================================
# Laundry Order & Garment Items
# =============================================================================

class LaundryOrderItemCreateDTO(BaseModel):
    item_category: str = Field(..., description="Shirt, T_Shirt, Trousers, Jeans, Jacket, Uniform, Bedsheet, Blanket, Towel, Undergarment, Ethnic_Wear, Other")
    description: str = Field(..., min_length=2, max_length=255)
    quantity: int = Field(default=1, ge=1)
    color: Optional[str] = None
    brand: Optional[str] = None
    condition_at_intake: str = Field(default="Good", description="Good, Worn, Torn, Stained, Missing_Button, Faded, Damaged")
    damage_notes: Optional[str] = None
    service_id: int = Field(..., gt=0)
    unit_price_paise: Optional[int] = Field(default=0, ge=0)

    @field_validator("item_category")
    @classmethod
    def validate_item_category(cls, v: str) -> str:
        allowed = {'Shirt', 'T_Shirt', 'Trousers', 'Jeans', 'Jacket', 'Uniform', 'Bedsheet', 'Blanket', 'Towel', 'Undergarment', 'Ethnic_Wear', 'Other'}
        if v not in allowed:
            raise ValueError(f"Invalid item_category: {v}. Must be one of {allowed}")
        return v

    @field_validator("condition_at_intake")
    @classmethod
    def validate_condition(cls, v: str) -> str:
        allowed = {'Good', 'Worn', 'Torn', 'Stained', 'Missing_Button', 'Faded', 'Damaged'}
        if v not in allowed:
            raise ValueError(f"Invalid condition_at_intake: {v}. Must be one of {allowed}")
        return v


class LaundryOrderCreateDTO(BaseModel):
    student_id: int = Field(..., gt=0)
    hostel_id: Optional[int] = None
    room_id: Optional[int] = None
    priority: str = Field(default="Standard", description="Express, Standard, Economy")
    items: List[LaundryOrderItemCreateDTO] = Field(..., min_length=1)
    special_instructions: Optional[str] = None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        allowed = {'Express', 'Standard', 'Economy'}
        if v not in allowed:
            raise ValueError(f"Invalid priority: {v}. Must be one of {allowed}")
        return v


class LaundryOrderIntakeDTO(BaseModel):
    received_weight_kg: float = Field(..., ge=0.0)
    intake_notes: Optional[str] = None
    verified_item_count: Optional[int] = Field(None, ge=1)
    item_conditions: Optional[Dict[str, str]] = None  # map item_id -> condition / damage notes


class LaundryOrderUpdateDTO(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    special_instructions: Optional[str] = None
    intake_notes: Optional[str] = None


# =============================================================================
# QR Identifiers & Scanning
# =============================================================================

class LaundryQRGenerateDTO(BaseModel):
    entity_type: str = Field(..., description="Order, Item, Batch")
    entity_id: int = Field(..., gt=0)
    label_text: Optional[str] = None

    @field_validator("entity_type")
    @classmethod
    def validate_entity_type(cls, v: str) -> str:
        allowed = {'Order', 'Item', 'Batch'}
        if v not in allowed:
            raise ValueError(f"Invalid entity_type: {v}. Must be one of {allowed}")
        return v


class LaundryScanEventDTO(BaseModel):
    qr_token: str = Field(..., min_length=5, max_length=128)
    station: str = Field(..., description="Intake, Sorting, Washing, Drying, Ironing, Folding, Quality_Check, Dispatch, Delivery")
    action_taken: str = Field(..., min_length=2, max_length=128)
    device_info: Optional[str] = None
    remarks: Optional[str] = None

    @field_validator("station")
    @classmethod
    def validate_station(cls, v: str) -> str:
        allowed = {'Intake', 'Sorting', 'Washing', 'Drying', 'Ironing', 'Folding', 'Quality_Check', 'Dispatch', 'Delivery'}
        if v not in allowed:
            raise ValueError(f"Invalid station: {v}. Must be one of {allowed}")
        return v


# =============================================================================
# Processing Batches & Routing
# =============================================================================

class LaundryBatchCreateDTO(BaseModel):
    batch_name: str = Field(..., min_length=2, max_length=128)
    service_category: str = Field(..., description="Regular_Wash, Wash_And_Iron, Iron_Only, Dry_Clean, Delicate, Heavy_Linen, Special_Treatment")
    assigned_staff_id: Optional[int] = None
    machine_asset_id: Optional[int] = None
    item_ids: Optional[List[int]] = None
    remarks: Optional[str] = None


class LaundryBatchUpdateDTO(BaseModel):
    current_station: Optional[str] = None
    status: Optional[str] = None
    assigned_staff_id: Optional[int] = None
    machine_asset_id: Optional[int] = None
    remarks: Optional[str] = None


# =============================================================================
# Quality Control & Inspection
# =============================================================================

class LaundryQualityInspectionDTO(BaseModel):
    order_id: int = Field(..., gt=0)
    item_id: Optional[int] = None
    cleanliness_check: str = Field(default="Pass", description="Pass, Fail")
    dryness_check: str = Field(default="Pass", description="Pass, Fail")
    ironing_check: str = Field(default="Pass", description="Pass, Fail")
    folding_check: str = Field(default="Pass", description="Pass, Fail")
    packaging_check: str = Field(default="Pass", description="Pass, Fail")
    overall_result: str = Field(..., description="Pass, Fail, Rework_Required")
    rework_stage: Optional[str] = Field(None, description="Sorting, Washing, Drying, Ironing, Folding, None")
    remarks: Optional[str] = None

    @field_validator("overall_result")
    @classmethod
    def validate_result(cls, v: str) -> str:
        allowed = {'Pass', 'Fail', 'Rework_Required'}
        if v not in allowed:
            raise ValueError(f"Invalid overall_result: {v}. Must be one of {allowed}")
        return v


# =============================================================================
# Deliveries & Handover
# =============================================================================

class LaundryDeliveryItemDTO(BaseModel):
    item_id: int = Field(..., gt=0)
    delivered_status: str = Field(default="Delivered", description="Delivered, Retained_For_Rework, Missing")
    notes: Optional[str] = None


class LaundryDeliveryCreateDTO(BaseModel):
    order_id: int = Field(..., gt=0)
    delivery_type: str = Field(default="Full", description="Full, Partial")
    items: List[LaundryDeliveryItemDTO] = Field(..., min_length=1)
    student_acknowledgement: Optional[str] = None
    student_signature_pin: Optional[str] = None
    delivery_notes: Optional[str] = None


# =============================================================================
# Exception Cases & Claims
# =============================================================================

class LaundryExceptionCaseCreateDTO(BaseModel):
    order_id: int = Field(..., gt=0)
    item_id: Optional[int] = None
    incident_category: str = Field(..., description="Missing_Item, Damaged_Garment, Color_Bleed, Wrong_Delivery, Count_Discrepancy, Unclaimed")
    severity: str = Field(default="Medium", description="Low, Medium, High, Critical")
    description: str = Field(..., min_length=5)
    evidence_photo_url: Optional[str] = None

    @field_validator("incident_category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {'Missing_Item', 'Damaged_Garment', 'Color_Bleed', 'Wrong_Delivery', 'Count_Discrepancy', 'Unclaimed'}
        if v not in allowed:
            raise ValueError(f"Invalid incident_category: {v}. Must be one of {allowed}")
        return v


class LaundryExceptionCaseUpdateDTO(BaseModel):
    resolution_status: Optional[str] = None
    assigned_staff_id: Optional[int] = None
    investigation_notes: Optional[str] = None
    compensation_paise: Optional[int] = Field(None, ge=0)
    resolution_notes: Optional[str] = None


# =============================================================================
# Invoices & Billing
# =============================================================================

class LaundryInvoiceCreateDTO(BaseModel):
    order_id: int = Field(..., gt=0)
    discount_paise: int = Field(default=0, ge=0)
    tax_paise: int = Field(default=0, ge=0)
    payment_status: str = Field(default="Pending", description="Pending, Paid, Included_In_Fee, Refunded")
    payment_reference: Optional[str] = None


class LaundryInvoiceUpdateDTO(BaseModel):
    payment_status: Optional[str] = None
    payment_reference: Optional[str] = None
    payment_date: Optional[str] = None


# =============================================================================
# Machinery & Equipment Assignments
# =============================================================================

class LaundryEquipmentAssignmentCreateDTO(BaseModel):
    asset_id: int = Field(..., gt=0)
    batch_id: Optional[int] = None
    condition_at_checkout: str = Field(default="Good")
    notes: Optional[str] = None


class LaundryEquipmentCheckinDTO(BaseModel):
    condition_at_checkin: str = Field(default="Good")
    report_fault: bool = False
    fault_description: Optional[str] = None
    fault_severity: Optional[str] = Field(default="Medium", description="Low, Medium, High, Critical")
    notes: Optional[str] = None


# =============================================================================
# Consumables & Inventory
# =============================================================================

class LaundryMaterialRequestDTO(BaseModel):
    batch_id: Optional[int] = None
    order_id: Optional[int] = None
    inventory_item_id: int = Field(..., gt=0)
    quantity_requested: float = Field(..., gt=0.0)


class LaundryMaterialIssueDTO(BaseModel):
    quantity_issued: float = Field(..., gt=0.0)
    unit_cost_paise: Optional[int] = Field(default=0, ge=0)


class LaundryMaterialReturnDTO(BaseModel):
    quantity_used: float = Field(..., ge=0.0)
    quantity_returned: float = Field(..., ge=0.0)


# =============================================================================
# SLA Policies
# =============================================================================

class LaundrySLAPolicyCreateDTO(BaseModel):
    service_category: str = Field(..., description="Regular_Wash, Wash_And_Iron, Iron_Only, Dry_Clean, Delicate, Heavy_Linen, Special_Treatment")
    priority: str = Field(default="Standard")
    standard_turnaround_hours: float = Field(..., gt=0.0)
    express_turnaround_hours: float = Field(..., gt=0.0)
    escalation_threshold_hours: float = Field(..., gt=0.0)


class LaundrySLAPolicyUpdateDTO(BaseModel):
    standard_turnaround_hours: Optional[float] = Field(None, gt=0.0)
    express_turnaround_hours: Optional[float] = Field(None, gt=0.0)
    escalation_threshold_hours: Optional[float] = Field(None, gt=0.0)
    is_active: Optional[bool] = None
