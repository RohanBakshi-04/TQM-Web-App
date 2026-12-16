# HMS Universal Workflow Architecture Specification

## 1. Topological Decomposition

The Universal Workflow Engine separates workflow definition, instance execution, approver assignment, and audit history into decoupled sub-components:

```mermaid
flowchart TD
    WD[Workflow Definitions & Versions] -->|Instantiate| WI[Workflow Instance]
    WI -->|Current Step| WS[Workflow Steps]
    WS -->|Evaluate| WSC[Step Conditions]
    WS -->|Resolve| WAA[Approval Assignments]
    WAA -->|Delegated to| WDg[Workflow Delegations]
    WAA -->|Acted by Approver| WAD[Approval Decisions]
    WAD -->|Update State| WI
    WAD -->|Trigger| NOTIF[Prompt 36 Notification Engine]
    WAD -->|Record| WAL[Workflow Audit Log]
    WAD -->|Request Changes| WCR[Correction Requests]
```

---

## 2. Execution Engine Lifecycle States
An instantiated workflow transitions through the following discrete operational states:
1. `Pending_Approval`: Active workflow awaiting decision on its current step.
2. `Partially_Approved`: Parallel step where one or more approvers have approved, but quorum (`All` or `Quorum_Count`) has not yet been achieved.
3. `Approved`: All sequential and parallel steps successfully completed and authorized.
4. `Rejected`: A reviewer rejected the request, terminating execution (unless configured to bounce back).
5. `Returned_for_Correction`: Approver returned the submission to the requester for clarification or document amendment.
6. `Cancelled`: Initiator or Super Admin cancelled the pending request.
7. `Completed`: Post-approval fulfillment actions executed.

---

## 3. Dynamic Approver Resolution Engine
Approver resolution supports 5 distinct strategies configured on each step:
- `Direct_User`: Specific `user_id` statically designated (e.g. Campus Director).
- `Role_Group`: All active users assigned a target role (e.g. `warden`, `accountant`, `maintenance_manager`).
- `Department_Head`: The designated `head_user_id` of the referenced department.
- `Hierarchy_Manager`: Reporting manager of the requester resolved from the HR employee hierarchy.
- `Authority_Matrix`: Dynamic lookup into `approval_authority_matrix` selecting the role with sufficient monetary authorization matching the transaction category and amount.

---

## 4. Quorum Calculation & State Advancement
For parallel steps (`step_type = 'Parallel'`), quorum policies determine when the step is considered satisfied:
$$\text{Quorum Satisfied} = 
\begin{cases} 
\text{approved\_count} \ge \min(\text{required\_approvals\_count}, \text{total\_count}) & \text{if policy} = \text{'All'} \\
\text{approved\_count} \ge 1 & \text{if policy} = \text{'Any'} \\
\text{approved\_count} \ge \text{required\_approvals\_count} & \text{if policy} = \text{'Quorum\_Count'}
\end{cases}$$
When satisfied, the engine evaluates conditions for the subsequent step number. If all subsequent steps are bypassed or exhausted, the instance state transitions directly to `Approved`.
