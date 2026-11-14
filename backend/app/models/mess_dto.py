from datetime import date
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class MessMenuCreate(BaseModel):
    hostel_id: Optional[int] = Field(None, description="Hostel ID, or null for institutional master menu")
    menu_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="Specific calendar date (YYYY-MM-DD)")
    day_of_week: str = Field(..., pattern=r"^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)$")
    meal_type: str = Field(..., pattern=r"^(Breakfast|Lunch|Evening Snacks|Snacks|Dinner)$")
    title: Optional[str] = Field("", max_length=120)
    items_description: str = Field(..., min_length=3, max_length=1000)
    items: Optional[List[str]] = Field(default_factory=list)
    start_time: Optional[str] = Field("", max_length=10)
    end_time: Optional[str] = Field("", max_length=10)
    is_special: bool = False
    status: str = Field("Published", pattern=r"^(Draft|Published|Cancelled)$")


class MessMenuUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=120)
    items_description: Optional[str] = Field(None, min_length=3, max_length=1000)
    items: Optional[List[str]] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    is_special: Optional[bool] = None
    status: Optional[str] = Field(None, pattern=r"^(Draft|Published|Cancelled)$")
    cancelled_reason: Optional[str] = Field("", max_length=500)


class MessSubscriptionCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    hostel_id: Optional[int] = Field(None, gt=0)
    plan_type: str = Field(..., pattern=r"^(Monthly|Semester|Custom|Annual)$")
    diet_type: str = Field("Regular", pattern=r"^(Regular|Vegetarian|Non-Vegetarian|Jain|Special)$")
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    monthly_fee: float = Field(..., ge=0.0)
    is_exempted: bool = False
    exemption_reason: Optional[str] = Field("", max_length=500)
    remarks: Optional[str] = Field("", max_length=500)

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v: str, info) -> str:
        start = info.data.get("start_date")
        if start and v < start:
            raise ValueError("Subscription end_date cannot be earlier than start_date")
        return v


class MessSubscriptionUpdate(BaseModel):
    diet_type: Optional[str] = Field(None, pattern=r"^(Regular|Vegetarian|Non-Vegetarian|Jain|Special)$")
    end_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: Optional[str] = Field(None, pattern=r"^(Pending|Active|Suspended|Expired|Cancelled)$")
    remarks: Optional[str] = Field("", max_length=500)
    exemption_reason: Optional[str] = Field("", max_length=500)


class MealAttendanceCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    meal_type: str = Field(..., pattern=r"^(Breakfast|Lunch|Evening Snacks|Snacks|Dinner)$")
    verification_method: str = Field("Manual", pattern=r"^(Manual|QR_Scan|Biometric|RFID)$")
    hostel_id: Optional[int] = None


class MealAttendanceCorrection(BaseModel):
    status: str = Field(..., pattern=r"^(Present|Absent|Corrected|Cancelled)$")
    correction_reason: str = Field(..., min_length=5, max_length=500)


class MealAttendanceQRVerify(BaseModel):
    qr_data: str = Field(..., min_length=1, description="Student enrollment number or ID")
    meal_type: str = Field(..., pattern=r"^(Breakfast|Lunch|Evening Snacks|Snacks|Dinner)$")
    hostel_id: Optional[int] = None


# ==========================================
# M3.2: MESS REBATES, RECIPES & KITCHEN OPS DTOs
# ==========================================

class MessRebateCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    reason: str = Field(..., min_length=3, max_length=500)
    leave_id: Optional[int] = None
    daily_rebate_rate_paise: Optional[int] = Field(None, ge=0)

    @field_validator("end_date")
    @classmethod
    def validate_rebate_dates(cls, v: str, info) -> str:
        start = info.data.get("start_date")
        if start and v < start:
            raise ValueError("Rebate end_date cannot be earlier than start_date")
        return v


class MessRebateDecision(BaseModel):
    status: str = Field(..., pattern=r"^(Approved|Rejected)$")
    decision_notes: Optional[str] = Field(None, max_length=500)


