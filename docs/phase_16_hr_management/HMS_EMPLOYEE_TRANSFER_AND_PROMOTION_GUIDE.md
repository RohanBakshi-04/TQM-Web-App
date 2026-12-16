# HMS Enterprise Edition v2.4.0 — Employee Transfer & Promotion Guide

## Internal Mobility, Role Progression, Transfer Execution & Designation Governance

---

### 1. Internal Transfer Management

Internal transfers manage workforce movements across departments, campuses, hostels, and supervisory reporting lines without disrupting historical operational data.

#### Transfer Types:
- `Department`: Movement between operational departments (e.g., Hostel Operations to Student Welfare).
- `Campus`: Relocation between institutional campuses.
- `Hostel`: Reassignment between hostel buildings (e.g., Boys Hostel 1 to Girls Hostel 2).
- `Designation`: Functional title reassignment.
- `Reporting_Manager`: Reassignment of supervisory reporting hierarchy.
- `Composite`: Multi-dimensional reassignment (e.g., simultaneous campus and hostel move).

#### Transfer Workflow:
```
+-------------+      Approve / Reject      +--------------------+      Execute      +--------------+
|  Requested  |  ------------------------> | Approved / Rejected|  ---------------> |   Executed   |
+-------------+                            +--------------------+                   +--------------+
```
- **Execution Effect**: When an approved transfer is executed (`action = "Execute"`), the system automatically updates the employee's master record (`employee_profiles`) with the target `department_id`, `campus_id`, `hostel_id`, or `reporting_manager_id`.

---

### 2. Employee Promotion Framework

Promotions reflect vertical career progression, recognizing exemplary service, advanced qualification attainment, or outstanding annual performance ratings.

#### Promotion Data Model:
- `promotion_reference`: Serial code `HMS-PRM-YYYYMM-XXXXXX`.
- `employee_id`: Foreign key reference to `employee_profiles(id)`.
- `previous_designation_id` & `new_designation_id`: Designation identifiers from `designations`.
- `previous_salary_paise` & `new_salary_paise`: Compensation adjustment in integer paise.
- `effective_date`: Date from which new title and pay scale become active.
- `justification`: Documented merit rationale (e.g., *Outstanding 5/5 score in Annual Appraisal*).
- `status`: `Requested`, `Approved`, `Rejected`, or `Executed`.

#### Execution Effect:
Executing a promotion (`action = "Execute"`):
1. Updates `employee_profiles.designation_id` to `new_designation_id`.
2. Updates `updated_at` timestamp.
3. Automatically creates an updated employment contract or amends existing active contract.
4. Preserves complete historical audit trail in `employee_promotions`.
