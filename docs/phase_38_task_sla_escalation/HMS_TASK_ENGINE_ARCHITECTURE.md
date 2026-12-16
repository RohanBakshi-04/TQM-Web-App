# HMS Centralized Task Engine Architecture Specification

## 1. Topological Decomposition & Entity Relationships
The Centralized Task Engine decouples task registry, assignments, SLA calculations, checklists, evidence, dependencies, and audit trails:

```mermaid
flowchart TD
    TR[Task Record: task_records] -->|Category| TC[task_categories]
    TR -->|SLA Policy| SP[sla_policies]
    TR -->|SLA Tracking| SER[sla_execution_records]
    SER -->|Pause History| SPH[sla_pause_history]
    TR -->|Escalations| ER[escalation_records]
    TR -->|Assignments| TA[task_assignments]
    TR -->|Team Members| TTM[task_team_members]
    TR -->|Checklist Items| TCI[task_checklist_items]
    TR -->|Evidence| TER[task_evidence_references]
    TR -->|Dependencies| TD[task_dependencies]
    TR -->|Status History| TSH[task_status_history]
    TR -->|Activity Log| TAE[task_activity_events]
    TR -->|Verification| TVR[task_verification_records]
    TR -->|Trigger Notif| NOTIF[Prompt 36 Notification Engine]
    TR -->|Formal Approval| WF[Prompt 37 Workflow Engine]
```

---

## 2. Controlled Lifecycle State Machine
A task transitions through the following discrete operational states:

```
[Draft] -> [Open] -> [Assigned] -> [Accepted] -> [In_Progress] -> [Awaiting_Verification] -> [Verified] -> [Closed]
                        |               |              |                     |
                        v               v              v                     v
                    [Declined]      [On_Hold]      [Blocked]             [Reopened]
```

- **Open**: Task created but unassigned or awaiting queue pickup.
- **Assigned**: Explicitly routed to an individual, role group, or collaborative team.
- **Accepted**: Formal acknowledgment by the assignee with response SLA timestamp recorded.
- **In_Progress**: Work actively underway. Blocked if uncompleted dependencies exist.
- **On_Hold / Awaiting_Information**: Work suspended; pauses the SLA resolution countdown.
- **Blocked**: Assignee encountered a site impediment or dependency deadlock.
- **Awaiting_Verification**: Work finished by worker, awaiting independent supervisor inspection.
- **Verified**: Independent sign-off approved with quality rating.
- **Reopened**: Reviewer rejected work, requiring remedial rework.
- **Closed**: Administrative completion and archival.

---

## 3. Separation of Ordinary Tasks from Formal Approvals
Operational tasks represent physical or administrative work (e.g. replacing a valve, cleaning a wing). Formal financial or statutory approvals remain the exclusive domain of Prompt 37's Universal Workflow Engine.
When a task requires multi-tier financial sanction (e.g. procurement exceeding budget), `task_records.workflow_instance_id` establishes an immutable cross-reference link, ensuring physical task completion does not bypass governance controls.
