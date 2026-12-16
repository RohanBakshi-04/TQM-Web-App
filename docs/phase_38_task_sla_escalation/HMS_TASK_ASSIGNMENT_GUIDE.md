# HMS Task Assignment & Team Collaboration Guide

## 1. Assignment Modes
The Centralized Task Engine supports four assignment topologies configured per task:
1. **Individual**: Directly assigned to an active employee (`assigned_user_id`).
2. **Team**: Multiple members assigned to execute collaborative tasks (`task_team_members`).
3. **Role_Group**: Pooled assignment to an eligible role group (e.g. `warden`, `maintenance_manager`).
4. **Unassigned**: Created in the shared departmental backlog for self-assignment or supervisor triage.

---

## 2. Team Structure & Roles
When assigning a team to high-complexity tasks (e.g. disaster evacuation, multi-room deep cleaning):
- **Team Leader (`Leader`)**: Responsible for task coordination, briefing, and formal completion submission.
- **Primary Assignee (`Primary`)**: The core technical specialist executing critical work.
- **Supporting Members (`Supporting`)**: Assisting crew members with individual checklists and responsibilities.
- **Reviewer (`Reviewer`)**: Independent observer verifying quality standards.

```json
{
  "assignment_mode": "Team",
  "team_members": [
    {"user_id": 3, "team_role": "Leader", "responsibilities": "Coordinate Block B evacuation briefing"},
    {"user_id": 107, "team_role": "Supporting", "responsibilities": "Sweep and inspect 1st and 2nd floor wings"}
  ]
}
```

---

## 3. Workload-Aware Assignment
Prior to assigning an employee, the engine evaluates `workload_capacity_records`:
- `max_active_tasks`: Configured concurrent task ceiling (default 10).
- `current_active_tasks`: Real-time open task count.
- `is_available_for_assignment`: Availability flag reflecting leave or emergency reassignments.
If an employee exceeds their capacity threshold, the system issues an administrative warning.

---

## 4. Controlled Reassignment & History
When an assignment is transferred (`/api/v1/tasks/{id}/reassign`):
- The existing assignment in `task_assignments` is updated to status `Reassigned`.
- A new active record is inserted detailing the new assignee, actor, and justification.
- The original SLA clock and progress percentage are preserved without loss of context.
