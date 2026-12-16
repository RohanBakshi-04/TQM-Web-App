# HMS Emergency Management Role-Based Access Control (RBAC) Matrix

## 1. Overview & Security Policy
The **Emergency Management RBAC Matrix** governs permissions across 20 distinct emergency and life safety capabilities.
In accordance with Quality Target Q05, permissions enforce strict Segregation of Duties (SoD), prevent unauthorized incident activation, and protect student medical privacy.

---

## 2. RBAC Permission Mapping Matrix

| Capability / API Operation | Permission Key | Super Admin | Warden | Security Admin | Guard | Student | Visitor |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| Report Emergency Incident | `emergency:incident:report` | Yes | Yes | Yes | Yes | Yes | Yes |
| View Emergency Registry | `emergency:incident:view` | Yes | Yes | Yes | Yes | Yes (Public) | No |
| Activate Emergency Protocol | `emergency:incident:activate` | Yes | Yes | Yes | No | No | No |
| Update Emergency Status | `emergency:incident:update` | Yes | Yes | Yes | No | No | No |
| Appoint Incident Commander | `emergency:team:assign` | Yes | Yes | Yes | No | No | No |
| Publish Emergency Broadcast | `emergency:broadcast:publish`| Yes | Yes | Yes | No | No | No |
| Create Evacuation Plan | `emergency:evac:plan_create` | Yes | Yes | Yes | No | No | No |
| View Evacuation Routes | `emergency:evac:plan_view` | Yes | Yes | Yes | Yes | Yes | Yes |
| Trigger Building Evacuation | `emergency:evac:initiate` | Yes | Yes | Yes | No | No | No |
| Update Floor Clearance | `emergency:evac:update_prog` | Yes | Yes | Yes | Yes | No | No |
| Reconcile Accountability | `emergency:account:reconcile`| Yes | Yes | Yes | No | No | No |
| Verify Roll-Call Headcount | `emergency:account:verify` | Yes | Yes | Yes | Yes | Yes (Self) | No |
| Register Assistance Need | `emergency:assist:register` | Yes | Yes | Yes | Yes | Yes (Self) | No |
| View Assistance Registry | `emergency:assist:view` | Yes | Yes | Yes | Yes (Assigned) | No | No |
| Register Safety Equipment | `emergency:equip:create` | Yes | Yes | Yes | No | No | No |
| Log Equipment Inspection | `emergency:equip:inspect` | Yes | Yes | Yes | Yes | No | No |
| Schedule Simulation Drill | `emergency:drill:schedule` | Yes | Yes | Yes | No | No | No |
| Complete Drill & Evaluation| `emergency:drill:complete` | Yes | Yes | Yes | No | No | No |
| Manage DR Plans | `emergency:dr:plan_manage` | Yes | No | No | No | No | No |
| Execute Sandboxed DR Test | `emergency:dr:test_execute` | Yes | No | No | No | No | No |
| Access Emergency Dashboard | `emergency:dashboard:view` | Yes | Yes | Yes | Yes | No | No |
| Export Analytical Reports | `emergency:reports:export` | Yes | Yes | Yes | No | No | No |

---

## 3. Segregation of Duties (SoD) Rules
1. **Student Restriction**: Students can report emergencies, view public alerts, and verify their own roll-call status. They are strictly prohibited from activating emergency protocols, altering evacuation plans, or executing DR tests.
2. **Security Guard Scope**: Security guards can log floor clearances, inspect safety equipment, and take roll-call at assembly points. They cannot close emergencies or alter institutional DR plans.
3. **Disaster Recovery Isolation**: DR plan management and sandboxed test execution are strictly restricted to `Super Admin` and designated IT infrastructure roles.
