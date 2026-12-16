# HMS Workflow Designer & Authoring Guide

## 1. Overview
The Workflow Designer allows hostel administrators and process owners to create, version, and configure business process approval flows without altering backend application code.

---

## 2. Defining a New Workflow
A workflow definition comprises header attributes and an ordered sequence of approval steps:

```json
{
  "workflow_code": "WF-ASSET-DISPOSAL",
  "name": "Hostel Asset Disposal & Write-off",
  "description": "Multi-tier review process for decommissioning broken hostel assets",
  "source_module": "Assets",
  "category": "Asset_Management",
  "trigger_event": "ASSET_DISPOSAL_REQUESTED",
  "steps": [
    {
      "step_number": 1,
      "step_name": "Physical Condition Verification",
      "step_type": "Sequential",
      "approver_type": "Role_Group",
      "approver_role": "maintenance_manager",
      "sla_hours": 24,
      "timeout_action": "Escalate",
      "escalate_to_role": "warden"
    },
    {
      "step_number": 2,
      "step_name": "Finance Valuation & Write-off Sanction",
      "step_type": "Sequential",
      "approver_type": "Role_Group",
      "approver_role": "accountant",
      "sla_hours": 48,
      "conditions": [
        {
          "field_name": "estimated_value_paise",
          "operator": ">",
          "field_value": "500000",
          "action_on_match": "Require_Step"
        }
      ]
    }
  ]
}
```

---

## 3. Versioning Protocol
When any step, condition, SLA, or routing rule of an active workflow definition is modified:
1. The existing version snapshot remains immutable in `workflow_definition_versions` with full step definitions preserved as a JSON snapshot.
2. In-flight instances continue executing against their instantiated version number (`version_number`).
3. The definition's `current_version` increments by 1.
4. New instances initiated after the update automatically adopt the new version topology.

---

## 4. Pre-Packaged Enterprise Templates
Five standardized templates are seeded out-of-the-box in `workflow_templates`:
1. `TPL-STD-TWO-TIER`: 2-step verification and authorization flow.
2. `TPL-FIN-THREE-TIER`: 3-tier financial approval with maker-checker controls.
3. `TPL-PANEL-PARALLEL`: Multi-member concurrent panel review.
4. `TPL-EXPEDITE-FAST`: Single-step expedited approval for urgent workflows.
5. `TPL-EMERGENCY-SEC`: Emergency incident triage and warden dispatch.
