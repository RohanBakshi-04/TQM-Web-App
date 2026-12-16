# Contractor & Personnel Access Management

## 1. Overview & Operational Controls
External contracting firms (`contractor_organizations`) providing services (civil maintenance, electrical, plumbing, HVAC, elevator servicing, pest control) must register their personnel (`contractor_personnel`), obtain authorized access permits (`contractor_access_permits`), and maintain shift attendance logs (`contractor_attendance`).

```mermaid
sequenceDiagram
    autonumber
    participant Org as Contractor Agency
    participant Admin as Hostel Admin / Warden
    participant Gate as Security Gate
    participant Sys as HMS Database

    Org->>Admin: Submit Organization & Personnel Credentials
    Admin->>Sys: Verify Police Background & Register Personnel
    Admin->>Sys: Issue Work Order Access Permit (PERMIT-CON-...)
    Note over Gate: Work Day Commences
    Personnel->>Gate: Present Contractor Badge
    Gate->>Sys: Record Ingress Attendance (Entry Time)
    Note over Gate: Work Day Concludes
    Personnel->>Gate: Check Out at Gate
    Gate->>Sys: Record Egress Attendance (Exit Time, Compute Total Hours)
```

## 2. Safety Briefing & Police Verification Standards
- Personnel must have `police_verification_status = 'Verified'`.
- Personnel undertaking hazardous work (elevators, high-voltage electrical, high-rise facade cleaning) require `is_hazardous_work = 1` and a linked `safety_permit_reference`.
- Daily shift hours are automatically computed:
  $$	ext{Hours Worked} = rac{T_{	ext{exit}} - T_{	ext{entry}}}{3600}$$
