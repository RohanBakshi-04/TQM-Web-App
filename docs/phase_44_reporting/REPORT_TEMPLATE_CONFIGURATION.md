# Hostel Management System (HMS) Enterprise Edition
## Report Template Configuration & Institutional System Templates
### Document Reference: `REPORT_TEMPLATE_CONFIGURATION.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. Overview & Template Principles

Report Templates in HMS represent verified institutional reporting specifications. They encapsulate standard column definitions, default filter predicates, sorting logic, and aggregation formulas for repeated, audited usage across departments.

### System Templates vs. Custom Templates
- **System Templates (`is_system_template = 1`)**: Built-in institutional templates provisioned during system installation and schema migration. These templates cannot be deleted and guarantee continuous operational visibility for accreditation and auditing.
- **Custom Templates (`is_system_template = 0`)**: User-authored templates created by authorized administrators (`reports.builder` / `reports.admin`) to meet dynamic administrative needs.

---

## 2. Standard Institutional System Templates

HMS Enterprise ships with 9 pre-calibrated baseline templates covering all operational domains:

### 1. Enrolled Student Directory (`TPL-STUD-DIR`)
- **Category**: Student_Admission
- **Data Source**: `students`
- **Default Columns**: `student_id`, `first_name`, `last_name`, `branch`, `academic_year`, `email`, `phone`, `status`
- **Default Filters**: `[{"column": "status", "operator": "EQ", "value": "Active"}]`
- **Default Sort**: `student_id ASC`
- **Purpose**: Master list of active residents for roster management and campus safety checks.

### 2. Admission Applications Funnel (`TPL-ADM-FUNNEL`)
- **Category**: Student_Admission
- **Data Source**: `admission_applications`
- **Default Columns**: `application_number`, `applicant_name`, `branch`, `preferred_room_type`, `application_status`, `merit_score`, `applied_at`
- **Default Filters**: `[]`
- **Default Sort**: `applied_at DESC`
- **Purpose**: Intake tracking, merit analysis, and capacity forecasting during admission seasons.

### 3. Bed Occupancy & Vacancy Summary (`TPL-OCC-SUMMARY`)
- **Category**: Accommodation
- **Data Source**: `rooms_beds`
- **Default Columns**: `hostel_name`, `building_name`, `room_number`, `room_type`, `bed_number`, `bed_status`, `base_fee`
- **Default Filters**: `[]`
- **Default Sort**: `hostel_name ASC, room_number ASC`
- **Purpose**: Physical inventory utilization and vacant bed audit across all hostels.

### 4. Financial Invoices & Outstanding Receivables (`TPL-FIN-COLLECTION`)
- **Category**: Financial
- **Data Source**: `financial_invoices`
- **Default Columns**: `invoice_number`, `student_id`, `total_amount`, `paid_amount`, `balance_due`, `due_date`, `status`
- **Default Filters**: `[{"column": "balance_due", "operator": "GT", "value": 0}]`
- **Default Sort**: `due_date ASC`
- **Aggregations**: `[{"column": "balance_due", "function": "SUM"}, {"column": "paid_amount", "function": "SUM"}]`
- **Purpose**: Accounts receivable tracking and revenue recovery management.

### 5. Staff Attendance & Workforce Directory (`TPL-HR-ATTEND`)
- **Category**: HR_Workforce
- **Data Source**: `hr_workforce`
- **Default Columns**: `employee_code`, `first_name`, `last_name`, `designation`, `department_name`, `employment_type`, `status`
- **Default Filters**: `[{"column": "status", "operator": "EQ", "value": "Active"}]`
- **Default Sort**: `department_name ASC, employee_code ASC`
- **Purpose**: Human resource roster, active duty staff tracking, and department assignments.

### 6. Facilities Maintenance SLA Analysis (`TPL-MAINT-SLA`)
- **Category**: Operational
- **Data Source**: `operations_maintenance`
- **Default Columns**: `request_number`, `title`, `category`, `priority`, `status`, `created_at`, `resolved_at`
- **Default Filters**: `[]`
- **Default Sort**: `created_at DESC`
- **Purpose**: Maintenance ticket volume, priority breakdown, and repair resolution metrics.

### 7. Security Incidents Register (`TPL-SEC-INC`)
- **Category**: Student_Welfare_Security
- **Data Source**: `welfare_security`
- **Default Columns**: `incident_number`, `incident_type`, `severity`, `status`, `incident_date`, `location`
- **Default Filters**: `[]`
- **Default Sort**: `incident_date DESC`
- **Purpose**: Campus security tracking, incident severity audits, and disciplinary records.

### 8. TQM Quality Audits Summary (`TPL-TQM-AUDIT`)
- **Category**: TQM_Compliance
- **Data Source**: `tqm_quality`
- **Default Columns**: `audit_code`, `audit_type`, `scope`, `scheduled_date`, `status`, `findings_summary`
- **Default Filters**: `[]`
- **Default Sort**: `scheduled_date DESC`
- **Purpose**: Internal quality audits, findings review, and CAPA follow-up tracking.

### 9. Executive Operational KPIs (`TPL-EXEC-KPI`)
- **Category**: Executive
- **Data Source**: `executive_kpis`
- **Default Columns**: `kpi_code`, `kpi_name`, `category`, `target_value`, `actual_value`, `measurement_unit`, `status`
- **Default Filters**: `[]`
- **Default Sort**: `category ASC, kpi_code ASC`
- **Purpose**: Leadership briefing, institutional benchmarks, and performance dashboards.

---

## 3. Template Schema Specification (JSON)

When creating or modifying report templates via the API or Template Manager:

```json
{
  "template_code": "TPL-CUSTOM-ROOM-VACANT",
  "template_name": "Vacant Premium Rooms Roster",
  "category": "Accommodation",
  "data_source": "rooms_beds",
  "description": "Lists all vacant single and double deluxe rooms across all blocks",
  "columns": [
    "hostel_name",
    "building_name",
    "room_number",
    "room_type",
    "bed_number",
    "bed_status",
    "base_fee"
  ],
  "default_filters": [
    {
      "column": "bed_status",
      "operator": "EQ",
      "value": "Available"
    },
    {
      "column": "base_fee",
      "operator": "GTE",
      "value": 5000
    }
  ],
  "default_sort_column": "base_fee",
  "default_sort_direction": "DESC",
  "group_by_column": "hostel_name",
  "aggregations": [
    {
      "column": "bed_number",
      "function": "COUNT"
    },
    {
      "column": "base_fee",
      "function": "AVG"
    }
  ]
}
```
