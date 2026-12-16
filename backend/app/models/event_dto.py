"""Data Transfer Objects (DTOs) for Event-Driven Automation & Cross-Module Integration Engine.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine (Phase 39)
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# --- 1. Event Registry & Schema DTOs ---

class EventRegistryCreateDTO(BaseModel):
    event_code: str = Field(..., description="Unique event code, e.g. STUDENT.ENROLLED")
    event_name: str = Field(..., description="Human-readable event name")
    description: Optional[str] = Field(None, description="Event description")
    source_module: str = Field(..., description="Source module generating the event")
    event_category: str = Field(..., description="Event category e.g. Student_Lifecycle, Financial")
    event_schema_json: Dict[str, Any] = Field(..., description="JSON Schema for validating payload")
    event_version: str = Field("1.0.0", description="Semantic version of schema")
    default_priority: str = Field("Normal", description="Low, Normal, High, Critical")
    allowed_consumers: str = Field("*", description="Allowed consumer modules or '*'")
    is_active: bool = Field(True, description="Active status")

class EventRegistryResponseDTO(BaseModel):
    id: int
    event_code: str
    event_name: str
    description: Optional[str]
    source_module: str
    event_category: str
    event_schema_json: Dict[str, Any]
    event_version: str
    default_priority: str
    allowed_consumers: str
    is_active: bool
    created_at: str
    updated_at: str

class EventSchemaVersionCreateDTO(BaseModel):
    version: str = Field(..., description="New schema version")
    schema_definition: Dict[str, Any] = Field(..., alias="schema_json", description="New schema definition")
    change_summary: Optional[str] = Field(None, description="Summary of changes")

    class Config:
        populate_by_name = True

# --- 2. Event Publishing & Envelope DTOs ---

class EventEnvelopePublishDTO(BaseModel):
    event_code: str = Field(..., description="Registered event code")
    source_module: str = Field(..., description="Module publishing the event")
    source_record_reference: Optional[str] = Field(None, description="Domain entity reference e.g. STU-001")
    institution_id: Optional[int] = Field(1, description="Tenant institution reference")
    campus_id: Optional[int] = Field(None, description="Campus reference")
    priority: Optional[str] = Field(None, description="Override priority: Low, Normal, High, Critical")
    correlation_id: Optional[str] = Field(None, description="Trace correlation ID")
    causation_id: Optional[str] = Field(None, description="Event ID that triggered this event")
    idempotency_key: str = Field(..., description="Unique idempotency key to prevent duplicates")
    payload: Dict[str, Any] = Field(..., description="Event payload matching schema")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Optional diagnostic metadata")

class EventPublishResponseDTO(BaseModel):
    event_id: str
    event_code: str
    status: str
    priority: str
    correlation_id: str
    idempotency_key: str
    event_timestamp: str
    consumers_notified: int
    rules_triggered: int

# --- 3. Consumer & Subscription DTOs ---

class EventConsumerCreateDTO(BaseModel):
    consumer_code: str = Field(..., description="Unique consumer code")
    consumer_name: str = Field(..., description="Consumer human name")
    target_module: str = Field(..., description="Target module consuming events")
    endpoint_or_handler: str = Field(..., description="Handler method or endpoint")
    concurrency_mode: str = Field("Sequential", description="Sequential or Concurrent")

class EventSubscriptionCreateDTO(BaseModel):
    consumer_id: int = Field(..., description="Consumer ID")
    event_code: str = Field(..., description="Event code to subscribe to")
    filter_expression_json: Optional[Dict[str, Any]] = Field(None, description="Optional payload filter")

# --- 4. Rule-Based Automation DTOs ---

class ConditionCriterionDTO(BaseModel):
    field: str = Field(..., description="Payload or envelope field, e.g. payload.amount")
    operator: str = Field(..., description="eq, neq, gt, gte, lt, lte, in, contains, is_null, starts_with")
    value: Any = Field(..., description="Expected value for comparison")

class ConditionGroupDTO(BaseModel):
    operator: str = Field("AND", description="AND or OR")
    criteria: List[ConditionCriterionDTO] = Field(default_factory=list)

class AutomatedActionDTO(BaseModel):
    action_type: str = Field(..., description="Notification, Workflow, Task, Service_Call, Queue_Add, Audit_Log")
    target_module: str = Field(..., description="Target module")
    action_payload: Dict[str, Any] = Field(..., description="Template or direct action payload")

class AutomationRuleCreateDTO(BaseModel):
    rule_code: str = Field(..., description="Unique rule code e.g. AUTORULE-001")
    rule_name: str = Field(..., description="Rule human name")
    description: Optional[str] = Field(None, description="Rule description")
    trigger_event_code: str = Field(..., description="Trigger event code")
    conditions: ConditionGroupDTO = Field(..., description="Condition tree")
    actions: List[AutomatedActionDTO] = Field(..., description="Ordered actions to execute")
    execution_priority: int = Field(10, description="Priority order")
    applicable_module: str = Field(..., description="Owning module")
    institution_id: int = Field(1, description="Institution scope")
    is_active: bool = Field(True, description="Active status")
    max_executions_per_day: int = Field(1000, description="Rate limit per day")
    execution_cooldown_seconds: int = Field(0, description="Cooldown between triggers")

class AutomationDryRunRequestDTO(BaseModel):
    rule_id: Optional[int] = None
    rule_definition: Optional[AutomationRuleCreateDTO] = None
    sample_event_payload: Dict[str, Any] = Field(..., description="Sample payload to evaluate")

class AutomationDryRunResponseDTO(BaseModel):
    evaluation_passed: bool
    evaluation_details: Dict[str, Any]
    projected_actions: List[Dict[str, Any]]
    simulated_at: str

# --- 5. Replay, Dead-Letter & Integration DTOs ---

class EventReplayRequestDTO(BaseModel):
    event_id: str = Field(..., description="Event ID to replay")
    consumer_id: Optional[int] = Field(None, description="Specific consumer to replay for")
    rule_id: Optional[int] = Field(None, description="Specific rule to replay")
    replay_reason: str = Field(..., description="Audit reason for replay")

class IntegrationRegisterDTO(BaseModel):
    integration_code: str = Field(..., description="Unique integration code e.g. INT-STU-ENROLL")
    integration_name: str = Field(..., description="Integration name")
    source_module: str = Field(..., description="Source module")
    target_module: str = Field(..., description="Target module")
    integration_type: str = Field("Internal_Event", description="Internal_Event, Webhook, Service_Adapter, Scheduled_Sync")
    trigger_event_code: Optional[str] = Field(None, description="Trigger event code")
    consumer_code: Optional[str] = Field(None, description="Consumer code")
    api_or_service_reference: str = Field(..., description="Target service reference")

class ScheduledTriggerCreateDTO(BaseModel):
    trigger_code: str = Field(..., description="Unique trigger code e.g. SCHED-001")
    trigger_name: str = Field(..., description="Name of scheduled trigger")
    event_code: str = Field(..., description="Event code to emit")
    schedule_type: str = Field("Daily", description="One_Time, Daily, Weekly, Monthly")
    cron_expression: Optional[str] = Field(None, description="Optional cron expression")
    payload_template: Optional[Dict[str, Any]] = Field(None, description="Payload template")
