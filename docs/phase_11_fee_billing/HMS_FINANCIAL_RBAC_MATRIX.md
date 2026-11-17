# HMS Enterprise Edition — Financial RBAC Matrix & Access Control

## 1. Permission Matrix
| Role | View Fees & Invoices | Configure Structures | Run Bulk Billing | Request Adjustments | Approve Adjustments | Waive Penalties | Export Reports |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Super Admin** | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| **Hostel Admin** | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| **Accountant** | Yes | Yes | Yes | Yes | No (Maker only) | No | Yes |
| **Cashier** | Yes | No | No | No | No | No | Read Only |
| **Warden** | Yes (Hostel Scope) | No | No | No | No | No | Hostel Only |
| **Student** | Own Only | No | No | No | No | No | Own Stmt |
| **Parent/Guardian** | Linked Ward Only | No | No | No | No | No | Ward Stmt |

## 2. Segregation of Duties (Maker-Checker)
1. **Fee Adjustments**:
   - Requester (`Accountant`) cannot approve their own adjustment requests.
   - Approval is restricted to `super_admin` or `admin`.
2. **Late Fee Waivers**:
   - Only `super_admin` and `admin` possess executive authority to waive accrued penalties.
   - Every waiver requires an explicit string reason recorded in `waiver_reason`.
