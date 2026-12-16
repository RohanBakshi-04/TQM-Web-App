"""
DTO Models for Module 4.39: Logging, Monitoring, Observability & System Health.
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q02 - Zero Downtime & High Operational Reliability
Phase 54 / Module 4.39
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class HealthStatusDTO(BaseModel):
    status: str = Field(..., description="System overall state: HEALTHY, DEGRADED, CRITICAL")
    timestamp: str
    uptime_seconds: float
    version: str = "2.4.0"
    environment: str = "production"
    backend: Dict[str, Any]
    database: Dict[str, Any]
    workers: Dict[str, Any]
    queues: Dict[str, Any]
    storage: Dict[str, Any]
    active_alerts: int = 0


class SubsystemHealthItem(BaseModel):
    name: str
    status: str  # HEALTHY, DEGRADED, CRITICAL, UNKNOWN
    latency_ms: Optional[float] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class DependencyHealthDTO(BaseModel):
    overall_status: str
    timestamp: str
    subsystems: List[SubsystemHealthItem]


class LogQueryDTO(BaseModel):
    level: Optional[str] = None
    component: Optional[str] = None
    correlation_id: Optional[str] = None
    search: Optional[str] = None
    limit: int = Field(default=50, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class LogPurgeDTO(BaseModel):
    older_than_days: int = Field(default=30, ge=1, le=365)
    confirmation: bool = Field(..., description="Explicit confirmation required to execute log purge")


class AlertRuleCreateDTO(BaseModel):
    rule_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=100)
    category: str = Field(..., description="BACKEND, DATABASE, JOBS, API, SECURITY, STORAGE")
    metric_name: str
    condition_operator: str = Field(..., description="GT, LT, GTE, LTE, EQ, NE")
    threshold_value: float
    evaluation_window_minutes: int = Field(default=5, ge=1, le=1440)
    severity: str = Field(default="WARNING", description="INFO, WARNING, ERROR, CRITICAL")
    cooldown_minutes: int = Field(default=15, ge=1, le=1440)
    is_enabled: bool = True
    notification_channel: str = "ADMIN_ALERTS"


class AlertRuleUpdateDTO(BaseModel):
    name: Optional[str] = None
    threshold_value: Optional[float] = None
    condition_operator: Optional[str] = None
    evaluation_window_minutes: Optional[int] = None
    severity: Optional[str] = None
    cooldown_minutes: Optional[int] = None
    is_enabled: Optional[bool] = None


class AlertResolveDTO(BaseModel):
    notes: str = Field(..., min_length=3, max_length=500)
    confirmation: bool = Field(..., description="Confirmation flag required to resolve active alert")


class FrontendErrorDTO(BaseModel):
    error_message: str = Field(..., min_length=1, max_length=1000)
    error_type: str = Field(default="JAVASCRIPT_ERROR")
    component: Optional[str] = None
    url: Optional[str] = None
    user_agent: Optional[str] = None
    stack_trace: Optional[str] = None
    client_timestamp: Optional[str] = None
