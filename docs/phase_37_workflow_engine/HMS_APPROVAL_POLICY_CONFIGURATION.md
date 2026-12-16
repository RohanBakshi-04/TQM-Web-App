# HMS Approval Policy & Step Routing Configuration

## 1. Step Types & Routing Modes
Steps within a workflow definition are configured as either **Sequential** or **Parallel**:
- **Sequential**: Executes in strict ascending sequence (`step_number`). When approved, the engine evaluates whether subsequent steps are required via conditional rules.
- **Parallel**: Spawns multiple approval assignments simultaneously for all eligible approvers. The step resolves when quorum conditions are met.

---

## 2. Quorum Policy Matrix
| Quorum Policy | Condition for Step Completion | Usage Scenario |
|:---|:---|:---|
| `All` | Every assigned approver (or `required_approvals_count`) must submit `Approve`. | Disciplinary tribunals, high-risk safety inspections. |
| `Any` | Exactly 1 approval is sufficient to advance or complete. | Outpass verification, maintenance sign-off by any on-duty warden. |
| `Quorum_Count` | At least $N$ approvals (defined by `required_approvals_count`) submitted. | Committee reviews (e.g. 3 out of 5 mess committee members). |

---

## 3. Rejection Behaviors
When an approver submits `Reject`, the workflow behavior is dictated by the step's `rejection_behavior`:
1. `Reject_Workflow` (Default): The entire workflow instance transitions to `Rejected` and is finalized.
2. `Return_To_Requester`: The instance transitions to `Returned_for_Correction`, creating a correction record in `workflow_correction_requests`.
3. `Previous_Step`: Regresses the workflow back to the preceding step number for re-review.

---

## 4. SLA & Escalation Rules
Each step defines `sla_hours` (e.g. 24 or 48 hours). When an SLA timer expires:
- `None`: Retains assignment without modification.
- `Notify`: Sends high-priority reminder notification to current assignees.
- `Escalate`: Reassigns or forwards the pending task to `escalate_to_role` (e.g. escalating from Warden to Campus Director).
- `Auto_Approve`: Automatically approves the step under emergency low-risk policies.
