# Nonconformity Management & CAPA Lifecycle Guide

## 1. Nonconformity Register
Nonconformities are captured with unique reference numbers (`NC-YYYY-XXXXXX`), severity classifications, and detection origins:
- `Critical`: Direct safety, hygiene, or security hazards requiring 24h remediation.
- `Major`: Process breakdowns or facility failures impacting resident comfort.
- `Minor`: Procedural deviations without direct safety risk.
- `Observation`: Recommendations for improvement.

## 2. 11-Step CAPA Lifecycle
1. Nonconformity identification and registration.
2. Severity triage and responsible process owner assignment.
3. Root cause analysis (5 Whys or Fishbone diagram).
4. Action plan formulation (Corrective, Preventive, or Both).
5. Milestone scheduling and deadline enforcement.
6. Automated task generation via Prompt 38 Task Engine (`linked_task_id`).
7. Approval gating via Prompt 37 Workflow Engine (`linked_workflow_instance_id`).
8. Execution and documentary evidence submission.
9. Objective effectiveness verification by independent auditor.
10. Verification outcome logging (`Effective`, `Partially_Effective`, `Ineffective`).
11. Formal closure or re-investigation.
