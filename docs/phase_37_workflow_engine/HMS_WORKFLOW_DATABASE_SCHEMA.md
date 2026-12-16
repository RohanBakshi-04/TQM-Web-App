# HMS Workflow Database Schema Reference (Migration 067)

## 1. Relational Entity Overview
Schema Migration `067_m422_universal_workflow_approval_delegation_engine` introduces 14 relational tables to the live database (`hostel_web.db`), elevating the total table count to 568 with zero foreign key violations.

---

## 2. Table Catalog
1. `workflow_definitions`: Master definitions, module codes, categories, active flags, and current version numbers.
2. `workflow_definition_versions`: Immutable historical snapshots of definition configurations and steps.
3. `workflow_steps`: Ordered execution steps, step types (Sequential/Parallel), approver strategies, SLAs, timeouts, and rejection behaviors.
4. `workflow_step_conditions`: Dynamic routing rules evaluating context payloads (e.g. `amount_paise > 2500000`).
5. `workflow_templates`: Pre-packaged industry approval topologies (e.g. `TPL-STD-TWO-TIER`).
6. `workflow_instances`: Concrete runtime executions linked to entities (`entity_type`, `entity_id`) and tracking codes (`WFI-YYYYMM-XXXX`).
7. `workflow_approval_assignments`: Active or historical pending approval assignments with individual SLA deadlines.
8. `workflow_approval_decisions`: Immutable records of approval, rejection, or return actions taken by actors or on behalf of delegators.
9. `maker_checker_policies`: Separation of Duties rules (e.g. `SOD_NO_SELF_APPROVAL`).
10. `approval_authority_matrix`: Financial authorization caps categorized by role, category, and amount.
11. `workflow_delegations`: Controlled temporary delegation windows between delegator and delegatee.
12. `workflow_reassignments`: Historical audit log of manual task reassignments.
13. `workflow_correction_requests`: Bounce-back correction tasks returned to requesters.
14. `workflow_audit_log`: High-precision append-only audit trail capturing all state transitions and system events.
