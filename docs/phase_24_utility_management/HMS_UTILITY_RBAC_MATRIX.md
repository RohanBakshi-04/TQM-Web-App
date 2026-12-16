# Module 4.9: Role-Based Access Control (RBAC) Matrix
**Hostel Management System (HMS) Enterprise Edition v2.4.0**  
*Document Reference: HMS-DOC-MOD49-07*  
*Namespace: `utilities`*  

---

## 1. Permission Catalog (15 Granular Permissions)

The utility management module registers 15 permissions under the `utilities` module namespace in the `permissions` table:

1. `utilities.types.view`: View utility types catalog.
2. `utilities.types.manage`: Create and update utility categories.
3. `utilities.tariffs.view`: View active and historical utility tariffs.
4. `utilities.tariffs.manage`: Create and modify rate structures, slab tiers, and taxes.
5. `utilities.meters.view`: View meter registry and telemetry locations.
6. `utilities.meters.manage`: Register, update, and replace meters.
7. `utilities.readings.view`: View meter readings and consumption histories.
8. `utilities.readings.record`: Submit manual, mobile, or IoT meter readings.
9. `utilities.readings.verify`: Review and verify submitted meter readings.
10. `utilities.readings.correct`: Perform authorized administrative reading corrections.
11. `utilities.anomalies.manage`: Review anomalies, confirm leaks, and dispatch work orders.
12. `utilities.logistics.manage`: Record water tanker deliveries, generator runs, and solar PV generation.
13. `utilities.bills.manage`: Register utility bills and record payments.
14. `utilities.allocations.manage`: Apportion consolidated bills across cost centres.
15. `utilities.dashboard.view`: Access executive telemetry dashboard and conservation targets.

---

## 2. Role-to-Permission Mapping Matrix

| Permission Code | `super_admin` | `hostel_admin` | `warden` | `maintenance_manager` | `electrician` | `plumber` | `accountant` | `maintenance_staff` |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `utilities.types.view` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `utilities.types.manage` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| `utilities.tariffs.view` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| `utilities.tariffs.manage` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| `utilities.meters.view` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `utilities.meters.manage` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ❌ | ❌ |
| `utilities.readings.view` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `utilities.readings.record` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `utilities.readings.verify` | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ✅ | ❌ |
| `utilities.readings.correct` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `utilities.anomalies.manage` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| `utilities.logistics.manage` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ❌ | ❌ |
| `utilities.bills.manage` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| `utilities.allocations.manage`| ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| `utilities.dashboard.view` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |

---

## 3. Security Invariants
- **Authorized Corrections Guard**: Only `super_admin` and `hostel_admin` can execute `PUT /readings/{id}/correct`. All prior values and reasons are immutably preserved in `utility_audit_logs`.
- **Financial Segregation**: Only `accountant`, `hostel_admin`, and `super_admin` can register provider bills and settle disbursements (`/bills/{id}/payment`).
- **Maintenance Integration**: Only authorized technical roles (`maintenance_manager`, `electrician`, `plumber`) or administrative users can dispatch corrective work orders from anomalies.
