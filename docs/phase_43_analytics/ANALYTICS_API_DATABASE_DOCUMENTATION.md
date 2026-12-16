# Analytics Platform Database Schema & REST API Documentation

## 1. Database Schema Specification (Migration 073)

### 1.1 `analytics_kpis`
Central registry of organizational KPIs and evaluation logic.
```sql
CREATE TABLE IF NOT EXISTS analytics_kpis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kpi_code TEXT UNIQUE NOT NULL,
    kpi_name TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN (
        'Student_Admissions', 'Accommodation_Infrastructure', 'Financial_Management',
        'Workforce_HR', 'Operations_Maintenance', 'Student_Welfare_Security',
        'TQM_Quality', 'Institutional_Compliance', 'Executive_Governance'
    )),
    formula_definition TEXT NOT NULL,
    data_source TEXT NOT NULL,
    measurement_unit TEXT NOT NULL CHECK(measurement_unit IN (
        'Percentage', 'Count', 'Currency_INR', 'Duration_Hours', 'Duration_Days',
        'Score_1_to_5', 'Rate_Per_100'
    )),
    target_value REAL NOT NULL,
    actual_value REAL DEFAULT 0.0,
    warning_threshold REAL,
    critical_threshold REAL,
    reporting_frequency TEXT NOT NULL DEFAULT 'Daily' CHECK(reporting_frequency IN (
        'Real_Time', 'Hourly', 'Daily', 'Weekly', 'Monthly', 'Quarterly', 'Annual'
    )),
    responsible_department_id INTEGER REFERENCES departments(id),
    kpi_owner_id INTEGER REFERENCES users(id),
    calculation_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_freshness_seconds INTEGER DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'On_Track' CHECK(status IN (
        'On_Track', 'Needs_Attention', 'Critical_Breach', 'Data_Unavailable'
    )),
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.2 `analytics_kpi_snapshots`
Time-series snapshot ledger for historical trend analysis.
```sql
CREATE TABLE IF NOT EXISTS analytics_kpi_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kpi_id INTEGER NOT NULL REFERENCES analytics_kpis(id) ON DELETE CASCADE,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    period_type TEXT NOT NULL CHECK(period_type IN ('Daily', 'Weekly', 'Monthly', 'Quarterly', 'Annual')),
    target_value REAL NOT NULL,
    actual_value REAL NOT NULL,
    variance_value REAL,
    variance_percentage REAL,
    status TEXT NOT NULL,
    snapshot_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.3 `analytics_dashboard_widgets`
Configurable UI dashboard widget cards per role.
```sql
CREATE TABLE IF NOT EXISTS analytics_dashboard_widgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    widget_code TEXT UNIQUE NOT NULL,
    widget_title TEXT NOT NULL,
    widget_type TEXT NOT NULL CHECK(widget_type IN ('KPI_Card', 'Line_Chart', 'Bar_Chart', 'Stacked_Bar', 'Donut_Chart', 'Data_Table', 'Gauge_Metric')),
    kpi_code TEXT REFERENCES analytics_kpis(kpi_code),
    target_role TEXT NOT NULL,
    display_order INTEGER DEFAULT 0,
    refresh_interval_seconds INTEGER DEFAULT 300,
    config_json TEXT,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.4 `analytics_saved_views`
User-saved personalized filter presets and date range configurations.
```sql
CREATE TABLE IF NOT EXISTS analytics_saved_views (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    view_name TEXT NOT NULL,
    dashboard_type TEXT NOT NULL,
    filters_json TEXT,
    date_range TEXT,
    is_default INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 2. REST API Endpoint Reference

| Method | Endpoint | Description | Request Query / Body | Response Status |
| :--- | :--- | :--- | :--- | :---: |
| `GET` | `/api/v1/analytics/kpis` | List all registered KPIs | `category`, `status`, `active_only` | `200 OK` |
| `GET` | `/api/v1/analytics/kpis/{kpi_code}` | Get single KPI detail | Path: `kpi_code` | `200 OK` |
| `POST` | `/api/v1/analytics/kpis` | Create new KPI definition | Body: `KPIRegisterCreateDTO` | `201 Created` |
| `PUT` | `/api/v1/analytics/kpis/{kpi_code}` | Update KPI targets & thresholds | Body: `KPIRegisterUpdateDTO` | `200 OK` |
| `GET` | `/api/v1/analytics/kpis/{kpi_code}/snapshots`| Time-series snapshot history | Query: `days` (default: 30) | `200 OK` |
| `GET` | `/api/v1/analytics/dashboard/executive` | Holistic Executive Pulse Dashboard | None | `200 OK` |
| `GET` | `/api/v1/analytics/students` | Student Demographics & Funnel | None | `200 OK` |
| `GET` | `/api/v1/analytics/accommodation` | Room & Bed Infrastructure | None | `200 OK` |
| `GET` | `/api/v1/analytics/finance` | Revenue, Collections & Dues | None | `200 OK` |
| `GET` | `/api/v1/analytics/hr` | Workforce Headcount & Attendance | None | `200 OK` |
| `GET` | `/api/v1/analytics/operations` | Facilities, Maintenance & Inventory | None | `200 OK` |
| `GET` | `/api/v1/analytics/welfare-security` | Complaints & Security Incidents | None | `200 OK` |
| `GET` | `/api/v1/analytics/tqm-compliance` | TQM Audits & Statutory Compliance | None | `200 OK` |
| `GET` | `/api/v1/analytics/dashboards/{role_name}` | Role-Specific Analytical Cockpit | Path: `role_name` | `200 OK` |
| `GET` | `/api/v1/analytics/drilldown/{kpi_code}` | Row-Level Granular Data Drilldown | Query: `limit` (default: 50) | `200 OK` |
