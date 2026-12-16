# Hostel Management System (HMS) Enterprise Edition
## Module 4.29: Reporting, Report Builder & Scheduled Export Engine Architecture
### Document Reference: `HMS_REPORTING_ENGINE_DOCUMENTATION.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. Executive Summary & Purpose

The **Centralized Reporting, Report Builder & Scheduled Export Engine** serves as the universal institutional business intelligence, operational extract, and regulatory compliance reporting backbone of the Hostel Management System (HMS).

Operational leaders, financial auditors, hostel wardens, compliance inspectors, and department heads require structured, validated, and reproducible data extracts across disparate domains. Prior to Phase 44, ad-hoc reports relied on fragmented queries scattered across specific views. Phase 44 consolidates and institutionalizes all reporting capabilities into a high-performance, strictly parameterized, multi-tenant enterprise reporting framework.

### Core Capabilities
1. **Parameterized Safe Query Engine**: Zero raw SQL injection risk. Dynamic queries are constructed strictly from whitelisted data source dictionaries and parameterized placeholders.
2. **Standardized Operational Templates**: 9 pre-configured institutional system templates covering Student Directory, Admissions, Bed Occupancy, Invoices & Receivables, HR Workforce, Maintenance SLAs, Security Incidents, TQM Audits, and Executive KPIs.
3. **Flexible Report Builder**: Author custom reporting configurations with custom column subsets, compound filter predicates, custom sorting, aggregations (`COUNT`, `SUM`, `AVG`, `MIN`, `MAX`), and group-by dimensions.
4. **Multi-Format Export Engine**: Immediate generation of CSV, structured JSON, and styled printable HTML with institutional headers, filter summaries, and audit stamps.
5. **Scheduled Report Execution**: Automated recurrence engine supporting daily, weekly, monthly, and cron-based report generation integrated with the Centralized Notification Engine (Prompt 36).
6. **Execution Audit & Data Governance**: Every report execution and scheduled run is permanently logged with execution duration, row counts, parameter hashes, and user attributions.
7. **Role-Based Sensitive Data Masking**: Automatic obfuscation of phone numbers, email addresses, and transaction references for non-administrative roles.

---

## 2. Architectural Diagram

```
+-----------------------------------------------------------------------------------+
|                            ENTERPRISE CLIENT LAYER                                |
|  Web Dashboard UI  |  Report Builder Studio  |  Schedule Manager  |  REST Consumers  |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                        REST API ROUTER: /api/v1/reporting                        |
|  - GET /sources                       - POST /execute                             |
|  - GET /templates                     - POST /export                              |
|  - POST /templates                    - POST /saved-configs                       |
|  - GET /templates/{code}              - POST /schedules                           |
|  - PUT /templates/{code}              - POST /schedules/{id}/trigger              |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                     ENTERPRISE REPORTING SERVICE (CORE LOGIC)                     |
|  +-----------------------------------------------------------------------------+  |
|  | DATA SOURCE REGISTRY (13 Domains)                                           |  |
|  | - students               - rooms_beds             - financial_invoices      |  |
|  | - financial_payments     - hr_workforce           - operations_maintenance  |  |
|  | - operations_inventory   - welfare_grievances     - welfare_security        |  |
|  | - tqm_quality            - compliance_regulatory  - executive_kpis          |  |
|  +-----------------------------------------------------------------------------+  |
|                                        |                                          |
|                                        v                                          |
|  +-----------------------------------------------------------------------------+  |
|  | SAFE PARAMETERIZED QUERY COMPILER                                           |  |
|  | - Validates requested columns against approved field_map                     |  |
|  | - Compiles WHERE predicates (EQ, NEQ, CONTAINS, GT, GTE, LT, LTE, IN, BETWEEN)|  |
|  | - Validates ORDER BY columns and direction (ASC / DESC)                       |  |
|  | - Appends LIMIT & OFFSET for server-side pagination                          |  |
|  +-----------------------------------------------------------------------------+  |
|                                        |                                          |
|         +------------------------------+------------------------------+           |
|         |                                                             |           |
|         v                                                             v           |
|  +---------------------------+                               +-----------------+  |
|  | EXPORT FORMATTER          |                               | SCHEDULE ENGINE |  |
|  | - CSV Generation          |                               | - Recurring job |  |
|  | - Printable HTML Engine   |                               | - Notif Trigger |  |
|  | - JSON Streaming          |                               | - Run Auditing  |  |
|  +---------------------------+                               +-----------------+  |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                         DATABASE LAYER (SQLite WAL MODE)                          |
|  +--------------------------+  +--------------------------+  +------------------+ |
|  | report_templates         |  | report_saved_configs     |  | report_schedules | |
|  +--------------------------+  +--------------------------+  +------------------+ |
|  | report_execution_history |  | scheduled_report_runs    |  | schema_migrations| |
|  +--------------------------+  +--------------------------+  +------------------+ |
+-----------------------------------------------------------------------------------+
```

