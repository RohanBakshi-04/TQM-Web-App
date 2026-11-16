# HMS Check-In, Check-Out, Clearance & No-Dues RBAC Matrix

## Role Permission Mapping Across 32 Stakeholder Roles

| Role Name | Checkin (Schedule/Confirm) | Checkout (Initiate/Review) | Clearance Sign-Off | Exit Inspection | Final Bed Release | Certificate Verify | Reports & Export |
|---|---|---|---|---|---|---|---|
| super_admin | Yes (Full) | Yes (Full) | Yes (All Depts) | Yes | Yes | Yes (Public + Full) | Yes (JSON/CSV) |
| hostel_admin | Yes | Yes | Yes (Hostel Admin) | Yes | Yes | Yes | Yes |
| chief_warden | Yes | Yes | Yes (Hostel Admin) | Yes | Yes | Yes | Yes |
| warden | Yes | Yes | Yes (Hostel Admin) | Yes | Yes | Yes | Yes |
| assistant_warden | Yes | Yes | Yes (Hostel Admin) | Yes | View Only | Yes | Yes |
| hostel_clerk | Yes | Yes (Initiate) | View Only | View Only | No | Yes | Yes |
| front_desk_officer | Yes (Walk-in) | View Only | View Only | No | No | Yes | View Only |
| admission_officer | View Only | View Only | View Only | No | No | Yes | View Only |
| finance_officer | View Only | View Only | Yes (Finance) | No | No | Yes | Yes (Finance) |
| accountant | View Only | View Only | Yes (Finance) | No | No | Yes | Yes (Finance) |
| cashier | View Only | View Only | Yes (Finance) | No | No | Yes | View Only |
| mess_manager | View Only | View Only | Yes (Mess/Finance) | No | No | Yes | View Only |
| librarian | View Only | View Only | Yes (Library) | No | No | Yes | View Only |
| it_administrator | View Only | View Only | Yes (IT Admin) | No | No | Yes | View Only |
| security_supervisor | Verify | Verify Return | Yes (Security) | No | No | Yes | View Only |
| security_guard | Intake Verify | Gate Check | Verify Departure | No | No | Yes (QR) | No |
| maintenance_supervisor | Room Readiness | View Only | Yes (Inventory) | Yes | No | Yes | View Only |
| estate_manager | View Only | View Only | Yes (Inventory) | Yes | No | Yes | View Only |
| auditor | Audit Only | Audit Only | Audit Only | Audit Only | Audit Only | Yes | Yes (All) |
| student | Self View | Self Initiate | Self View | View Inspection | Self Download | Yes (Self/Public) | No |
| parent_guardian | View Ward | View Ward | View Ward | View Ward | Download Ward | Yes (Public) | No |
| dean_student_welfare | View/Override | View/Override | Executive Waiver | View | Executive Override | Yes | Yes |
| registrar | View | View | View | No | View | Yes | Yes |
