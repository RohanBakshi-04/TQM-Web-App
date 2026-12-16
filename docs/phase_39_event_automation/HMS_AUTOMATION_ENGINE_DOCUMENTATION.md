# Phase 39 — Rule-Based Automation Engine Documentation

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Automation Engine Overview

The Rule-Based Automation Engine enables hostel administrators to configure reactive workflows without modifying application source code. Rules trigger upon matching published domain events, evaluate criteria deterministically, and invoke authorized actions across Prompt 36 (Notifications), Prompt 37 (Workflows), and Prompt 38 (Tasks).

---

## 2. Rule Structure (`automation_rules`)

Each rule comprises:
1. **Trigger Event**: e.g., `INVENTORY.STOCK_LOW_THRESHOLD`
2. **Condition Tree**: Logical AND / OR groupings of criteria.
3. **Action Pipeline**: Sequential actions (`Notification`, `Task`, `Workflow`, `Service_Call`, `Audit_Log`).
4. **Execution Safeguards**: Cooldown timers, daily execution caps, and institutional tenancy bounds.

---

## 3. Condition Syntax & Safe Evaluation

Conditions are represented as pure JSON structures and evaluated deterministically without dynamic script execution:
```json
{
  "operator": "AND",
  "criteria": [
    { "field": "amount", "operator": "gte", "value": 5000 },
    { "field": "status", "operator": "eq", "value": "Verified" }
  ]
}
```

### Supported Operators
- Equality: `eq`, `neq`
- Numeric: `gt`, `gte`, `lt`, `lte`
- Set Membership: `in`, `contains`
- Text: `starts_with`
- Existence: `is_null`, `is_not_null`

---

## 4. Execution Lifecycle

1. Trigger event published $\to$ matching active rules retrieved by `execution_priority`.
2. Condition tree evaluated against envelope payload.
3. If criteria pass $\to$ `automation_executions` created with `status = 'Running'`.
4. Actions executed sequentially; each step logged in `automation_action_history`.
5. Status updated to `Success`, `Partial_Failure`, or `Failed`.
