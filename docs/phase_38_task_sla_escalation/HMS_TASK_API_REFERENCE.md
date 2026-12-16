# Phase 38 — API Reference: Centralized Task, SLA & Escalation Engine

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Module:** 4.23 — Centralized Task, SLA, Escalation & Work Assignment Engine  
**Router Path:** `/api/v1/tasks`  
**Security:** JWT Bearer Auth with RBAC permission enforcement  

---

## 1. Endpoints Summary

| Method | Endpoint | Description | Required Permission |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/tasks` | Create a new enterprise task | `tasks.create` |
| `GET` | `/api/v1/tasks` | Search/filter tasks with pagination | `tasks.view` |
| `GET` | `/api/v1/tasks/categories` | List active task categories | `tasks.view` |
| `GET` | `/api/v1/tasks/sla-policies` | List configured SLA policies | `tasks.view` |
| `GET` | `/api/v1/tasks/escalation-policies` | List active escalation policies | `tasks.view` |
| `GET` | `/api/v1/tasks/{task_id}` | Retrieve full task detail & history | `tasks.view` |
| `POST` | `/api/v1/tasks/{task_id}/assign` | Assign task to user or team | `tasks.assign` |
| `POST` | `/api/v1/tasks/{task_id}/accept` | Accept an assigned task | `tasks.execute` |
| `POST` | `/api/v1/tasks/{task_id}/start` | Start work on task (checks dependencies) | `tasks.execute` |
| `POST` | `/api/v1/tasks/{task_id}/pause` | Pause task SLA timer | `tasks.execute` |
| `POST` | `/api/v1/tasks/{task_id}/resume` | Resume paused task SLA timer | `tasks.execute` |
| `POST` | `/api/v1/tasks/{task_id}/checklist/items` | Add or toggle checklist item | `tasks.execute` |
| `POST` | `/api/v1/tasks/{task_id}/evidence` | Attach document evidence reference | `tasks.execute` |
| `POST` | `/api/v1/tasks/{task_id}/complete` | Submit task for completion/verification | `tasks.execute` |
| `POST` | `/api/v1/tasks/{task_id}/verify` | Approve or reject task (Separation of Duties) | `tasks.verify` |
| `POST` | `/api/v1/tasks/{task_id}/dependencies` | Add prerequisite task dependency | `tasks.create` |
| `POST` | `/api/v1/tasks/{task_id}/escalate` | Trigger manual or policy escalation | `tasks.escalate` |
| `POST` | `/api/v1/tasks/recurring/generate` | Trigger recurring task generation | `tasks.admin` |
| `GET` | `/api/v1/tasks/capacity/workload` | Query staff workload metrics | `tasks.view` |
| `GET` | `/api/v1/tasks/analytics/dashboard` | Centralized task management KPIs | `tasks.view` |
| `GET` | `/api/v1/tasks/analytics/report` | Generate 24 analytical audit reports | `tasks.view` |

---

## 2. Selected Request & Response Formats

### 2.1 Create Task (`POST /api/v1/tasks`)
**Request Body:**
```json
{
  "title": "Air Conditioning Filter Cleaning - Block B",
  "category_id": 1,
  "description": "Quarterly servicing and HEPA filter decontamination.",
  "priority": "High",
  "due_date": "2026-11-25T18:00:00",
  "source_module": "Maintenance",
  "source_record_type": "WorkOrder",
  "source_reference": "WO-202611-0082"
}
```

**Response (201 Created):**
```json
{
  "id": 104,
  "task_number": "TSK-202611-0104",
  "title": "Air Conditioning Filter Cleaning - Block B",
  "status": "Pending_Assignment",
  "priority": "High",
  "sla_policy_id": 2,
  "response_deadline": "2026-11-19T09:30:00",
  "resolution_deadline": "2026-11-20T17:00:00",
  "created_at": "2026-11-18T22:30:00"
}
```

### 2.2 Completion Verification (`POST /api/v1/tasks/{task_id}/verify`)
**Request Body:**
```json
{
  "decision": "Approved",
  "rejection_reason": null,
  "quality_rating": 5,
  "notes": "Verified on-site: air flow velocity restored to ISO standard."
}
```

**Response (200 OK):**
```json
{
  "id": 104,
  "status": "Completed",
  "verification_decision": "Approved",
  "verified_by": 2,
  "verified_at": "2026-11-18T22:45:00"
}
```

---

## 3. Error Handling

- `400 Bad Request`: Cyclic dependency detected; Mandatory checklist item not completed; Mandatory completion evidence missing; Creator/worker cannot self-verify (SoD).
- `403 Forbidden`: User lacks necessary RBAC permission.
- `404 Not Found`: Task record, category, or policy ID not found.
