# Phase 38 — RBAC Matrix: Centralized Task, SLA & Escalation Engine

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Module:** 4.23 — Centralized Task, SLA, Escalation & Work Assignment Engine  

---

## 1. Role-Based Access Control Overview

Phase 38 registers 20 granular permissions within the security permission registry (`permissions` and `role_permissions` tables) ensuring role boundaries between task authors, assigned workers, quality reviewers, and system administrators.

| Permission Code | Description | Super Admin | Admin | Warden | Staff / Technician | Student |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `tasks.create` | Create tasks and define initial milestones | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.view` | View assigned or general department tasks | ✅ | ✅ | ✅ | ✅ | ❌ |
| `tasks.assign` | Assign tasks to individual or team members | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.reassign` | Reassign tasks or re-balance workloads | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.execute` | Accept, start, pause, resume, submit completion | ✅ | ✅ | ✅ | ✅ | ❌ |
| `tasks.checklist` | Add, update, and sign off checklist items | ✅ | ✅ | ✅ | ✅ | ❌ |
| `tasks.evidence` | Attach or review verification documents | ✅ | ✅ | ✅ | ✅ | ❌ |
| `tasks.verify` | Approve or reject completed tasks (SoD enforced) | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.escalate` | Trigger manual or hierarchical escalation | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.cancel` | Cancel open or stalled tasks with audit notes | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.pause` | Apply authorized administrative SLA pause | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.sla.view` | Inspect SLA timelines, margins, and breaches | ✅ | ✅ | ✅ | ✅ | ❌ |
| `tasks.sla.manage` | Create, modify, and bind SLA policies | ✅ | ✅ | ❌ | ❌ | ❌ |
| `tasks.escalation.manage` | Configure multi-tier escalation triggers | ✅ | ✅ | ❌ | ❌ | ❌ |
| `tasks.recurring.manage` | Setup and execute recurring task templates | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.dependencies.manage`| Define and link finish-to-start dependencies | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.capacity.view` | Monitor staff workload and bandwidth | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.reports.view` | Generate 24 analytical task and SLA audits | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.audit.view` | View immutable task history and event logs | ✅ | ✅ | ✅ | ❌ | ❌ |
| `tasks.admin` | Full administrative control of task engine | ✅ | ❌ | ❌ | ❌ | ❌ |

---

## 2. Separation of Duties (SoD) Enforcement

To preserve zero-defect quality standards mandated by TQM Q05:
1. **Self-Verification Prohibition**:
   The user who created the task (`created_by`) or the worker assigned to execute the task (`assigned_to_user_id`) cannot approve the completion verification record. A distinct supervisor or QA inspector (`tasks.verify`) is required.
2. **Override Protections**:
   Task dependencies marked as critical path cannot be bypassed without supervisory sign-off recorded in `task_activity_events`.
