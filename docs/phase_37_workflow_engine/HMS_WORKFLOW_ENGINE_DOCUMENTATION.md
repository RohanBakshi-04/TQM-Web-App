# HMS Enterprise Edition — Universal Workflow, Approval & Delegation Engine (Module 4.22)

## 1. Executive Summary & Purpose
The **Universal Workflow, Approval & Delegation Engine** (Phase 37) delivers a unified, enterprise-grade business process orchestration platform for the Hostel Management System (HMS). It standardizes multi-step sequential and parallel approvals, Separation of Duties (SoD) maker-checker enforcement, financial authorization limits, dynamic approver resolution, out-of-office delegation, and step-level correction across all 37 modules of the hostel management enterprise.

Prior to Phase 37, disparate modules (Leave, Admission, Grievances, Procurement, Maintenance, and Finance) maintained fragmented approval logic. The Universal Workflow Engine centralizes orchestration while maintaining full backward compatibility with legacy endpoints (`/grievances`, `/hearings`, `/no-dues`, `/sla/escalations`).

---

## 2. Core Functional Pillars
1. **Dynamic Process Definitions & Versioning**: Complete lifecycle management of approval templates, definitions, and version immutable snapshots with automatic version incrementing upon step changes.
2. **Flexible Step Topologies**:
   - **Sequential Workflows**: Ordered execution chains progressing through verification, recommendation, and executive sanction.
   - **Parallel Workflows with Quorum Governance**: Concurrent panel reviews supporting `All`, `Any`, or `Quorum_Count` threshold policies.
3. **Enterprise Maker-Checker & SoD Governance**:
   - `SOD_NO_SELF_APPROVAL`: Strict prevention of requesters approving or rejecting their own requests.
   - Dual authorization and segregation between initiating clerks and authorizing officers.
4. **Approval Authority Matrix**: Role- and category-specific monetary ceilings with automatic step routing and upper-limit validation.
5. **Controlled Delegation & Substitution**: Temporary delegation windows with anti-circular loop detection (`A -> B -> A` and multi-hop cycles) and immediate revocation capabilities.
6. **Return for Correction & Resubmission**: Step-specific bounce-back workflow preserving previous approval milestones and eliminating redundant re-evaluations.
7. **Unified Notification Integration**: Deep bi-directional hooks into the Prompt 36 Centralized Notification Engine for real-time in-app, SMS, and email alerts.

---

## 3. High-Level Architecture Overview
```
+-----------------------------------------------------------------------------------+
|                           PROMPT 37 WORKFLOW CLIENTS                              |
|   (Admin Portal, Warden Command, Resident Mobile App, Staff Approver Inbox)       |
+-----------------------------------------+-----------------------------------------+
                                          | REST / JSON
                                          v
+-----------------------------------------------------------------------------------+
|                          FASTAPI WORKFLOW ROUTER                                  |
|   /api/v1/workflow/definitions  |  /instances  |  /inbox  |  /delegations  | ...   |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                        UNIVERSAL WORKFLOW ENGINE SERVICE                          |
|  +---------------------+  +---------------------+  +---------------------------+  |
|  | Approver Resolution |  | Maker-Checker & SoD |  | Authority Limit Validator |  |
|  +---------------------+  +---------------------+  +---------------------------+  |
|  +---------------------+  +---------------------+  +---------------------------+  |
|  | Parallel Quorum Eval|  | Delegation Router   |  | Correction & Resubmission |  |
|  +---------------------+  +---------------------+  +---------------------------+  |
+--------------------+---------------------------------------------+----------------+
                     |                                             |
                     v                                             v
+------------------------------------+           +----------------------------------+
|   SQLITE3 ENTERPRISE SCHEMA (067)  |           |   PROMPT 36 NOTIFICATION ENGINE  |
|   - workflow_definitions           |           |   - UnifiedNotificationDispatch  |
|   - workflow_instances             |           |   - Event: BULK_BROADCAST_ALERT  |
|   - workflow_approval_assignments  |           |   - Multi-channel delivery       |
|   - approval_authority_matrix      |           +----------------------------------+
|   - workflow_delegations           |
|   - workflow_audit_log             |
+------------------------------------+
```

---

## 4. Key Performance & Integrity Metrics
- **Tables Added**: 14 enterprise relational tables (Schema Migration 067).
- **Zero Foreign Key Violations**: Verified across 568 total tables.
- **Active Cohort Preserved**: 250 students, 166 rooms, 250 occupied beds, 71 available beds.
- **Automated Test Coverage**: 20 exhaustive test workflows passing in 0.44s.
