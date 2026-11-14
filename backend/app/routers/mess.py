from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.services.auth_dependencies import get_current_user
from backend.app.models.mess_dto import (
    MessMenuCreate,
    MessMenuUpdate,
    MessSubscriptionCreate,
    MessSubscriptionUpdate,
    MealAttendanceCreate,
    MealAttendanceCorrection,
    MealAttendanceQRVerify,
    MessRebateCreate,
    MessRebateDecision,
    KitchenRecipeCreate,
    KitchenRecipeUpdate,
    KitchenBOMCalculationRequest,
    KitchenProductionLogCreate,
    KitchenRationRequisitionCreate,
    KitchenRationRequisitionIssue,
    KitchenHygieneAuditCreate,
)
from backend.app.services.mess_service import MessService

mess_router = APIRouter(prefix="/api/v1/mess", tags=["Mess Management"])


# ==========================================
# 1. MESS MENU ENDPOINTS
# ==========================================

@mess_router.get("/menus", summary="List mess menus with date, day, meal, and hostel filters")
def list_menus(
    menu_date: Optional[str] = Query(None, description="Date in YYYY-MM-DD"),
    day_of_week: Optional[str] = Query(None, description="Day of week"),
    meal_type: Optional[str] = Query(None, description="Meal type"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    status: Optional[str] = Query(None, description="Status filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "menu_date": menu_date,
        "day_of_week": day_of_week,
        "meal_type": meal_type,
        "hostel_id": hostel_id,
        "status": status
    }
    return MessService.get_menus(filters, current_user)


@mess_router.post("/menus", status_code=status.HTTP_201_CREATED, summary="Create a new daily/weekly mess menu")
def create_menu(
    payload: MessMenuCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.create_menu(payload, current_user)


@mess_router.get("/menus/{id}", summary="Get mess menu details by ID")
def get_menu(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.get_menu(id, current_user)


@mess_router.put("/menus/{id}", summary="Update a mess menu")
def update_menu(
    id: int,
    payload: MessMenuUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.update_menu(id, payload, current_user)


@mess_router.delete("/menus/{id}", summary="Cancel or remove a mess menu")
def delete_menu(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.delete_menu(id, current_user)


# ==========================================
# 2. MESS SUBSCRIPTION ENDPOINTS
# ==========================================

@mess_router.get("/subscriptions", summary="List mess subscriptions with filters")
def list_subscriptions(
    student_id: Optional[int] = Query(None, description="Filter by student ID"),
    hostel_id: Optional[int] = Query(None, description="Filter by hostel ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    plan_type: Optional[str] = Query(None, description="Filter by plan type"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "student_id": student_id,
        "hostel_id": hostel_id,
        "status": status,
        "plan_type": plan_type
    }
    return MessService.get_subscriptions(filters, current_user)


@mess_router.post("/subscriptions", status_code=status.HTTP_201_CREATED, summary="Enroll student in mess subscription")
def create_subscription(
    payload: MessSubscriptionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.create_subscription(payload, current_user)


@mess_router.get("/subscriptions/{id}", summary="Get mess subscription by ID")
def get_subscription(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.get_subscription(id, current_user)


@mess_router.post("/subscriptions/{id}/suspend", summary="Suspend student mess subscription")
def suspend_subscription(
    id: int,
    reason: str = Query("Suspended on student request", description="Reason for suspension"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.update_subscription_status(id, "Suspended", reason, current_user)


@mess_router.post("/subscriptions/{id}/renew", summary="Renew student mess subscription")
def renew_subscription(
    id: int,
    reason: str = Query("Renewed subscription", description="Renewal notes"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.update_subscription_status(id, "Active", reason, current_user)


@mess_router.post("/subscriptions/{id}/cancel", summary="Cancel student mess subscription")
def cancel_subscription(
    id: int,
    reason: str = Query("Subscription cancelled", description="Cancellation reason"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.update_subscription_status(id, "Cancelled", reason, current_user)


# ==========================================
# 3. MEAL ATTENDANCE ENDPOINTS
# ==========================================

@mess_router.get("/attendance", summary="List meal attendance records")
def list_attendance(
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD"),
    student_id: Optional[int] = Query(None, description="Filter by student ID"),
    meal_type: Optional[str] = Query(None, description="Filter by meal type"),
    hostel_id: Optional[int] = Query(None, description="Filter by hostel ID"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "date": date,
        "student_id": student_id,
        "meal_type": meal_type,
        "hostel_id": hostel_id
    }
    return MessService.get_attendance(filters, current_user)


@mess_router.post("/attendance", status_code=status.HTTP_201_CREATED, summary="Record student meal attendance")
def record_attendance(
    payload: MealAttendanceCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.record_meal_attendance(payload, current_user)


@mess_router.post("/attendance/qr-verify", summary="Verify QR code and mark meal attendance")
def verify_qr_attendance(
    payload: MealAttendanceQRVerify,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.verify_qr_attendance(payload, current_user)


@mess_router.put("/attendance/{id}", summary="Correct a meal attendance entry with audit reason")
def correct_attendance(
    id: int,
    payload: MealAttendanceCorrection,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.correct_attendance(id, payload, current_user)


# ==========================================
# 4. MESS DASHBOARD
# ==========================================

@mess_router.get("/dashboard", summary="Mess real-time dashboard analytics")
def get_mess_dashboard(
    hostel_id: Optional[int] = Query(None, description="Optional hostel ID filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.get_mess_dashboard(hostel_id, current_user)


# ==========================================
# 5. MESS REPORTS & CSV EXPORT
# ==========================================

@mess_router.get("/reports/consumption", summary="Meal consumption report")
def get_meal_consumption_report(
    start_date: Optional[str] = Query(None, description="Start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="End date YYYY-MM-DD"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    from backend.app.services.mess_inventory_report_service import MessInventoryReportService
    return MessInventoryReportService.get_meal_consumption_report(start_date, end_date, hostel_id)


@mess_router.get("/reports/consumption/export", summary="Export meal consumption report as RFC 4180 CSV")
def export_meal_consumption_csv(
    start_date: Optional[str] = Query(None, description="Start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="End date YYYY-MM-DD"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    from fastapi.responses import StreamingResponse
    from backend.app.services.mess_inventory_report_service import MessInventoryReportService

    generator = MessInventoryReportService.stream_meal_consumption_csv(start_date, end_date, hostel_id)
    return StreamingResponse(
        generator,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=meal_consumption_report.csv"}
    )


# ==========================================
# M3.2: 6. MESS REBATES ENDPOINTS
# ==========================================

@mess_router.post("/rebates", status_code=status.HTTP_201_CREATED, summary="Request a mess rebate for leave period")
def request_mess_rebate(
    payload: MessRebateCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.request_rebate(payload, current_user)


@mess_router.get("/rebates", summary="List mess rebate applications")
def list_mess_rebates(
    student_id: Optional[int] = Query(None, description="Student ID filter"),
    status: Optional[str] = Query(None, description="Status filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"student_id": student_id, "status": status}
    return MessService.list_rebates(filters, current_user)


@mess_router.get("/rebates/{id}", summary="Get mess rebate details")
def get_mess_rebate(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.get_rebate(id, current_user)


@mess_router.put("/rebates/{id}/decision", summary="Approve or reject a mess rebate (Maker-Checker SoD)")
def decide_mess_rebate(
    id: int,
    decision: MessRebateDecision,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.decide_rebate(id, decision, current_user)


@mess_router.post("/rebates/{id}/credit", summary="Mark an approved mess rebate as credited to student")
def credit_mess_rebate(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.credit_rebate(id, current_user)


# ==========================================
# M3.2: 7. KITCHEN RECIPES & BOM ENDPOINTS
# ==========================================

@mess_router.post("/kitchen/recipes", status_code=status.HTTP_201_CREATED, summary="Create a kitchen recipe with BOM")
def create_kitchen_recipe(
    payload: KitchenRecipeCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.create_recipe(payload, current_user)


@mess_router.get("/kitchen/recipes", summary="List kitchen recipes")
def list_kitchen_recipes(
    meal_type: Optional[str] = Query(None, description="Meal type filter"),
    diet_type: Optional[str] = Query(None, description="Diet type filter"),
    is_active: Optional[bool] = Query(None, description="Active status filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"meal_type": meal_type, "diet_type": diet_type, "is_active": is_active}
    return MessService.list_recipes(filters)


@mess_router.get("/kitchen/recipes/{id}", summary="Get kitchen recipe details and BOM")
def get_kitchen_recipe(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.get_recipe(id)


@mess_router.put("/kitchen/recipes/{id}", summary="Update kitchen recipe")
def update_kitchen_recipe(
    id: int,
    payload: KitchenRecipeUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.update_recipe(id, payload, current_user)


@mess_router.post("/kitchen/recipes/{id}/calculate-bom", summary="Calculate BOM required ingredients for target headcount")
def calculate_recipe_bom(
    id: int,
    payload: KitchenBOMCalculationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.calculate_bom(id, payload.target_headcount)


# ==========================================
# M3.2: 8. KITCHEN PRODUCTION LOGS ENDPOINTS
# ==========================================

@mess_router.post("/kitchen/production-logs", status_code=status.HTTP_201_CREATED, summary="Record kitchen production log")
def create_production_log(
    payload: KitchenProductionLogCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.create_production_log(payload, current_user)


@mess_router.get("/kitchen/production-logs", summary="List kitchen production logs")
def list_production_logs(
    production_date: Optional[str] = Query(None, description="Production date filter"),
    meal_type: Optional[str] = Query(None, description="Meal type filter"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"production_date": production_date, "meal_type": meal_type, "hostel_id": hostel_id}
    return MessService.list_production_logs(filters)


# ==========================================
# M3.2: 9. KITCHEN RATION REQUISITIONS ENDPOINTS
# ==========================================

@mess_router.post("/kitchen/ration-requisitions", status_code=status.HTTP_201_CREATED, summary="Create a kitchen ration requisition")
def create_ration_requisition(
    payload: KitchenRationRequisitionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.create_ration_requisition(payload, current_user)


@mess_router.get("/kitchen/ration-requisitions", summary="List kitchen ration requisitions")
def list_ration_requisitions(
    status: Optional[str] = Query(None, description="Status filter"),
    requisition_date: Optional[str] = Query(None, description="Date filter"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"status": status, "requisition_date": requisition_date, "hostel_id": hostel_id}
    return MessService.list_ration_requisitions(filters)


@mess_router.get("/kitchen/ration-requisitions/{id}", summary="Get kitchen ration requisition details")
def get_ration_requisition(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.get_ration_requisition(id)


@mess_router.post("/kitchen/ration-requisitions/{id}/issue", summary="Issue kitchen ration from inventory stock")
def issue_ration_requisition(
    id: int,
    payload: KitchenRationRequisitionIssue,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.issue_ration_requisition(id, payload, current_user)


# ==========================================
# M3.2: 10. KITCHEN HYGIENE AUDITS ENDPOINTS
# ==========================================

@mess_router.post("/kitchen/hygiene-audits", status_code=status.HTTP_201_CREATED, summary="Submit kitchen food safety & hygiene audit")
def create_hygiene_audit(
    payload: KitchenHygieneAuditCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MessService.create_hygiene_audit(payload, current_user)


@mess_router.get("/kitchen/hygiene-audits", summary="List kitchen food safety & hygiene audits")
def list_hygiene_audits(
    audit_date: Optional[str] = Query(None, description="Audit date filter"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    overall_rating: Optional[str] = Query(None, description="Rating filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"audit_date": audit_date, "hostel_id": hostel_id, "overall_rating": overall_rating}
    return MessService.list_hygiene_audits(filters)
