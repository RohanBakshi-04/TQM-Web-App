# Phase 39 — Automation Rule Design & Best Practices Guide

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Rule Design Principles

1. **Keep Rules Atomic**:
   Each automation rule should represent a single, clear business policy (e.g. "Low Inventory Replenishment Alert").
2. **Deterministic Inputs**:
   Always reference registered schema attributes. Dotted notation (`payload.subfield` or bare `subfield`) is automatically resolved.
3. **Execution Limits**:
   Define `max_executions_per_day` (default 1000) and `execution_cooldown_seconds` (e.g., 300s for repeated sensor alerts) to prevent action floods.
4. **Always Dry-Run First**:
   Use `POST /api/v1/events/rules/dry-run` to preview condition matches and projected outcomes against sample payloads before production activation.

---

## 2. Example Standard Production Rules

### Example 1: Critical Maintenance QA Sign-off
```json
{
  "rule_code": "AUTORULE-MAINT-QA",
  "rule_name": "Completed Maintenance QA Sign-off",
  "trigger_event_code": "MAINTENANCE.WORK_COMPLETED",
  "conditions": {
    "operator": "AND",
    "criteria": [
      { "field": "request_id", "operator": "is_not_null", "value": true }
    ]
  },
  "actions": [
    {
      "action_type": "Task",
      "target_module": "Tasks",
      "action_payload": {
        "title": "Perform QA Inspection for Completed Maintenance",
        "category_id": 1,
        "priority": "High"
      }
    }
  ],
  "applicable_module": "Maintenance"
}
```

### Example 2: Low Buffer Inventory Warning
```json
{
  "rule_code": "AUTORULE-INV-REPLENISH",
  "rule_name": "Low Stock Auto-Task Generator",
  "trigger_event_code": "INVENTORY.STOCK_LOW_THRESHOLD",
  "conditions": {
    "operator": "AND",
    "criteria": [
      { "field": "current_quantity", "operator": "lt", "value": 10 }
    ]
  },
  "actions": [
    {
      "action_type": "Task",
      "target_module": "Tasks",
      "action_payload": {
        "title": "Emergency Procurement Re-order for Low Buffer Stock",
        "category_id": 3,
        "priority": "Critical"
      }
    }
  ],
  "applicable_module": "Inventory"
}
```
