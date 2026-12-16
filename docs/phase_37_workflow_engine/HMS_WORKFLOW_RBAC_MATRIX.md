# HMS Workflow RBAC & Privileged Access Control Matrix

## 1. Role-Based Permissions
18 discrete granular workflow permissions are registered in `permissions` and bound to administrative, managerial, and student roles:

| Permission Name | Super Admin | Hostel Admin | Warden | Accountant | Student / Staff |
|:---|:---:|:---:|:---:|:---:|:---:|
| `view_workflow_definitions` | ✅ | ✅ | ✅ | ✅ | ✅ |
| `manage_workflow_definitions` | ✅ | ✅ | ❌ | ❌ | ❌ |
| `initiate_workflows` | ✅ | ✅ | ✅ | ✅ | ✅ |
| `view_workflow_instances` | ✅ | ✅ | ✅ | ✅ | ✅ (Own) |
| `approve_workflow_steps` | ✅ | ✅ | ✅ | ✅ | ❌ |
| `manage_workflow_delegations` | ✅ | ✅ | ✅ | ✅ | ❌ |
| `manage_workflow_authority` | ✅ | ❌ | ❌ | ❌ | ❌ |
| `view_workflow_analytics` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `audit_workflow_actions` | ✅ | ❌ | ❌ | ❌ | ❌ |

---

## 2. Dynamic Scope Constraints
- **Student Scope**: Students can view only workflow instances where `requester_user_id == current_user.id`.
- **Warden Scope**: Wardens access inbox items assigned to them directly or via active role-group matching their assigned hostel blocks.
- **Super Admin Emergency Override**: Super Admin can inspect, reassign, or cancel any stuck workflow across all institutional scopes.
