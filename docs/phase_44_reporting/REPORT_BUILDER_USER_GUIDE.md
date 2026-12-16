# Hostel Management System (HMS) Enterprise Edition
## Report Builder User Guide: Custom Reports & Visual Data Analysis
### Document Reference: `REPORT_BUILDER_USER_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. Introduction

The **HMS Report Builder Studio** provides administrators, wardens, financial analysts, and compliance officers with a code-free interface to construct, preview, save, and export customized tabular reports using live operational data.

With the Report Builder, users can:
- Select from 13 verified institutional data sources.
- Choose specific columns and customize column display orders.
- Apply multi-condition filter rules (e.g. `status = 'Active'` AND `base_fee >= 5000`).
- Define multi-column sorting hierarchies.
- Compute aggregate summary statistics (totals, averages, minimums, maximums).
- Save personalized report configurations for repeated 1-click execution.
- Export results directly to CSV, Printable HTML, or JSON.

---

## 2. 5-Step Report Building Workflow

```
+--------------------+      +--------------------+      +--------------------+
|  1. CHOOSE SOURCE  | ---> |  2. SELECT COLUMNS | ---> |  3. APPLY FILTERS  |
|  (e.g. rooms_beds) |      |  (Hostel, Room...) |      |  (Occupancy, Type) |
+--------------------+      +--------------------+      +--------------------+
                                                                  |
                                                                  v
+--------------------+      +--------------------+      +--------------------+
|   5. SAVE/EXPORT   | <--- | 4. RUN & AGGREGATE | <--- |   3b. SET SORT     |
| (CSV, HTML, Config)|      | (Preview 25 rows)  |      |   (Hostel, Room)   |
+--------------------+      +--------------------+      +--------------------+
```

### Step 1: Select Data Source
Navigate to **Reports > Report Builder** and select your domain from the dropdown:
- *Students Directory* (`students`)
- *Admission Applications* (`admission_applications`)
- *Rooms & Bed Occupancy* (`rooms_beds`)
- *Financial Invoices* (`financial_invoices`)
- *Payment Ledger* (`financial_payments`)
- *Workforce Staff* (`hr_workforce`)
- *Maintenance Work Orders* (`operations_maintenance`)
- *Inventory Stock* (`operations_inventory`)
- *Student Grievances* (`welfare_grievances`)
- *Security Incidents* (`welfare_security`)
- *TQM Quality Audits* (`tqm_quality`)
- *Compliance Register* (`compliance_regulatory`)
- *Executive KPIs* (`executive_kpis`)

### Step 2: Select Display Columns
A checklist of all available columns for the chosen data source appears. Select only the columns needed for your analysis. For example, for an occupancy audit:
- `hostel_name`
- `building_name`
- `room_number`
- `room_type`
- `bed_number`
- `bed_status`
- `base_fee`

### Step 3: Define Filter Criteria
Click **+ Add Filter Condition** to narrow results. Multiple conditions operate with logical `AND`.
Supported operators:
- `EQ` (Equals): e.g. `bed_status` equals `Available`
- `NEQ` (Not Equals): e.g. `status` not equals `Cancelled`
- `CONTAINS` (Partial text search): e.g. `hostel_name` contains `Tower`
- `GT` / `GTE` (Greater than / or equal): e.g. `base_fee` >= 6000
- `LT` / `LTE` (Less than / or equal): e.g. `merit_score` <= 85
- `IN` (List membership): e.g. `room_type` in `["Single", "Double"]`
- `BETWEEN` (Range check): e.g. `due_date` between `2026-11-01` and `2026-11-30`

### Step 4: Preview Report & Summary Statistics
Click **Generate Preview**.
- The server compiles the query safely and renders page 1 (default 25 records).
- The total matching records count is displayed.
- Configured aggregations appear in the summary card (e.g. *Total Fee: ₹450,000*, *Average Occupancy: 77.8%*).

### Step 5: Save Configuration or Export
- **Save Configuration**: Name your query (e.g. *"Vacant Single Rooms Audit"*) to re-run it anytime without re-entering parameters.
- **Export Data**: Click **Export CSV** for spreadsheet analysis or **Printable HTML** for a clean, formal institutional report document.

---

## 3. Saving & Managing Personal Report Configurations

Each user can store an unlimited number of saved configurations.
Saved configurations store:
1. Base template reference (optional).
2. Selected data source.
3. Custom column list.
4. Filter predicates.
5. Sort column and direction.
6. Target aggregations.
7. Privacy flag: `is_public` (shared with colleagues) or private to the author.

To retrieve or run saved reports:
- Navigate to **Reports > Saved Configurations**.
- Click **Execute** on any saved item to fetch real-time data immediately.
