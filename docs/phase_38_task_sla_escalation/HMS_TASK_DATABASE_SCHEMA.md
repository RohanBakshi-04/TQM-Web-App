# Phase 38 — Database Schema Specification: Centralized Task, SLA & Escalation Engine

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Module:** 4.23 — Centralized Task, SLA, Escalation & Work Assignment Engine  
**Migration Reference:** `068_m423_centralized_task_sla_escalation_engine`  
**Total Tables Added:** 19  

---

## 1. Schema Overview

The Centralized Task, SLA, Escalation & Work Assignment Engine introduces 19 high-performance relational tables designed with strict foreign key constraints, indexes on high-cardinality query paths, check constraints for lifecycle state transitions, and audit timestamps.

```
                         +-------------------------+
                         |     task_categories     |
                         +------------+------------+
                                      | 1
                                      |
                                      | N
                         +------------v------------+
       +-----------------|       task_records      |-----------------+
       |                 +------------+------------+                 |
       |                              |                              |
       | 1:N                          | 1:N                          | 1:N
+------v--------------+  +------------v------------+  +--------------v------+
|  task_assignments   |  |   task_dependencies     |  |   task_checklists   |
+---------------------+  +-------------------------+  +--------------+------+
       |                              |                              |
       | 1:N                          | (DAG Structure)              | 1:N
+------v--------------+                               +--------------v------+
|  task_team_members  |                               | task_checklist_items|
+---------------------+                               +---------------------+
       |
       +-------------------------------------------------------------+
       |                                                             |
+------v------------------+  +-------------------------+  +----------v----------+
|  sla_execution_records  |  |    escalation_records   |  | task_verification   |
+------------+------------+  +-------------------------+  +---------------------+
             |
             | 1:N
+------------v------------+
|    sla_pause_history    |
+-------------------------+
```

---

## 2. Table Specifications

### 2.1 `task_categories`
Stores functional categories governing SLA policy assignment, checklists, and mandatory evidence rules.
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `category_code` (TEXT UNIQUE NOT NULL)
- `category_name` (TEXT NOT NULL)
- `default_priority` (TEXT CHECK in 'Low', 'Medium', 'High', 'Critical')
- `default_sla_policy_id` (INTEGER, FK -> `sla_policies(id)`)
- `requires_evidence` (INTEGER DEFAULT 0)
- `requires_verification` (INTEGER DEFAULT 0)
- `is_active` (INTEGER DEFAULT 1)

### 2.2 `sla_policies`
Defines operational service level target durations and business calendar enforcement.
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `policy_code` (TEXT UNIQUE NOT NULL)
- `policy_name` (TEXT NOT NULL)
- `priority` (TEXT NOT NULL)
- `response_target_minutes` (INTEGER NOT NULL)
- `start_target_minutes` (INTEGER NOT NULL)
- `resolution_target_minutes` (INTEGER NOT NULL)
- `verification_target_minutes` (INTEGER NOT NULL)
- `business_hours_only` (INTEGER DEFAULT 1)
- `business_start_hour` (TEXT DEFAULT '09:00')
- `business_end_hour` (TEXT DEFAULT '18:00')
- `allow_pause` (INTEGER DEFAULT 1)

### 2.3 `escalation_policies`
Configures multi-tier automated breach alerts and re-assignments.
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `policy_code` (TEXT UNIQUE NOT NULL)
- `policy_name` (TEXT NOT NULL)
- `max_levels` (INTEGER DEFAULT 4)
- `grace_period_minutes` (INTEGER DEFAULT 15)

### 2.4 `task_records`
The central task entity linking departmental work orders and standalone operations.
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `task_number` (TEXT UNIQUE NOT NULL) e.g., `TSK-202611-0001`
- `title` (TEXT NOT NULL)
- `description` (TEXT)
- `category_id` (INTEGER NOT NULL, FK -> `task_categories(id)`)
- `status` (TEXT NOT NULL CHECK in 'Draft', 'Pending_Assignment', 'Assigned', 'Accepted', 'In_Progress', 'On_Hold', 'Pending_Verification', 'Completed', 'Cancelled', 'Escalated', 'Rejected')
- `priority` (TEXT NOT NULL CHECK in 'Low', 'Medium', 'High', 'Critical')
- `source_module` (TEXT DEFAULT 'Manual')
- `source_record_type` (TEXT)
- `source_record_id` (INTEGER)
- `source_reference` (TEXT)
- `assigned_to_user_id` (INTEGER)
- `sla_policy_id` (INTEGER, FK -> `sla_policies(id)`)
- `response_deadline` / `start_deadline` / `resolution_deadline` / `verification_deadline` (TEXT ISO-8601)
- `created_by` (INTEGER NOT NULL)
- `created_at` / `updated_at` (TEXT NOT NULL)

### 2.5 `task_assignments` & `task_team_members`
Facilitates primary worker assignment alongside collaborative teams.
- Primary assignment tracks method (`Direct_Manual`, `Round_Robin`, `Load_Balanced`, `Skill_Based`) and current status (`Assigned`, `Accepted`, `Declined`, `Reassigned`).
- `task_team_members` tracks co-workers with specific roles (`Leader`, `Supporting`, `Reviewer`).

### 2.6 `sla_execution_records` & `sla_pause_history`
Maintains operational compliance timestamps.
- Records exact timestamps: `first_response_at`, `started_at`, `resolved_at`, `verified_at`.
- Identifies breaches: `response_breached`, `start_breached`, `resolution_breached`, `verification_breached`.
- `sla_pause_history` captures structured reasons (`Vendor_Delay`, `Material_Shortage`, `On_Hold`, etc.) and automatically computes net paused duration.

### 2.7 `task_dependencies`
Enforces Directed Acyclic Graph (DAG) dependencies.
- `task_id` (INTEGER NOT NULL, FK -> `task_records(id)`)
- `prerequisite_task_id` (INTEGER NOT NULL, FK -> `task_records(id)`)
- `dependency_type` (TEXT DEFAULT 'Finish_To_Start')
- `is_critical_path` (INTEGER DEFAULT 0)
- Prevented from cycles via graph BFS cycle validation.

### 2.8 `task_verification_records`
Strict quality sign-off enforcing Separation of Duties.
- `task_id` (INTEGER NOT NULL, FK -> `task_records(id)`)
- `verified_by` (INTEGER NOT NULL)
- `verification_decision` (TEXT CHECK in 'Approved', 'Rejected', 'Conditional_Pass')
- `rejection_reason` / `quality_rating` / `verification_notes` (TEXT)

---

## 3. Database Integrity & Migration Compliance

1. All foreign keys explicitly defined with `ON DELETE RESTRICT` or `ON DELETE CASCADE` where appropriate.
2. Verified with zero circular migration locks.
3. Total table count upgraded from 568 to 587.
