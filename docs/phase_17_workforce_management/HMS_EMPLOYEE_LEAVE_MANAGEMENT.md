# HMS Employee Leave Management & Policy Guide

## 1. Configurable Leave Types (`employee_leave_types`)
The leave subsystem avoids hardcoding statutory entitlements, providing configurable parameters per leave classification:

| Code | Leave Name | Default Quota | Accrual Frequency | Max Consecutive | Carry Forward Max | Is Paid | Document Req. |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`CL`** | Casual Leave | 12.0 days | Monthly | 3 days | 0.0 days | Yes | No |
| **`SL`** | Sick / Medical Leave | 10.0 days | Quarterly | 15 days | 5.0 days | Yes | Yes |
| **`EL`** | Earned / Privilege Leave | 15.0 days | Annual | 30 days | 30.0 days | Yes | No |
| **`EML`** | Emergency Leave | 5.0 days | Annual | 5 days | 0.0 days | Yes | No |
| **`COMP`**| Compensatory Off | 0.0 days | None | 5 days | 0.0 days | Yes | No |
| **`LWP`** | Leave Without Pay | 0.0 days | None | 90 days | 0.0 days | No | No |

---

## 2. Leave Balance Tracking & Accruals (`employee_leave_balances`)
For every active employee and calendar year, balances are tracked dynamically:

$$\text{Available Balance} = \text{Closing Balance} - \text{Pending Approval Days}$$
$$\text{Closing Balance} = \text{Opening Balance} + \text{Accrued Days} + \text{Carried Forward} + \text{Adjusted Days} - \text{Consumed Days}$$

### 2.1 Balance Reservation Mechanics
- When an employee submits a leave request of duration $D$:
  $$\text{Pending Approval Days} \mathrel{+}= D$$
  $$\text{Available Balance} \mathrel{-}= D$$
- If the application is **Approved**:
  $$\text{Pending Approval Days} \mathrel{-}= D$$
  $$\text{Consumed Days} \mathrel{+}= D$$
  $$\text{Closing Balance} \mathrel{-}= D$$
- If the application is **Rejected** or **Cancelled**:
  $$\text{Pending Approval Days} \max(0, \text{Pending Approval Days} - D)$$
  $$\text{Available Balance} \mathrel{+}= D$$

This ensures an employee cannot overdraw leave by submitting multiple concurrent applications.

---

## 3. Leave Application & Approval Workflow
```mermaid
flowchart LR
    A["Draft Application"] --> B["Submitted (Balance Reserved)"]
    B --> C{"Manager / Warden Review"}
    C -->|"Approved"| D["Approved & Consumed"]
    C -->|"Rejected"| E["Rejected (Balance Restored)"]
    D --> F["Attendance Marked On_Leave"]
```

### 3.1 Automated Attendance Synchronization
Upon approval, the system iterates from `start_date` to `end_date` and automatically sets the employee's attendance record status to `On_Leave` with verification tag `HR_Verified`.

### 3.2 Audit Ledger (`employee_leave_transactions`)
Every balance change (Accrual, Deduction, Reversal, Manual Adjustment) creates an immutable ledger row capturing `balance_before`, `amount_days`, `balance_after`, `authorized_by_user_id`, and reference.
