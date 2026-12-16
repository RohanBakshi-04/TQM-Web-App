# HMS Controlled Delegation & Substitution Guide

## 1. Concept & Business Need
Staff members (Wardens, Accountants, Maintenance Officers) frequently require temporary authority handoffs during scheduled leave, illness, or official travel. Controlled Delegation permits secure, auditable reassignment of approval authority without sharing credentials or bypassing RBAC.

---

## 2. Delegation Creation & Constraints
A delegation record specifies:
- `delegator_user_id`: The primary authority holder.
- `delegatee_user_id`: The acting surrogate.
- `start_date` and `end_date`: Enforced temporal window (`YYYY-MM-DD`).
- `reason`: Mandatory audit justification.
- `workflow_id`: Optional scope filter (restricting delegation to a specific workflow definition or `None` for all workflows).

### Anti-Circular Loop Prevention
The engine implements strict cycle detection preventing circular delegation loops:
- Immediate 2-party cycle: $A \to B$ when $B \to A$ is active.
- Transitive cycle: $A \to B \to C \to A$.
Attempting to create a delegation that creates or participates in a directed cycle raises `HTTPException 400: Circular delegation detected. Cannot delegate to a user who has active delegations back to you.`

---

## 3. Revocation & Expiration
- **Voluntary Revocation**: Delegators or Super Admins can invoke `/api/v1/workflow/delegations/{id}/revoke` at any time, transitioning status to `Revoked`.
- **Automatic Temporal Expiry**: Delegation validity checks query `start_date <= CURRENT_DATE <= end_date`. Tasks evaluated after `end_date` automatically ignore expired delegations without requiring batch cleanup jobs.

---

## 4. Audit & Accountability
When a delegatee submits a decision:
- `workflow_approval_decisions.actor_user_id` records the surrogate's identity.
- `workflow_approval_decisions.acting_on_behalf_of` records the primary delegator's identity.
- Full provenance is reflected in the approval timeline and analytical reports.
