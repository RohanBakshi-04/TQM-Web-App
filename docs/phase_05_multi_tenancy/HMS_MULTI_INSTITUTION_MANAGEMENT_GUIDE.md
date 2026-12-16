# Enterprise Multi-Institution Management Guide
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Overview & Purpose
This guide defines the end-to-end operational procedures for provisioning, maintaining, auditing, and decommissioning educational institutions in the HMS Enterprise Edition platform.

---

### 2. Institution Lifecycle States

```
+------------+       Admin Approval       +------------+
|   Draft    |  ----------------------->  |   Active   |
+------------+                            +------------+
      |                                         |
      | Discard                                 | Pre-flight Audit Passes
      v                                         v
+------------+       Decommission         +------------+
| Cancelled  |  <-----------------------  | Suspended  |
+------------+                            +------------+
                                                |
                                                | Zero Dependency Audit
                                                v
                                          +------------+
                                          |  Archived  |
                                          +------------+
```

1. **Draft**: Initial registration state. Configuration parameters and governance documents may be attached without exposing the institution to student self-registration.
2. **Active**: Fully operational. Campuses and hostels under this institution accept admissions, allocations, fee challans, and attendance logs.
3. **Suspended**: Temporarily halted. Resident students retain their room allocations, but new admissions, allocations, and room bookings are blocked.
4. **Archived**: Permanently closed. All historical records are retained in read-only mode for audit compliance.

---

### 3. Institution Onboarding Protocol

1. **Prerequisites**:
   - Institutional legal entity certificate.
   - Unique institutional code (e.g., `UCE-01`, `AITS-02`).
   - Designation of initial Institutional Administrator account.
2. **API Execution**:
   - `POST /api/v1/tenancy/institutions`
   - Payload includes legal name, registration number, address, contact coordinates, and institution type (`University`, `Engineering College`, `Medical College`, etc.).
3. **Poka-Yoke Validation**:
   - Code must be alphanumeric, uppercase, and globally unique. Duplicate submission returns `409 Conflict`.
   - Name must be unique. Duplicate submission triggers input correction prompt.

---

### 4. Pre-Flight Readiness Audits & Safety Guards

Before any institution can transition from `Active` to `Suspended` or `Archived`, the system executes an automated dependency audit:
- **Active Students Check**: Must be `0`. Active residents block suspension.
- **Active Bed Allocations Check**: Must be `0`. Un-vacated rooms block deactivation.
- **Outstanding Dues Check**: Balance amount across all invoices must be `0.00`.
- **Open Grievances Check**: Pending or escalated disciplinary/anti-ragging complaints block closure.
- **Active Staff Assignments Check**: All staff must be reassigned prior to decommissioning.

API Endpoint: `GET /api/v1/tenancy/institutions/{id}/readiness`  
Returns a comprehensive list of blocking entities and recommended remediation actions.

---

### 5. Multi-Institution Comparison & Analytics
Super Admins have access to comparative telemetry comparing performance across all institutions:
- Comparative capacity and occupancy rates.
- Outstanding vs collected fee totals.
- Maintenance turnaround times.
- Open grievance cases.

API Endpoint: `GET /api/v1/tenancy/analytics/comparative?entity_type=institution`
