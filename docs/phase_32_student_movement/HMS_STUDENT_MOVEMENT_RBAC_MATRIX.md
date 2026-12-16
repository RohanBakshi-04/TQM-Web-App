# Student Movement RBAC Matrix
**Milestone:** Phase 32 / 60 — Student Movement, Gate Pass & Curfew Management  
**Permissions Added:** 20 granular permissions  

---

## 1. RBAC Permissions Catalog

| Permission Code | Description | Module |
|---|---|---|
| `student_movement.view` | View student movement requests & registers | `student_movement` |
| `student_movement.create` | Submit student movement / outpass requests | `student_movement` |
| `student_movement.approve` | Approve student movement requests & issue passes | `student_movement` |
| `student_movement.reject` | Reject student movement requests | `student_movement` |
| `student_movement.guardian_consent` | Record guardian consent on leave requests | `student_movement` |
| `student_movement.gate_verify` | Verify QR passes at campus security gates | `student_movement` |
| `student_movement.curfew_policy_manage` | Configure hostel & campus curfew policies | `student_movement` |
| `student_movement.curfew_violation_view` | View recorded curfew violations | `student_movement` |
| `student_movement.curfew_violation_adjudicate` | Review & resolve curfew violations | `student_movement` |
| `student_movement.extension_request` | Submit requests for leave extensions | `student_movement` |
| `student_movement.extension_approve` | Adjudicate leave extension requests | `student_movement` |
| `student_movement.restriction_manage` | Impose & revoke movement restrictions | `student_movement` |
| `student_movement.presence_view` | View real-time campus presence dashboard | `student_movement` |
| `student_movement.emergency_snapshot` | Trigger emergency presence roll-calls | `student_movement` |
| `student_movement.timeline_view` | View student movement timeline & logs | `student_movement` |
| `student_movement.analytics_view` | View student movement analytics & reports | `student_movement` |
| `student_movement.category_manage` | Configure movement categories & rules | `student_movement` |
| `student_movement.pass_override` | Override expired or restricted gate passes | `student_movement` |
| `student_movement.audit_view` | Inspect movement security audit trails | `student_movement` |
| `student_movement.export` | Export movement data & compliance records | `student_movement` |

---

## 2. Role-Permission Matrix

| Permission | Super Admin (1) | Hostel Admin (2) | Warden (3) | Assist. Warden (4) | Security Guard (5) | Student (44) | Parent / Guardian (11) |
|---|---|---|---|---|---|---|---|
| `student_movement.view` | [x] | [x] | [x] | [x] | [x] | [x] (Own) | [x] (Ward) |
| `student_movement.create` | [x] | [x] | [x] | [x] | [ ] | [x] | [ ] |
| `student_movement.approve` | [x] | [x] | [x] | [x] | [ ] | [ ] | [ ] |
| `student_movement.reject` | [x] | [x] | [x] | [x] | [ ] | [ ] | [ ] |
| `student_movement.guardian_consent` | [x] | [ ] | [ ] | [ ] | [ ] | [ ] | [x] |
| `student_movement.gate_verify` | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| `student_movement.curfew_policy_manage` | [x] | [x] | [x] | [ ] | [ ] | [ ] | [ ] |
| `student_movement.curfew_violation_view` | [x] | [x] | [x] | [x] | [x] | [x] (Own) | [x] (Ward) |
| `student_movement.curfew_violation_adjudicate`| [x] | [x] | [x] | [ ] | [ ] | [ ] | [ ] |
| `student_movement.extension_request` | [x] | [ ] | [ ] | [ ] | [ ] | [x] | [ ] |
| `student_movement.extension_approve` | [x] | [x] | [x] | [x] | [ ] | [ ] | [ ] |
| `student_movement.restriction_manage` | [x] | [x] | [x] | [ ] | [ ] | [ ] | [ ] |
| `student_movement.presence_view` | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| `student_movement.emergency_snapshot` | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| `student_movement.timeline_view` | [x] | [x] | [x] | [x] | [x] | [x] (Own) | [x] (Ward) |
| `student_movement.analytics_view` | [x] | [x] | [x] | [x] | [ ] | [ ] | [ ] |
| `student_movement.category_manage` | [x] | [x] | [ ] | [ ] | [ ] | [ ] | [ ] |
| `student_movement.pass_override` | [x] | [x] | [x] | [ ] | [ ] | [ ] | [ ] |
| `student_movement.audit_view` | [x] | [x] | [x] | [ ] | [ ] | [ ] | [ ] |
| `student_movement.export` | [x] | [x] | [x] | [x] | [ ] | [ ] | [ ] |
