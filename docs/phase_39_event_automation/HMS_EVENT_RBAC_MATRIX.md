# Phase 39 — RBAC Matrix: Event-Driven Automation

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Role-Based Permissions

Phase 39 introduces 11 granular permissions protecting the event bus, automation rules, and integration endpoints:

| Permission Name | Description | Super Admin | Admin | Warden | Staff | Student |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `events.view` | View event registry, schemas, and published events | ✅ | ✅ | ✅ | ❌ | ❌ |
| `events.publish` | Publish events to the centralized event bus | ✅ | ✅ | ❌ | ❌ | ❌ |
| `events.manage` | Register/modify event schemas and versions | ✅ | ✅ | ❌ | ❌ | ❌ |
| `events.replay` | Authorize and execute dead-letter event replay | ✅ | ❌ | ❌ | ❌ | ❌ |
| `automation.view` | View automation rules and execution logs | ✅ | ✅ | ✅ | ❌ | ❌ |
| `automation.manage` | Create, edit, and configure automation rules | ✅ | ✅ | ❌ | ❌ | ❌ |
| `automation.activate`| Activate/deactivate automation rules | ✅ | ✅ | ❌ | ❌ | ❌ |
| `automation.dryrun` | Run dry-run simulation of rules | ✅ | ✅ | ✅ | ❌ | ❌ |
| `integrations.view` | View integration registry and module health | ✅ | ✅ | ✅ | ❌ | ❌ |
| `integrations.manage`| Configure integration adapters | ✅ | ✅ | ❌ | ❌ | ❌ |
| `events.admin` | Full administrative control of event bus | ✅ | ❌ | ❌ | ❌ | ❌ |

---

## 2. Institutional Tenancy Isolation

- Event publishing validates that `institution_id` matches the current session tenant.
- Consumers processing multi-tenant events are restricted to their institutional scope, preventing cross-tenant information leakage.
