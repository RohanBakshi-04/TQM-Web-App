# Hostel Management System (HMS) Enterprise Edition
## Reporting Engine REST API & Database Schema Reference
### Document Reference: `REPORT_API_DATABASE_DOCUMENTATION.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. REST API Specification: `/api/v1/reporting`

The reporting router defines 17 standardized REST endpoints:

### Data Source & Catalog Endpoints
1. `GET /api/v1/reporting/sources`: List all 13 registered data sources with available columns, types, and supported aggregations.
2. `GET /api/v1/reporting/categories`: List all 8 approved reporting categories.

### Template Management Endpoints
3. `GET /api/v1/reporting/templates`: List active report templates with optional `?category=` filter.
4. `POST /api/v1/reporting/templates`: Create a new custom report template (`reports.builder` or `reports.admin`).
5. `GET /api/v1/reporting/templates/{code}`: Retrieve full definition and configuration of a template by `template_code`.
6. `PUT /api/v1/reporting/templates/{code}`: Update an existing custom report template.
7. `DELETE /api/v1/reporting/templates/{code}`: Soft-delete/deactivate a custom template.

### Report Execution & Export Endpoints
8. `POST /api/v1/reporting/execute`: Execute a parameterized report query with pagination, filters, sorting, and aggregations.
9. `POST /api/v1/reporting/export`: Generate and return report data in CSV, Printable HTML, or JSON.

### Saved Configurations Endpoints
10. `GET /api/v1/reporting/saved-configs`: List saved personal/public report configurations.
11. `POST /api/v1/reporting/saved-configs`: Save a custom report configuration for 1-click execution.
12. `GET /api/v1/reporting/saved-configs/{id}`: Retrieve a saved configuration by ID.
13. `DELETE /api/v1/reporting/saved-configs/{id}`: Delete a saved report configuration.

### Scheduling & Recurrence Endpoints
14. `GET /api/v1/reporting/schedules`: List all active/inactive automated report schedules.
15. `POST /api/v1/reporting/schedules`: Create a new automated recurring report schedule.
16. `POST /api/v1/reporting/schedules/{id}/trigger`: Manually trigger immediate execution of a scheduled report.
17. `GET /api/v1/reporting/schedules/{id}/runs`: Retrieve execution audit history and logs for a schedule.

---

## 2. Database Schema: 5 Normalized Tables

Phase 44 introduces Schema Migration 074 (`074_m429_reporting_report_builder_scheduled_export`):

```sql
-- 1. Report Templates Table
CREATE TABLE IF NOT EXISTS report_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_code TEXT NOT NULL UNIQUE,
    template_name TEXT NOT NULL,
    category TEXT NOT NULL,
    data_source TEXT NOT NULL,
    description TEXT,
    columns_json TEXT NOT NULL,
    default_filters_json TEXT,
    default_sort_column TEXT,
    default_sort_direction TEXT DEFAULT 'ASC',
    group_by_column TEXT,
    aggregations_json TEXT,
    is_system_template INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_by_user_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Report Saved Configurations Table
CREATE TABLE IF NOT EXISTS report_saved_configurations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config_name TEXT NOT NULL,
    template_id INTEGER REFERENCES report_templates(id),
    user_id INTEGER NOT NULL,
    data_source TEXT NOT NULL,
    selected_columns_json TEXT NOT NULL,
    filter_criteria_json TEXT,
    sort_column TEXT,
    sort_direction TEXT DEFAULT 'ASC',
    aggregations_json TEXT,
    is_public INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Report Execution History Table
CREATE TABLE IF NOT EXISTS report_execution_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER REFERENCES report_templates(id),
    user_id INTEGER NOT NULL,
    data_source TEXT NOT NULL,
    execution_type TEXT NOT NULL DEFAULT 'MANUAL', -- MANUAL, SCHEDULED, EXPORT
    output_format TEXT NOT NULL DEFAULT 'JSON',   -- JSON, CSV, HTML, PDF
    parameters_json TEXT,
    row_count INTEGER NOT NULL DEFAULT 0,
    execution_time_ms REAL NOT NULL DEFAULT 0.0,
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Report Schedules Table
CREATE TABLE IF NOT EXISTS report_schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schedule_name TEXT NOT NULL,
    template_id INTEGER NOT NULL REFERENCES report_templates(id),
    frequency TEXT NOT NULL, -- daily, weekly, monthly, quarterly, cron
    cron_expression TEXT,
    export_format TEXT NOT NULL DEFAULT 'CSV',
    recipient_emails_json TEXT NOT NULL,
    delivery_channel TEXT NOT NULL DEFAULT 'email', -- email, in_app, webhook
    is_active INTEGER NOT NULL DEFAULT 1,
    last_run_at TIMESTAMP,
    next_run_at TIMESTAMP,
    created_by_user_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Scheduled Report Runs Table
CREATE TABLE IF NOT EXISTS scheduled_report_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schedule_id INTEGER NOT NULL REFERENCES report_schedules(id) ON DELETE CASCADE,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'PENDING', -- PENDING, COMPLETED, FAILED
    rows_generated INTEGER DEFAULT 0,
    file_size_bytes INTEGER DEFAULT 0,
    error_message TEXT,
    delivery_status TEXT DEFAULT 'PENDING'
);
```

### Table Relationships & Foreign Keys
- `report_saved_configurations.template_id` -> `report_templates.id`
- `report_execution_history.template_id` -> `report_templates.id`
- `report_schedules.template_id` -> `report_templates.id`
- `scheduled_report_runs.schedule_id` -> `report_schedules.id` (with `ON DELETE CASCADE`)
- Zero foreign key violations across the entire schema.
