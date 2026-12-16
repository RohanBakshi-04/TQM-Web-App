"""Pydantic DTOs for Module 4.29: Reporting, Report Builder & Scheduled Export Engine (Phase 44)
"""
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field

# ============================================================================
# 1. Filters & Aggregations
# ============================================================================

class ReportFilterItem(BaseModel):
    field: str = Field(..., description="Field/column name to filter on")
    operator: str = Field("EQ", description="EQ, NEQ, CONTAINS, GT, GTE, LT, LTE, IN, BETWEEN")
    value: Any = Field(..., description="Target value, list of values, or [min, max]")

class ReportAggregationItem(BaseModel):
    field: str
    function: str = Field("COUNT", description="COUNT, SUM, AVG, MIN, MAX")

# ============================================================================
# 2. Report Templates
# ============================================================================

class ReportTemplateCreateDTO(BaseModel):
    template_code: str = Field(..., min_length=3, max_length=50)
    template_name: str = Field(..., min_length=3, max_length=150)
    category: str = Field(..., description="Student_Admission, Accommodation, Financial, HR_Workforce, Operational, Student_Welfare_Security, TQM_Compliance, Executive")
    data_source: str = Field(..., description="Registered data source key")
    description: Optional[str] = None
    columns: List[str] = Field(..., min_length=1)
    default_filters: Optional[List[ReportFilterItem]] = None
    default_sort_column: Optional[str] = None
    default_sort_direction: Optional[str] = "ASC"
    group_by_column: Optional[str] = None
    aggregations: Optional[Dict[str, str]] = None

class ReportTemplateUpdateDTO(BaseModel):
    template_name: Optional[str] = None
    description: Optional[str] = None
    columns: Optional[List[str]] = None
    default_filters: Optional[List[ReportFilterItem]] = None
    default_sort_column: Optional[str] = None
    default_sort_direction: Optional[str] = None
    group_by_column: Optional[str] = None
    aggregations: Optional[Dict[str, str]] = None
    is_active: Optional[int] = None

class ReportTemplateResponseDTO(BaseModel):
    id: int
    template_code: str
    template_name: str
    category: str
    data_source: str
    description: Optional[str]
    columns: List[str]
    default_filters: Optional[List[Dict[str, Any]]] = None
    default_sort_column: Optional[str]
    default_sort_direction: str
    group_by_column: Optional[str]
    aggregations: Optional[Dict[str, str]] = None
    is_system_template: int
    is_active: int
    created_at: str

# ============================================================================
# 3. Report Execution & Builder Request
# ============================================================================

class ReportExecutionRequestDTO(BaseModel):
    template_code: Optional[str] = None
    data_source: Optional[str] = None
    category: Optional[str] = None
    report_title: Optional[str] = None
    columns: Optional[List[str]] = None
    filters: Optional[List[ReportFilterItem]] = None
    sort_column: Optional[str] = None
    sort_direction: Optional[str] = "ASC"
    group_by_column: Optional[str] = None
    aggregations: Optional[Dict[str, str]] = None
    page: Optional[int] = Field(1, ge=1)
    page_size: Optional[int] = Field(50, ge=1, le=1000)
    export_format: Optional[str] = Field("JSON", description="JSON, CSV, HTML, PDF, XLSX")

class ReportExecutionResponseDTO(BaseModel):
    execution_reference: str
    report_name: str
    category: str
    data_source: str
    total_records: int
    page: int
    page_size: int
    total_pages: int
    columns: List[str]
    records: List[Dict[str, Any]]
    summary_aggregates: Dict[str, Any]
    execution_duration_ms: float
    generated_at: str
    file_path: Optional[str] = None

# ============================================================================
# 4. Saved Report Configurations
# ============================================================================

class ReportSavedConfigCreateDTO(BaseModel):
    config_code: str = Field(..., min_length=3, max_length=50)
    config_name: str = Field(..., min_length=3, max_length=150)
    template_id: Optional[int] = None
    category: str
    data_source: str
    columns: List[str] = Field(..., min_length=1)
    filters: Optional[List[ReportFilterItem]] = None
    sort_column: Optional[str] = None
    sort_direction: Optional[str] = "ASC"
    group_by_column: Optional[str] = None
    aggregations: Optional[Dict[str, str]] = None
    export_format: Optional[str] = "CSV"
    page_size: Optional[int] = 50
    is_public: Optional[int] = 0

class ReportSavedConfigResponseDTO(BaseModel):
    id: int
    config_code: str
    config_name: str
    template_id: Optional[int]
    category: str
    data_source: str
    user_id: int
    columns: List[str]
    filters: Optional[List[Dict[str, Any]]] = None
    sort_column: Optional[str]
    sort_direction: str
    group_by_column: Optional[str]
    aggregations: Optional[Dict[str, str]] = None
    export_format: str
    page_size: int
    is_public: int
    created_at: str

# ============================================================================
# 5. Scheduled Reports
# ============================================================================

class ReportScheduleCreateDTO(BaseModel):
    schedule_code: str = Field(..., min_length=3, max_length=50)
    schedule_name: str = Field(..., min_length=3, max_length=150)
    template_id: Optional[int] = None
    saved_config_id: Optional[int] = None
    frequency: str = Field(..., description="Daily, Weekly, Monthly, Quarterly, Annual")
    execution_time: Optional[str] = "06:00"
    day_of_week: Optional[int] = None
    day_of_month: Optional[int] = None
    recipient_user_ids: List[int] = Field(..., min_length=1)
    output_format: Optional[str] = Field("PDF", description="CSV, PDF, XLSX, HTML")
    delivery_channel: Optional[str] = Field("email", description="email, in_app, both")

class ReportScheduleUpdateDTO(BaseModel):
    schedule_name: Optional[str] = None
    frequency: Optional[str] = None
    execution_time: Optional[str] = None
    day_of_week: Optional[int] = None
    day_of_month: Optional[int] = None
    recipient_user_ids: Optional[List[int]] = None
    output_format: Optional[str] = None
    delivery_channel: Optional[str] = None
    is_active: Optional[int] = None

class ReportScheduleResponseDTO(BaseModel):
    id: int
    schedule_code: str
    schedule_name: str
    template_id: Optional[int]
    saved_config_id: Optional[int]
    frequency: str
    execution_time: str
    day_of_week: Optional[int]
    day_of_month: Optional[int]
    recipient_user_ids: List[int]
    output_format: str
    delivery_channel: str
    last_run_at: Optional[str]
    next_run_at: Optional[str]
    last_run_status: Optional[str]
    is_active: int
    created_by_user_id: int
    created_at: str

# ============================================================================
# 6. Data Source Metadata
# ============================================================================

class DataSourceColumnInfo(BaseModel):
    field_name: str
    display_name: str
    data_type: str
    is_filterable: bool = True
    is_sortable: bool = True
    is_sensitive: bool = False

class DataSourceMetadataDTO(BaseModel):
    data_source: str
    display_name: str
    category: str
    primary_table: str
    available_columns: List[DataSourceColumnInfo]
    supported_aggregations: List[str]
