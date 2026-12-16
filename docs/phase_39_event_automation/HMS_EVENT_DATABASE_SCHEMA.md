# Phase 39 — Database Schema Specification: Event-Driven Automation

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  
**Migration Reference:** `069_m424_event_driven_automation_cross_module_integration`  
**Total Tables Added:** 16  

---

## 1. Schema Diagram & Relationships

```
+------------------------------+       +------------------------------+
|  integration_event_registry  |<------|    event_schema_versions     |
+--------------+---------------+       +------------------------------+
               | 1
               |
               | N
+--------------v---------------+       +------------------------------+
|       published_events       |------>|         event_outbox         |
+--------------+---------------+       +------------------------------+
               | 1
               |
               +--------------------------------------+
               |                                      |
               | N                                    | N
+--------------v---------------+       +--------------v---------------+
|  event_consumption_history   |       |    automation_executions     |
+--------------^---------------+       +--------------+---------------+
               |                                      | 1
               |                                      |
+--------------+---------------+                      | N
|       event_consumers        |       +--------------v---------------+
+--------------^---------------+       |  automation_action_history   |
               |                       +------------------------------+
               | 1:N
+--------------+---------------+
|     event_subscriptions      |
+------------------------------+
```

---

## 2. Table Specifications

### 2.1 `integration_event_registry`
Stores canonical event definitions, categories, and JSON schema rules.
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `event_code` (TEXT UNIQUE NOT NULL) e.g., `STUDENT.ENROLLED`
- `event_name` (TEXT NOT NULL)
- `description` (TEXT)
- `source_module` (TEXT NOT NULL)
- `event_category` (TEXT NOT NULL)
- `event_schema_json` (TEXT NOT NULL)
- `event_version` (TEXT DEFAULT '1.0.0')
- `default_priority` (TEXT CHECK in 'Low', 'Normal', 'High', 'Critical')
- `allowed_consumers` (TEXT DEFAULT '*')
- `is_active` (INTEGER DEFAULT 1)

### 2.2 `published_events`
Immutable record of all published domain events.
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `event_id` (TEXT UNIQUE NOT NULL) e.g., `EVT-20261118-8A31F022`
- `event_code` (TEXT NOT NULL, FK -> `integration_event_registry(event_code)`)
- `event_version` (TEXT DEFAULT '1.0.0')
- `source_module` (TEXT NOT NULL)
- `source_record_reference` (TEXT) e.g., `STU-001`
- `institution_id` (INTEGER DEFAULT 1)
- `priority` (TEXT CHECK in 'Low', 'Normal', 'High', 'Critical')
- `event_timestamp` (TIMESTAMP NOT NULL)
- `correlation_id` (TEXT NOT NULL)
- `causation_id` (TEXT)
- `idempotency_key` (TEXT UNIQUE NOT NULL)
- `payload_json` (TEXT NOT NULL)
- `metadata_json` (TEXT)
- `status` (TEXT CHECK in 'Published', 'Processing', 'Processed', 'Partially_Failed', 'Failed', 'Dead_Letter')

### 2.3 `automation_rules`
Declarative automation rules triggering actions on event matches.
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `rule_code` (TEXT UNIQUE NOT NULL)
- `rule_name` (TEXT NOT NULL)
- `trigger_event_code` (TEXT NOT NULL, FK -> `integration_event_registry(event_code)`)
- `conditions_json` (TEXT NOT NULL)
- `actions_json` (TEXT NOT NULL)
- `execution_priority` (INTEGER DEFAULT 10)
- `applicable_module` (TEXT NOT NULL)
- `max_executions_per_day` (INTEGER DEFAULT 1000)
- `execution_cooldown_seconds` (INTEGER DEFAULT 0)

### 2.4 Additional Engine Tables
- `event_schema_versions`: Semantic version history of schemas.
- `event_outbox`: Transactional outbox for guaranteed delivery.
- `event_consumers` & `event_subscriptions`: Consumer registration and subscription routing.
- `event_consumption_history`: Per-consumer execution latency and status logs.
- `automation_executions`: Master execution record for rule invocations.
- `automation_action_history`: Step-by-step action logs.
- `event_dead_letter_records`: Exhausted failure records.
- `event_replay_records`: Audit trail of replayed events.
- `integration_registry` & `integration_health_records`: Integration catalog and health monitors.
- `scheduled_event_triggers`: Scheduled cron-based event generation.
- `automation_audit_records`: Security audit log.
