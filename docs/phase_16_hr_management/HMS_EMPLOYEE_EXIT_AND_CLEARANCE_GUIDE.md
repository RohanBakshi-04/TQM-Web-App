# HMS Enterprise Edition v2.4.0 — Employee Separation & Clearance Administration Guide

## Exit Formalities, Multi-Department Clearance Matrix, Final Settlement & System Offboarding

---

### 1. Separation Architecture & Workflow

Employee separation in HMS Enterprise Edition (`employee_exits` and `employee_exit_clearances`) enforces institutional security, financial accountability, and asset recovery during workforce offboarding.

#### Separation Reasons:
- `Resignation`: Voluntary employee resignation with standard contractual notice period.
- `Retirement`: Superannuation upon reaching statutory retirement age.
- `Contract_Completion`: Scheduled end of fixed-term appointment without renewal.
- `Termination`: Administrative release due to disciplinary breach or non-performance.
- `Transfer_External`: Deputation to sister university or government body.
- `Other`: Medical discharge, mutual separation, or unforeseen circumstances.

---

### 2. Multi-Department Clearance Matrix

Upon initiating an exit (`POST /api/v1/hr/exits`), the system automatically spawns seven mandatory departmental clearance gates:

| Department Scope | Verification Mandatory Scope | Clearance Criteria |
|---|---|---|
| **HR Operations** | Statutory compliance, ID badge, service books. | Verification of returned institutional ID card and biometric de-enrollment. |
| **Finance & Accounts** | Outstanding staff advances, imprest, travel settlements. | Full recovery or deduction of any travel advances or fee dues. |
| **IT Infrastructure** | Domain email, cloud storage, laptop, mobile SIM. | Revocation of ERP/email access and return of issued IT hardware. |
| **Campus Security** | Gate access card, vehicle parking decal, locker keys. | Surrender of master gate RFID card and campus gate passes. |
| **Hostel Administration** | Staff quarter inspection, hostel master keys. | Physical handover of staff quarters and inventory verification. |
| **Assets & Inventory** | Tools, uniforms, specialized equipment, library books. | Return of institutional equipment and library clearance. |
| **Department Head** | Work handover, project documentation, files custody. | Formal handover of ongoing responsibilities and records. |

---

### 3. Exit Clearance Decision Gating

The clearance status for each department can be updated via:
`PUT /api/v1/hr/exits/clearances/{id}`
Permitted statuses:
- `Pending`: Verification pending.
- `Cleared`: All equipment returned and dues reconciled.
- `Waived`: Department head or Registrar authorizes administrative waiver.

#### System Enforcement:
The exit finalization endpoint (`POST /api/v1/hr/exits/{id}/finalize`) executes a non-negotiable blocking rule:

$$\text{Count}(\text{Clearances where status} = \text{'Pending'}) = 0$$

If any clearance gate is still `Pending`, the request is rejected with `HTTP 400 Bad Request`.

---

### 4. Final Settlement & Deactivation Procedures

When all 7 clearances are cleared:
1. `final_last_working_day` and settlement remarks are recorded.
2. `employee_exits.status` updates to `Separated`.
3. `employee_profiles.employment_status` updates to `Separated` and `is_active` becomes `0`.
4. The linked user account in `users` has `is_active` set to `0`, immediately blocking login sessions.
5. All historical records (teaching evaluations, room inspection notes, service history) remain intact.
