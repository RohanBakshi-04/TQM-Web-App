"""FastAPI Router for Event-Driven Automation & Cross-Module Integration Engine.

Milestone: Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine (Phase 39)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Decoupled Integration & Controlled Enterprise Automation
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.services.auth_dependencies import get_current_user
from backend.app.services.event_service import EventIntegrationEngine
from backend.app.models.event_dto import (
    EventRegistryCreateDTO,
    EventSchemaVersionCreateDTO,
    EventEnvelopePublishDTO,
    EventConsumerCreateDTO,
    EventSubscriptionCreateDTO,
    AutomationRuleCreateDTO,
    AutomationDryRunRequestDTO,
    EventReplayRequestDTO,
    IntegrationRegisterDTO,
    ScheduledTriggerCreateDTO
)

router = APIRouter(prefix="/api/v1/events", tags=["Event-Driven Automation & Integration"])

# --- 1. Event Registry ---

@router.get("/registry", response_model=List[Dict[str, Any]])
def list_registered_events(
    category: Optional[str] = Query(None),
    source_module: Optional[str] = Query(None),
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.list_registered_events(category, source_module, active_only)

@router.post("/registry", status_code=status.HTTP_201_CREATED)
def register_event(
    payload: EventRegistryCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.register_event(payload, current_user)

@router.get("/registry/{event_code}")
def get_event_definition(
    event_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.get_event_definition(event_code)

@router.post("/registry/{event_code}/versions", status_code=status.HTTP_201_CREATED)
def add_schema_version(
    event_code: str,
    payload: EventSchemaVersionCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.add_schema_version(event_code, payload, current_user)

# --- 2. Event Publishing ---

@router.post("/publish", status_code=status.HTTP_200_OK)
def publish_event(
    payload: EventEnvelopePublishDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.publish_event(payload, current_user)

# --- 3. Consumers & Subscriptions ---

@router.get("/consumers", response_model=List[Dict[str, Any]])
def list_consumers(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.list_consumers(active_only)

@router.post("/consumers", status_code=status.HTTP_201_CREATED)
def register_consumer(
    payload: EventConsumerCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.register_consumer(payload, current_user)

@router.get("/subscriptions", response_model=List[Dict[str, Any]])
def list_subscriptions(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.list_subscriptions()

@router.post("/subscriptions", status_code=status.HTTP_201_CREATED)
def subscribe_consumer(
    payload: EventSubscriptionCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.subscribe_consumer(payload, current_user)

# --- 4. Automation Rules & Dry Run ---

@router.get("/rules", response_model=List[Dict[str, Any]])
def list_automation_rules(
    trigger_event: Optional[str] = Query(None),
    module: Optional[str] = Query(None),
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.list_automation_rules(trigger_event, module, active_only)

@router.post("/rules", status_code=status.HTTP_201_CREATED)
def create_automation_rule(
    payload: AutomationRuleCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.create_automation_rule(payload, current_user)

@router.get("/rules/{rule_id}")
def get_automation_rule(
    rule_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.get_automation_rule(rule_id)

@router.post("/rules/dry-run")
def dry_run_rule(
    payload: AutomationDryRunRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.dry_run_rule(payload, current_user)

# --- 5. Replay & Dead Letter ---

@router.get("/dead-letters", response_model=List[Dict[str, Any]])
def list_dead_letters(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.list_dead_letters()

@router.post("/replay", status_code=status.HTTP_200_OK)
def replay_event(
    payload: EventReplayRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.replay_event(payload, current_user)

# --- 6. Integrations & Health ---

@router.get("/integrations", response_model=List[Dict[str, Any]])
def list_integrations(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.list_integrations()

@router.post("/integrations", status_code=status.HTTP_201_CREATED)
def register_integration(
    payload: IntegrationRegisterDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.register_integration(payload, current_user)

@router.get("/monitoring/dashboard")
def get_monitoring_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return EventIntegrationEngine.get_monitoring_dashboard()
