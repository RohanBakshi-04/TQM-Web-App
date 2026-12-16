# HMS Enterprise Edition — Centralized Task, SLA, Escalation & Work Assignment Engine (Module 4.23)

## 1. Executive Summary & Purpose
The **Centralized Task, SLA, Escalation & Work Assignment Engine** (Phase 38) provides a unified operational task dispatching, tracking, and performance monitoring standard across all 38 modules of the Hostel Management System (HMS).

Prior to Phase 38, operational work (e.g. maintenance work orders, cleaning schedules, meter readings, laundry processing, incident follow-ups, and inspection rounds) was maintained in disjointed departmental tables with fragmented SLA logic and ad-hoc status tracking. The Centralized Task Engine provides a common operational work backbone that references source-module records without duplicating domain data.

---

## 2. Core Functional Pillars
1. **Centralized Task Registry**: Standardized task identification (`TSK-YYYYMM-XXXX`), lifecycle statuses, priorities, and module linkage.
2. **Flexible Work Assignment**:
   - **Individual Assignment**: Direct routing to specific active employees with capacity checks.
   - **Team Assignment**: Multi-member collaborative tasks with designated team leader and supporting assignees.
   - **Role-Group Assignment**: Pool allocation to roles (e.g. `warden`, `maintenance_manager`).
3. **Multi-Tier SLA Engine**:
   - Distinct response targets, work start targets, resolution deadlines, and verification timers.
   - Business calendar support calculating working hours (e.g. 09:00–18:00) and weekend/holiday exclusion.
   - SLA pause states during `On_Hold` or `Awaiting_Information` conditions.
4. **Automated Escalation Chains**:
   - Multi-level hierarchical escalations (Employee $\to$ Team Leader $\to$ Supervisor $\to$ Administrator $\to$ Director).
   - Configurable repeat intervals and maximum repeat limits.
5. **Checklists & Completion Evidence**:
   - Step-by-step checklists with mandatory completion gating.
   - Evidence submission integration (photos, inspection sheets, documents) via Phase 29 Document Management.
6. **Directed Acyclic Graph (DAG) Task Dependencies**:
   - Mandatory prerequisite enforcement blocking execution until dependencies resolve.
   - Directed cycle detection preventing circular dependency deadlocks ($A \to B \to A$).
   - Authorized supervisor override for emergency operations.
7. **Idempotent Recurring Task Generator**:
   - Automated daily, weekly, and monthly generation for routine operational sweeps without duplicate record creation.
8. **Separation of Duties (SoD) Verification**:
   - Strict segregation preventing task creators or assignees from independently verifying their own work.
9. **Multi-Phase Ecosystem Integrations**:
   - Deep bi-directional notification dispatch via Prompt 36 Centralized Notification Engine.
   - Formal multi-level authorization handoff to Prompt 37 Universal Workflow Engine.

---

## 3. High-Level Component Architecture
```
+-------------------------------------------------------------------------------+
|                            OPERATIONAL HMS CLIENTS                            |
|       (Warden Command, Staff Mobile App, Technician Portal, Admin Hub)        |
+---------------------------------------+---------------------------------------+
                                        | REST / JSON
                                        v
+-------------------------------------------------------------------------------+
|                             FASTAPI TASKS ROUTER                              |
|   /api/v1/tasks  |  /categories  |  /dependencies  |  /verify  |  /reports    |
+---------------------------------------+---------------------------------------+
                                        |
                                        v
+-------------------------------------------------------------------------------+
|                        CENTRALIZED TASK ENGINE SERVICE                        |
|  +--------------------+  +--------------------+  +-------------------------+  |
|  | Task Dispatcher    |  | SLA Timer Engine   |  | Escalation Chain Eval   |  |
|  +--------------------+  +--------------------+  +-------------------------+  |
|  +--------------------+  +--------------------+  +-------------------------+  |
|  | DAG Cycle Checker  |  | Recurring Generator|  | Workload & SoD Auditor  |  |
|  +--------------------+  +--------------------+  +-------------------------+  |
+-------------------+--------------------------------------------+--------------+
                    |                                            |
                    v                                            v
+-----------------------------------+          +--------------------------------+
|     ENTERPRISE SCHEMA (068)       |          |  PROMPT 36 & 37 INTEGRATIONS   |
|  - task_records                   |          |  - NotificationService (In-App,|
|  - task_assignments               |          |    Email, SMS, Push)           |
|  - task_team_members              |          |  - UniversalWorkflowEngine     |
|  - sla_execution_records          |          |    (Multi-Tier Formal Approvals)|
|  - escalation_records             |          +--------------------------------+
|  - task_dependencies              |
|  - task_checklists                |
|  - task_evidence_references       |
|  - task_activity_events           |
+-----------------------------------+
```
