# Student Lifecycle & Progression RBAC Permission Matrix

| Role | View 360° Profile | Financial Section Visibility | Modify Status | Bulk Promotion | Approve Transfer | Update Clearance | Finalize Exit |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `super_admin` | FULL | FULL | YES | YES | YES | YES | YES |
| `institutional_admin` | FULL | FULL | YES | YES | YES | YES | YES |
| `hostel_admin` | FULL | FULL | YES | YES | YES | YES | YES |
| `admission_officer` | FULL | FULL | YES | NO | VIEW | NO | NO |
| `warden` | FULL | MASKED | NO | NO | VIEW | HOSTEL ONLY | NO |
| `assistant_warden` | FULL | MASKED | NO | NO | VIEW | HOSTEL ONLY | NO |
| `finance_officer` | FULL | FULL | NO | NO | NO | FINANCE ONLY | NO |
| `accountant` | FULL | FULL | NO | NO | NO | FINANCE ONLY | NO |
| `inventory_manager` | LIMITED | MASKED | NO | NO | NO | INVENTORY ONLY | NO |
| `it_admin` | FORBIDDEN | FORBIDDEN | NO | NO | NO | NO | NO |
| `student` | SELF ONLY | SELF ONLY | NO | NO | REQUEST | NO | NO |
| `parent_guardian` | WARD ONLY | WARD ONLY | NO | NO | NO | NO | NO |
