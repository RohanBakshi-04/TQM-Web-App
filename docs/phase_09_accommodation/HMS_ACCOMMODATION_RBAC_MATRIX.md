# HMS Enterprise Edition — Accommodation RBAC Permission Matrix
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Scope:** Role-Based Access Control Across 32 Stakeholder Roles

---

## 1. Permission Architecture
Accommodation operations are governed by fine-grained permissions:
- `accommodation:read`: View reservations, transfers, vacancies, occupancy summaries, and roommate directories.
- `accommodation:manage`: Create reservations, review/approve transfers, execute conversions, manage waitlists, and record check-ins.
- `accommodation:export`: Export reports and operational datasets in JSON and CSV formats.

---

## 2. Role Access Matrix
The matrix defines role privileges across all major stakeholder tiers:

| Role Category | Example Roles | Read / View | Submit Draft | Review / Approve | Execute Transfer | Convert Allocation | Export Reports |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **System Administration** | `super_admin`, `admin`, `system_admin` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Hostel Executive** | `chief_warden`, `deputy_warden` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Hostel Operations** | `warden`, `assistant_warden` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| **Staff & Facilities** | `caretaker`, `storekeeper`, `maintenance_staff` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Academic & Student Support** | `academic_coordinator`, `counselor` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Finance & Accounts** | `accountant`, `cashier`, `finance_officer` | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ |
| **Residents & Guardians** | `student`, `applicant`, `parent_guardian` | ✅ (Own) | ✅ (Own) | ❌ | ❌ | ❌ | ❌ |
| **External & Security** | `security_guard`, `visitor`, `auditor` | ❌ / Audit | ❌ | ❌ | ❌ | ❌ | ❌ |

---

## 3. Row-Level & Ownership Security (RLS)
1. **Students & Applicants:** Can only retrieve reservations (`/reservations`) and transfers (`/transfers`) where `student_id == current_user.student_id`.
2. **Roommate Directory:** Students can only view the roommate roster for their own allocated room (`/occupancy/roommates/{own_room_id}`). Attempting to query other rooms raises `403 FORBIDDEN`.
3. **Sensitive Field Filtering:** Student identities query sanitised views masking all credential hashes, phone numbers, and financial details.
