# HMS Escalation Policy & Breach Handling Guide

## 1. Escalation Hierarchy
When a task approaches due date or breaches configured SLA milestones, the automated escalation engine triggers alerts and transfers visibility through six defined organizational tiers:

```
Level 1: Assigned Employee (Self-reminder & warning)
   |
Level 2: Team Leader / Lead Technician
   |
Level 3: Department Supervisor (e.g. Maintenance Manager, Head Warden)
   |
Level 4: Hostel Administrator (Campus operational oversight)
   |
Level 5: Hostel Director (Executive leadership)
   |
Level 6: Institution-Level Authority / Governing Body
```

---

## 2. Trigger Events & Thresholds
Escalation policies configure automated actions based on six operational triggers:
- `Not_Acknowledged`: Task unread or unacknowledged after initial response window.
- `Not_Accepted`: Task declined or unaccepted by primary assignee.
- `Not_Started`: Task accepted but not moved to `In_Progress` by start deadline.
- `Approaching_Deadline`: Task time elapsed reaches warning threshold (e.g. 75% or 90%).
- `Deadline_Breached`: Hard breach where resolution deadline has expired without completion.
- `Repeated_Breach`: Persistent overdue condition across multiple inspection cycles.

---

## 3. Dispatch & Multi-Channel Alerting
When an escalation triggers (`/api/v1/tasks/escalations/evaluate`):
1. An immutable record is created in `escalation_records` detailing the level, trigger reason, and recipient.
2. A high-priority alert is dispatched via Prompt 36 Centralized Notification Engine over `in_app`, `email`, and `sms`.
3. The task appears on the Supervisor and Executive Dashboards under the Critical Attention queue.
4. An event `ESCALATED` is appended to `task_activity_events`.
