# Role-Specific Dashboards & RBAC Isolation Guide

## 1. Role-Tailored Dashboard Architecture

Rather than imposing a monolithic dashboard, Module 4.28 provides tailored analytical cockpits via `GET /api/v1/analytics/dashboards/{role_name}`. Each cockpit filters data to the operational purview of the logged-in user:

```
+----------------------------------------------------------------------------------------------------+
|                                     ROLE DASHBOARD DISPATCHER                                      |
+----------------------------------------------------------------------------------------------------+
              |                       |                       |                      |
              v                       v                       v                      v
    +-------------------+   +-------------------+   +-------------------+  +-------------------+
    |    Super Admin    |   |      Warden       |   |    Accountant     |  | Maintenance Supv  |
    | Executive Pulse   |   | Bed Allocations   |   | Fee Dues Recovery |  | Work Order SLAs   |
    | Compliance Rates  |   | Security Incidents|   | Invoiced vs Coll. |  | Low Stock Alerts  |
    | Financial Health  |   | Night In/Out Gate |   | Payment Channels  |  | Room Out-of-Order |
    +-------------------+   +-------------------+   +-------------------+  +-------------------+
```

---

## 2. Dashboard Configurations by Role

### 2.1 Super Admin Cockpit
- **Title**: *Institutional Command & Executive Intelligence*
- **Primary KPIs**: `KPI-STUD-ENROLL`, `KPI-BED-OCC`, `KPI-FIN-COLLRATE`, `KPI-COMP-SCORE`
- **Summary Metrics**: Complete holistic executive pulse dataset.
- **Widgets**: `WIDG-EXEC-OCC` (Gauge), `WIDG-EXEC-COLL` (KPI Card), `WIDG-EXEC-COMP` (Donut), `WIDG-EXEC-MAINT` (Bar Chart).

### 2.2 Warden Cockpit
- **Title**: *Hostel Operations & Resident Welfare Intelligence*
- **Primary KPIs**: `KPI-BED-OCC`, `KPI-BED-UTIL`, `KPI-ROOM-AVAIL`, `KPI-SEC-INC`
- **Summary Metrics**: Bed occupancy breakdown per hostel, active residents, open security cases.
- **Widgets**: `WIDG-WARDEN-OCC` (Hostel Bed Allocation Card), `WIDG-WARDEN-SEC` (Security Infractions Table).

### 2.3 Accountant Cockpit
- **Title**: *Financial Performance & Collections Intelligence*
- **Primary KPIs**: `KPI-FIN-COLLRATE`, `KPI-FIN-DUES`
- **Summary Metrics**: Invoiced amount, collected amount, dues balance, payment method trends, expense disbursements.
- **Widgets**: `WIDG-ACCT-COLL` (Fee Dues Recovery Line Chart).

### 2.4 Maintenance Supervisor Cockpit
- **Title**: *Facilities, Maintenance & Infrastructure Intelligence*
- **Primary KPIs**: `KPI-MAINT-SLA`, `KPI-ROOM-AVAIL`
- **Summary Metrics**: Work order volume, average turnaround hours, open tasks, low stock inventory items.
- **Widgets**: `WIDG-MAINT-SLA` (Facilities SLAs Bar Chart), `WIDG-MAINT-ROOMS` (Room Availability Card).

---

## 3. RBAC Permissions Matrix

| Permission | Role: Super Admin | Role: Warden | Role: Accountant | Role: Maintenance Supv | Role: Student |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`analytics.view`** | Granted | Granted | Granted | Granted | Granted (Personal) |
| **`analytics.executive`** | Granted | Denied | Denied | Denied | Denied |
| **`analytics.financial`** | Granted | Denied | Granted | Denied | Denied |
| **`analytics.kpi.manage`** | Granted | Denied | Denied | Denied | Denied |
| **`analytics.export`** | Granted | Granted | Granted | Granted | Denied |
