# HMS Approver Resolution & Routing Guide

## 1. Resolution Mechanics
The Approver Resolution subsystem dynamically computes the list of eligible `user_id`s for each workflow step based on the step configuration and request context:

```
+-------------------------------------------------------------------------------+
|                        APPROVER RESOLUTION STRATEGIES                         |
+-------------------------------------------------------------------------------+
| 1. Direct_User       -> Specific user_id assigned statically.                 |
| 2. Role_Group        -> All active users with target role (e.g. 'warden').    |
| 3. Department_Head   -> head_user_id resolved from departments table.         |
| 4. Hierarchy_Manager -> Direct manager of requester from employee records.    |
| 5. Authority_Matrix  -> Matches transaction category and maximum amount cap. |
+-------------------------------------------------------------------------------+
```

---

## 2. Dynamic Delegation Expansion
When approvers are resolved, the engine automatically checks `workflow_delegations`:
- If an approver $U_i$ has an active delegation to $U_d$ valid for the current timestamp (`start_date <= today <= end_date`), $U_d$ is appended to the eligible approvers list.
- Both the primary delegator and delegatee retain the ability to act on the task unless explicitly restricted.
- The assignment captures `acting_on_behalf_of` in `workflow_approval_decisions` when the delegatee executes the decision.

---

## 3. Fallback Hierarchy
If a resolution strategy yields zero active eligible approvers (e.g. vacant department head or empty role group):
1. The engine falls back to the system `Super Admin` (user ID 1).
2. An audit warning event `APPROVER_RESOLUTION_FALLBACK` is logged in `workflow_audit_log`.
3. An administrative notification is dispatched to alert system administrators of the unassigned task.
