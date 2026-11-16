# Student 360° Composite Profile Architecture & Guide

## 1. Architecture Overview
The Student 360° Profile aggregates fragmented domain information across 7 distinct operational subsystems into a single atomic composite payload.

```
       +-------------------------------------------------------------+
       |               STUDENT 360° COMPOSITE DOSSIER                |
       +-------------------------------------------------------------+
                                      |
         +----------------------------+----------------------------+
         |              |              |              |            |
   +-----------+  +-----------+  +-----------+  +-----------+  +-------+
   | Personal  |  | Admission |  | Academic  |  |  Hostel   |  | Guard |
   |  Section  |  |  Section  |  |  Section  |  | & Residenc|  | & Emer|
   +-----------+  +-----------+  +-----------+  +-----------+  +-------+
                                      |
                        +-------------+-------------+
                        |                           |
                  +-----------+               +-----------+
                  | Financial | (Masked for   | Services  |
                  |  Ledger   |  unauthorized |     &     |
                  |  Section  |  roles)       | Compliance|
                  +-----------+               +-----------+
```

## 2. Seven Standardized Profile Sections
1. **Personal Information**: Full legal name, unique university roll number (`student_id`), national ID, gender, DOB, blood group, email, and phone.
2. **Admission Details**: Application reference, admission cycle code, institution and campus affiliation, enrollment category, and admission date.
3. **Academic Standing**: Degree programme, branch/department, academic year, current semester, batch cohort, academic standing, and total progression history count.
4. **Hostel & Residency Facility**: Current hostel facility, building block, floor, room number, bed number, active occupancy flag, and check-in date.
5. **Guardian & Emergency Contacts**: Primary parent/guardian full name, relation, primary phone, email, residential address, emergency contact phone, and linked parent user account ID.
6. **Financial Ledger & Balances**: Fee account reference, total invoiced, total payments credited, net outstanding dues, payment status, and concession tags. *Strictly masked for unauthorized non-financial staff.*
7. **Campus Services & Compliance**: Real-time biometric attendance percentage, total logged days, recorded disciplinary warnings, active meal plan subscription, and institutional exit clearance status.

## 3. Field-Level RBAC & Security Isolation
- **Super Admin, Institutional Admin & Hostel Director**: Complete unmasked visibility across all 7 sections.
- **Finance Officer & Treasury Staff**: Full access including financial ledger.
- **Warden, Security & General Staff**: Financial ledger is masked (`is_authorized: false`, amounts zeroed out) while operational sections remain accessible.
- **Student & Linked Parent**: Isolated strictly to their own student ID or linked ward ID via `verify_student_isolation()`. Cross-student queries return `403 Forbidden`.