---

## 3. Approved Functional Report Categories & Data Sources

The engine strictly maps reporting queries to 8 functional categories across 13 core operational data sources:

| Category | Data Source Key | Primary Underlying Table | Description & Scope |
| :--- | :--- | :--- | :--- |
| **Student & Admission** | `students` | `students` | Enrolled resident directory with room and bed associations |
| **Student & Admission** | `admission_applications` | `admission_applications` | Entrance applications, preferred room types, merit scores |
| **Accommodation** | `rooms_beds` | `beds` | Full physical occupancy matrix: hostels, buildings, floors, rooms, beds |
| **Financial** | `financial_invoices` | `invoices` | Institutional invoice ledger, total dues, paid amounts, balances |
| **Financial** | `financial_payments` | `payments` | Transaction ledger, payment modes, gateway receipts |
| **HR & Workforce** | `hr_workforce` | `employee_profiles` | Staff directory, departments, designations, employment status |
| **Operational** | `operations_maintenance` | `maintenance_requests` | Maintenance tickets, category, SLA status, resolution times |
| **Operational** | `operations_inventory` | `inventory_items` | Consumable stock levels, unit pricing, reorder thresholds |
| **Student Welfare & Security** | `welfare_grievances` | `complaints` | Resident grievances, escalation status, resolution tracking |
| **Student Welfare & Security** | `welfare_security` | `security_incidents` | Incident reports, severity tiers, locations, investigation |
| **TQM & Compliance** | `tqm_quality` | `tqm_quality_audits` | Quality audits, audit scopes, nonconformity summaries |
| **TQM & Compliance** | `compliance_regulatory` | `compliance_requirements` | Statutory register, due dates, risk levels, regulatory bodies |
| **Executive** | `executive_kpis` | `analytics_kpis` | High-level metrics, target vs. actual values, KPI status |

---

## 4. Query Compilation & Parameterization Security

Direct string interpolation of SQL queries is strictly prohibited in the HMS Reporting Engine.

1. **Column Resolution**:
   - Every column requested by the client is resolved against `DATA_SOURCES[source]["field_map"]`.
   - If a requested column does not exist in the dictionary, a `ValueError("Invalid column '{col}' for data source '{source}'")` is raised immediately.
2. **Predicate Compilation**:
   - Filter criteria are validated against the same field map.
   - Values are bound strictly using SQL positional parameters (`?`).
   - String concatenation of filter values into SQL is never performed.
3. **Sort Expression Verification**:
   - Sort columns are mapped to approved SQL expressions.
   - Sort direction is strictly enforced to either `ASC` or `DESC`.
4. **Pagination Hard Limits**:
   - Default page size is 25 rows; maximum page size is hard-capped at 500 rows to prevent memory exhaustion and database lock starvation.

---

## 5. Integration with Centralized Notification Engine (Prompt 36)

When scheduled reports execute automatically via `EnterpriseReportingService.trigger_scheduled_report()`:
1. The report query executes against the live database.
2. The export payload is generated in the requested format (e.g., CSV).
3. An audit log is committed to `scheduled_report_runs`.
4. If recipients are configured, a notification event is dispatched via `NotificationService`:
   - Title: `Scheduled Report Generated: {report_name}`
   - Channel: `in_app` and `email`
   - Payload: Summary metrics (total rows, execution timestamp, download URI).

---

## 6. Architectural Invariants Preservation

The implementation of Phase 44 strictly preserves all 7 verified institutional invariants:
1. **Resident Cohort**: 250 active students strictly maintained.
2. **Room Count**: 166 physical rooms across all buildings.
3. **Occupied Beds**: Exactly 250 occupied beds.
4. **Available Beds**: Exactly 71 vacant beds.
5. **Total Beds**: Exactly 321 verified beds.
6. **Foreign Key Violations**: Exactly 0 across all 637 tables.
7. **Database Integrity**: `PRAGMA integrity_check` returns `ok`.