class MessRebateResponse(BaseModel):
    id: int
    rebate_reference: str
    student_id: int
    student_name: Optional[str] = None
    enrollment_no: Optional[str] = None
    room_number: Optional[str] = None
    subscription_id: Optional[int] = None
    leave_id: Optional[int] = None
    start_date: str
    end_date: str
    total_days: int
    daily_rebate_rate_paise: int
    total_rebate_paise: int
    reason: str
    status: str
    requested_by: Optional[int] = None
    approved_by: Optional[int] = None
    decision_date: Optional[str] = None
    decision_notes: Optional[str] = None
    created_at: Optional[str] = None


class KitchenRecipeIngredientDTO(BaseModel):
    item_id: int = Field(..., gt=0)
    quantity_per_yield: float = Field(..., gt=0)
    unit: str = Field(..., min_length=1, max_length=30)
    notes: Optional[str] = Field(None, max_length=255)
    item_name: Optional[str] = None
    item_code: Optional[str] = None


class KitchenRecipeCreate(BaseModel):
    recipe_name: str = Field(..., min_length=2, max_length=150)
    meal_type: str = Field(..., pattern=r"^(Breakfast|Lunch|Evening Snacks|Snacks|Dinner)$")
    category: str = Field("Main Course", max_length=100)
    diet_type: str = Field("Regular", pattern=r"^(Regular|Vegetarian|Non-Vegetarian|Jain|Special)$")
    base_yield_servings: int = Field(100, gt=0)
    preparation_instructions: Optional[str] = None
    allergens: Optional[str] = None
    is_active: bool = True
    ingredients: List[KitchenRecipeIngredientDTO] = Field(default_factory=list)


class KitchenRecipeUpdate(BaseModel):
    recipe_name: Optional[str] = Field(None, min_length=2, max_length=150)
    meal_type: Optional[str] = Field(None, pattern=r"^(Breakfast|Lunch|Evening Snacks|Snacks|Dinner)$")
    category: Optional[str] = Field(None, max_length=100)
    diet_type: Optional[str] = Field(None, pattern=r"^(Regular|Vegetarian|Non-Vegetarian|Jain|Special)$")
    base_yield_servings: Optional[int] = Field(None, gt=0)
    preparation_instructions: Optional[str] = None
    allergens: Optional[str] = None
    is_active: Optional[bool] = None
    ingredients: Optional[List[KitchenRecipeIngredientDTO]] = None


class KitchenRecipeResponse(BaseModel):
    id: int
    recipe_name: str
    meal_type: str
    category: str
    diet_type: str
    base_yield_servings: int
    preparation_instructions: Optional[str] = None
    allergens: Optional[str] = None
    is_active: bool
    created_by: Optional[int] = None
    created_at: Optional[str] = None
    ingredients: List[KitchenRecipeIngredientDTO] = Field(default_factory=list)


class KitchenBOMCalculationRequest(BaseModel):
    target_headcount: int = Field(..., gt=0)


class KitchenProductionLogCreate(BaseModel):
    production_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    meal_type: str = Field(..., pattern=r"^(Breakfast|Lunch|Evening Snacks|Snacks|Dinner)$")
    hostel_id: Optional[int] = None
    expected_headcount: int = Field(..., ge=0)
    actual_portions_prepared: Optional[int] = Field(None, ge=0)
    actual_portions_served: Optional[int] = Field(None, ge=0)
    actual_headcount: Optional[int] = Field(None, ge=0)
    leftover_portions: Optional[int] = Field(0, ge=0)
    food_waste_kg: Optional[float] = Field(None, ge=0.0)
    leftover_quantity_kg: Optional[float] = Field(None, ge=0.0)
    cooking_start_time: Optional[str] = None
    cooking_end_time: Optional[str] = None
    supervisor_notes: Optional[str] = None
    wastage_notes: Optional[str] = None
    recipe_ids: Optional[List[int]] = Field(default_factory=list)
    status: Optional[str] = "Completed"


