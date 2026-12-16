# Phase 39 — Event-Driven Architecture Specification

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  
**Standard:** Q05 - Zero-Defect Decoupled Integration & Traceable Automation  

---

## 1. Architectural Overview

The Event-Driven Automation & Cross-Module Integration Engine decouples HMS operational domains, enabling cross-module synchronization without direct circular database writes or brittle synchronous dependencies.

```
+--------------------+       +--------------------+       +--------------------+
|  Source Modules    |       |  Central Registry  |       |  Consumer Modules  |
|  (Student, Finance,|       |  (Event Schemas &  |       |  (Workflows, Tasks,|
|   Maintenance...)  |       |   Versions)        |       |   Notifications)   |
+---------+----------+       +---------+----------+       +---------^----------+
          |                            |                            |
          | Publish Event              | Validates                  | Dispatches
          v                            v                            |
+-------------------------------------------------------------------+----------+
|                       EVENT INTEGRATION ENGINE                               |
|                                                                              |
|  +--------------------+   +--------------------+   +----------------------+  |
|  |   Published Event  |-->| Transactional      |-->| Consumer Dispatcher  |  |
|  |   Envelope & UUID  |   | Outbox Queue       |   | & Subscriptions      |  |
|  +--------------------+   +--------------------+   +----------+-----------+  |
|            |                                                  |              |
|            | Triggers                                         v              |
|            v                                       +----------------------+  |
|  +--------------------+   +--------------------+   | Consumption History  |  |
|  |  Automation Rule   |-->| Action Dispatcher  |   +----------------------+  |
|  |  Evaluation Engine |   | (Task, Notif, WF)  |                             |
|  +--------------------+   +--------------------+                             |
|            |                                                                 |
|            v                                                                 |
|  +---------------------------------------------+                             |
|  | Loop & Re-entrancy Protection (Depth <= 5)  |                             |
|  +---------------------------------------------+                             |
+------------------------------------------------------------------------------+
```

---

## 2. Key Architectural Tenets

1. **Local-First Reliability**:
   Utilizes an ACID-compliant transactional outbox pattern implemented in SQLite, avoiding external queue infrastructure while ensuring zero event loss.
2. **Envelope Standardization**:
   Every event encapsulates a globally unique `event_id`, semantic `event_version`, `source_module`, `institution_id`, `priority`, `correlation_id`, `causation_id`, and `idempotency_key`.
3. **Decoupled Execution**:
   Modules publish events to report state transitions; consuming modules react autonomously via registered handlers or rule-based automations.
4. **Idempotency Guarantee**:
   All event publications and consumption records enforce unique idempotency keys, guaranteeing that network retries or repeated deliveries never trigger duplicate business operations.
5. **Separation of Concerns**:
   Decouples schema validation, event storage, outbox delivery, rule evaluation, and action execution into distinct pipeline phases.
