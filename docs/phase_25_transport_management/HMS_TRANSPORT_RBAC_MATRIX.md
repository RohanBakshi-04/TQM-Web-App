# Role-Based Access Control (RBAC) Matrix: Transport Management (Module 4.10)
## Permission Assignments & Stakeholder Authorization Architecture

---

### 1. Transport Permission Definitions

Migration `055_m410_transport_fleet_gps_management` establishes 26 granular permissions under the `transport` module:

| Permission Code | Display Name & Description | Sensitivity |
| :--- | :--- | :--- |
| `transport.dashboard.view` | View transport fleet executive dashboard and KPIs | Low |
| `transport.services.manage` | Configure transport services, categories, and policies | High |
| `transport.vehicles.view` | View vehicle registry, specs, and operational statuses | Low |
| `transport.vehicles.manage` | Register, update, and manage vehicle fleet records | Medium |
| `transport.drivers.view` | View driver profiles, duty availability, and licences | Low |
| `transport.drivers.manage` | Onboard drivers, manage credentials, and assign duties | Medium |
| `transport.attendants.manage` | Register and assign bus conductors and attendants | Medium |
| `transport.routes.view` | View routes, ordered stops, and timetable schedules | Low |
| `transport.routes.manage` | Create routes, geocode stops, and configure capacities | Medium |
| `transport.allocations.view` | View student route allocations and digital passes | Low |
| `transport.allocations.manage` | Process student transport applications and issue passes | Medium |
| `transport.requests.submit` | Submit on-demand booking requisitions | Low |
| `transport.requests.approve` | Approve/reject transport booking requests | High |
| `transport.trips.execute` | Dispatch, start, update odometer, and complete trips | Medium |
| `transport.passengers.board` | Record passenger boarding and QR pass verification | Low |
| `transport.inspections.manage` | Conduct pre-trip safety checklists and log defects | Medium |
| `transport.gps.view` | Access live GPS telemetry and location trail feeds | Low |
| `transport.geofences.manage` | Configure geofence boundaries and alert thresholds | High |
| `transport.documents.manage` | Manage vehicle RC, insurance, PUC, and renewals | High |
| `transport.fuel.manage` | Log fuel entries, calculate efficiency, and log expenses | Medium |
| `transport.incidents.manage` | Report incidents and trigger maintenance work orders | High |
| `transport.reports.view` | Generate and export transport SLA and audit reports | Low |

---

### 2. Stakeholder Role Mapping

The permissions are mapped to institutional personas:

```mermaid
flowchart TD
    SA[Super Admin Role 1] --> ALL[All 26 Transport Permissions]
    HA[Hostel Admin Role 2] --> ALL
    TS[Transport Supervisor Role 58] --> ALL
    W[Warden Role 3] --> W_PERM[Student Allocations, Boarding Manifest, Incidents, GPS View]
    ACC[Accountant Role 6] --> ACC_PERM[Fuel & Operating Expenses, Vehicle Documents, Reports]
    D[Driver Role 42] --> D_PERM[Pre-Trip Inspection, Trip Start/Complete, Passenger Boarding]
    STU[Student Role 4] --> STU_PERM[View Own Pass, Submit Requisition, View Route Timetable]
```

#### Detailed Access Matrix

| Role | Role ID | Permitted Actions |
| :--- | :---: | :--- |
| **Super Admin** | `1` | Full administrative control across all transport services, fleet, drivers, routes, geofences, finances, and system invariants. |
| **Hostel Admin** | `2` | Full fleet and transit management for campus operations. |
| **Transport Supervisor** | `58` | Daily operational control: vehicle dispatch, driver rosters, inspections, GPS tracking, fuel logging, and incident management. |
| **Warden** | `3` | Student transit monitoring: approve hostel event requisitions, verify student passenger boarding, view live bus tracking. |
| **Accountant** | `6` | Financial oversight: verify fuel receipts, approve toll/parking expenses, audit student transport fee collections. |
| **Driver / Conductor** | - | Operational role: conduct pre-trip inspections, record departure/arrival odometers, scan student QR passes. |
| **Student** | `4` | Self-service: apply for route bus pass, display digital QR pass, request event transit. |