class KitchenProductionLogResponse(BaseModel):
    id: int
    production_date: str
    hostel_id: Optional[int] = None
    hostel_name: Optional[str] = None
    meal_type: str
    expected_headcount: int
    actual_portions_prepared: Optional[int] = None
    actual_portions_served: Optional[int] = None
    actual_headcount: Optional[int] = None
    leftover_portions: Optional[int] = 0
    food_waste_kg: Optional[float] = 0.0
    leftover_quantity_kg: Optional[float] = 0.0
    head_chef_id: Optional[int] = None
    supervisor_notes: Optional[str] = None
    created_at: Optional[str] = None
    status: Optional[str] = "Completed"


class KitchenRationRequisitionItemDTO(BaseModel):
    item_id: int = Field(..., gt=0)
    requested_quantity: float = Field(..., gt=0)
    unit: str = Field(..., min_length=1, max_length=30)
    issued_quantity: Optional[float] = Field(0.0, ge=0.0)
    notes: Optional[str] = None
    item_name: Optional[str] = None
    item_code: Optional[str] = None
    stock_available: Optional[float] = None
    status: Optional[str] = "Pending"


class KitchenRationRequisitionCreate(BaseModel):
    requisition_number: Optional[str] = None
    requisition_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    meal_type: str = Field(..., pattern=r"^(Breakfast|Lunch|Evening Snacks|Snacks|Dinner|All_Day)$")
    hostel_id: Optional[int] = None
    shift: Optional[str] = Field("Morning", max_length=50)
    remarks: Optional[str] = None
    items: List[KitchenRationRequisitionItemDTO] = Field(..., min_length=1)


class KitchenRationRequisitionIssue(BaseModel):
    issued_items: List[KitchenRationRequisitionItemDTO]
    notes: Optional[str] = None


class KitchenRationRequisitionResponse(BaseModel):
    id: int
    requisition_number: Optional[str] = None
    requisition_reference: Optional[str] = None
    requisition_date: str
    meal_type: str
    hostel_id: Optional[int] = None
    shift: Optional[str] = "Morning"
    status: str
    requested_by: Optional[int] = None
    issued_by: Optional[int] = None
    issued_at: Optional[str] = None
    remarks: Optional[str] = None
    created_at: Optional[str] = None
    items: List[KitchenRationRequisitionItemDTO] = Field(default_factory=list)


class KitchenHygieneAuditCreate(BaseModel):
    audit_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    audit_reference: Optional[str] = None
    hostel_id: Optional[int] = None
    refrigerator_temp_c: Optional[float] = None
    deep_freezer_temp_c: Optional[float] = None
    hot_holding_temp_c: Optional[float] = None
    food_sanitation_rating: Optional[int] = Field(None, ge=1, le=5)
    personal_hygiene_rating: Optional[int] = Field(None, ge=1, le=5)
    pest_control_status: str = Field("Compliant", pattern=r"^(Compliant|Action_Required|Critical_Infestation|Observation|Non-Compliant)$")
    water_testing_status: Optional[str] = Field("Potable", pattern=r"^(Potable|Testing_Pending|Non_Potable)$")
    compliance_score: Optional[float] = Field(None, ge=0.0, le=100.0)
    cleanliness_score: Optional[int] = Field(None, ge=0, le=100)
    food_storage_score: Optional[int] = Field(None, ge=0, le=100)
    staff_hygiene_score: Optional[int] = Field(None, ge=0, le=100)
    temperature_logs_compliant: Optional[bool] = True
    overall_rating: Optional[str] = None
    observations: Optional[str] = None
    corrective_actions: Optional[str] = None
    corrective_actions_required: Optional[str] = None


class KitchenHygieneAuditResponse(BaseModel):
    id: int
    audit_date: str
    audit_reference: Optional[str] = None
    hostel_id: Optional[int] = None
    refrigerator_temp_c: Optional[float] = None
    deep_freezer_temp_c: Optional[float] = None
    hot_holding_temp_c: Optional[float] = None
    food_sanitation_rating: Optional[int] = None
    personal_hygiene_rating: Optional[int] = None
    pest_control_status: str
    water_testing_status: Optional[str] = "Potable"
    compliance_score: float
    cleanliness_score: Optional[int] = None
    overall_rating: Optional[str] = None
    corrective_actions: Optional[str] = None
    observations: Optional[str] = None
    audited_by: Optional[int] = None
    audited_by_name: Optional[str] = None
    created_at: Optional[str] = None
