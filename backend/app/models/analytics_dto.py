"""Pydantic DTOs for Module 4.28: Analytics, KPI & Executive Intelligence Platform (Phase 43)
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

# ============================================================================
# 1. Centralized KPI Management DTOs
# ============================================================================

class KPIRegisterCreateDTO(BaseModel):
    kpi_code: str = Field(..., min_length=3, max_length=50, description="Unique KPI identifier code")
    kpi_name: str = Field(..., min_length=3, max_length=150, description="Descriptive KPI name")
    description: str = Field(..., min_length=5, description="Purpose and business context of KPI")
    category: str = Field(..., description="Student_Admissions, Accommodation_Infrastructure, Financial_Management, Workforce_HR, Operations_Maintenance, Student_Welfare_Security, TQM_Quality, Institutional_Compliance, Executive_Governance")
    formula_definition: str = Field(..., description="Exact mathematical formula and inclusion rules")
    data_source: str = Field(..., description="Primary database table or service generating metric")
    measurement_unit: str = Field(..., description="Percentage, Count, Currency_INR, Duration_Hours, Duration_Days, Score_1_to_5, Rate_Per_100")
    target_value: float = Field(..., description="Target threshold")
    actual_value: Optional[float] = Field(0.0, description="Current computed value")
    warning_threshold: Optional[float] = None
    critical_threshold: Optional[float] = None
    reporting_frequency: Optional[str] = Field("Daily", description="Real_Time, Hourly, Daily, Weekly, Monthly, Quarterly, Annual")
    responsible_department_id: Optional[int] = None
    kpi_owner_id: Optional[int] = None
    status: Optional[str] = Field("On_Track", description="On_Track, Needs_Attention, Critical_Breach, Data_Unavailable")

class KPIRegisterUpdateDTO(BaseModel):
    kpi_name: Optional[str] = None
    description: Optional[str] = None
    target_value: Optional[float] = None
    actual_value: Optional[float] = None
    warning_threshold: Optional[float] = None
    critical_threshold: Optional[float] = None
    reporting_frequency: Optional[str] = None
    responsible_department_id: Optional[int] = None
    kpi_owner_id: Optional[int] = None
    status: Optional[str] = None
    is_active: Optional[int] = None

class KPIRegisterResponseDTO(BaseModel):
    id: int
    kpi_code: str
    kpi_name: str
    description: str
    category: str
    formula_definition: str
    data_source: str
    measurement_unit: str
    target_value: float
    actual_value: float
    warning_threshold: Optional[float]
    critical_threshold: Optional[float]
    reporting_frequency: str
    responsible_department_id: Optional[int]
    responsible_department_name: Optional[str] = None
    kpi_owner_id: Optional[int]
    kpi_owner_name: Optional[str] = None
    calculation_timestamp: Optional[str]
    data_freshness_seconds: int
    status: str
    is_active: int
    created_at: Optional[str]
    updated_at: Optional[str]

class KPISnapshotResponseDTO(BaseModel):
    id: int
    kpi_id: int
    kpi_code: Optional[str] = None
    period_start: str
    period_end: str
    period_type: str
    target_value: float
    actual_value: float
    variance_value: float
    variance_percentage: float
    status: str
    snapshot_notes: Optional[str]
    created_at: Optional[str]

# ============================================================================
# 2. Dashboard Widgets & Saved Views
# ============================================================================

class DashboardWidgetCreateDTO(BaseModel):
    widget_code: str = Field(..., min_length=3, max_length=50)
    widget_title: str = Field(..., min_length=3, max_length=150)
    widget_type: str = Field(..., description="KPI_Card, Line_Chart, Bar_Chart, Stacked_Bar, Donut_Chart, Data_Table, Gauge_Metric")
    kpi_code: Optional[str] = None
    target_role: str = Field(..., description="Target role e.g. super_admin, warden, accountant")
    display_order: Optional[int] = Field(0)
    refresh_interval_seconds: Optional[int] = Field(300)
    config_json: Optional[str] = None

class DashboardWidgetResponseDTO(BaseModel):
    id: int
    widget_code: str
    widget_title: str
    widget_type: str
    kpi_code: Optional[str]
    target_role: str
    display_order: int
    refresh_interval_seconds: int
    config_json: Optional[str]
    is_active: int
    created_at: Optional[str]

class SavedViewCreateDTO(BaseModel):
    view_name: str = Field(..., min_length=3, max_length=100)
    dashboard_type: str = Field(...)
    filters_json: Optional[str] = None
    date_range: Optional[str] = None
    is_default: Optional[int] = Field(0)

class SavedViewResponseDTO(BaseModel):
    id: int
    user_id: int
    view_name: str
    dashboard_type: str
    filters_json: Optional[str]
    date_range: Optional[str]
    is_default: int
    created_at: Optional[str]

# ============================================================================
# 3. Domain Analytics DTOs
# ============================================================================

class ExecutiveDashboardResponseDTO(BaseModel):
    active_students_count: int
    total_beds_count: int
    occupied_beds_count: int
    available_beds_count: int
    occupancy_percentage: float
    total_invoiced_amount: float
    total_collected_amount: float
    total_outstanding_dues: float
    fee_collection_rate_pct: float
    total_employees_count: int
    staff_attendance_rate_pct: float
    maintenance_resolution_rate_pct: float
    open_complaints_count: int
    average_student_satisfaction: float
    open_security_incidents_count: int
    monthly_medical_visits_count: int
    tqm_quality_score_pct: float
    compliance_score_pct: float
    active_kpis_summary: List[Dict[str, Any]]
    reporting_date: str
    data_freshness_seconds: int

class StudentAdmissionAnalyticsDTO(BaseModel):
    total_active_students: int
    students_by_department: List[Dict[str, Any]]
    students_by_hostel: List[Dict[str, Any]]
    admission_funnel: Dict[str, Any]
    conversion_rate_pct: float
    checkin_checkout_activity_30d: Dict[str, int]

class AccommodationAnalyticsDTO(BaseModel):
    total_rooms: int
    total_beds: int
    occupied_beds: int
    available_beds: int
    occupancy_rate_pct: float
    hostel_breakdown: List[Dict[str, Any]]
    maintenance_blocked_beds: int

class FinancialAnalyticsDTO(BaseModel):
    total_invoiced_amount: float
    total_collected_amount: float
    outstanding_dues_amount: float
    collection_rate_percentage: float
    payment_method_breakdown: List[Dict[str, Any]]
    monthly_collection_trends: List[Dict[str, Any]]
    scholarship_disbursements_total: float
    verified_expenses_total: float

class HRAnalyticsDTO(BaseModel):
    total_workforce_count: int
    employees_by_department: List[Dict[str, Any]]
    staff_attendance_percentage: float
    total_leave_applications_logged: int
    payroll_expenditure_mtd: float

class OperationalAnalyticsDTO(BaseModel):
    total_maintenance_requests: int
    completed_maintenance_requests: int
    maintenance_completion_rate_pct: float
    average_resolution_hours: float
    open_tasks_count: int
    overdue_tasks_count: int
    inventory_items_count: int
    low_stock_inventory_items_count: int
    total_purchase_orders_count: int

class WelfareSecurityAnalyticsDTO(BaseModel):
    total_complaints_logged: int
    resolved_complaints_count: int
    complaint_resolution_rate_pct: float
    grievances_by_category: List[Dict[str, Any]]
    total_security_incidents: int
    open_security_incidents: int
    total_visitor_passes_issued: int
    total_medical_prescriptions_issued: int
    total_emergency_cases_handled: int

class TQMComplianceAnalyticsDTO(BaseModel):
    tqm_quality_score_percentage: float
    total_quality_audits_count: int
    open_tqm_nonconformities_count: int
    capa_closure_rate_percentage: float
    q05_search_response_ms: float
    compliance_score_percentage: float
    total_compliance_requirements: int
    compliant_requirements_count: int
    overdue_deadlines_count: int
    high_critical_compliance_risks_count: int

class RoleDashboardResponseDTO(BaseModel):
    role_name: str
    display_title: str
    target_kpis: List[Dict[str, Any]]
    widgets: List[Dict[str, Any]]
    summary_metrics: Dict[str, Any]

class KPIDrillDownResponseDTO(BaseModel):
    kpi_code: str
    kpi_name: str
    category: str
    actual_value: float
    measurement_unit: str
    data_source: str
    total_underlying_records: int
    drill_down_records: List[Dict[str, Any]]
