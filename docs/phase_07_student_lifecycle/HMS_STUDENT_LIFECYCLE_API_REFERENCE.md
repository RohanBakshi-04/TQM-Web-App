# Student Lifecycle & Academic Progression API Reference

## Endpoints Summary

| Method | Endpoint | Description | Authorized Roles |
|---|---|---|---|
| `GET` | `/api/v1/students/{student_id}/360` | Comprehensive 7-Section 360° Profile | Super Admin, Admins, Wardens, Student (Self), Parent (Ward) |
| `POST` | `/api/v1/students/{student_id}/status` | Update Lifecycle Status | Super Admin, Institutional Admin, Hostel Admin |
| `GET` | `/api/v1/students/{student_id}/status-history` | Status Transition History | Administrative Staff, Student (Self) |
| `POST` | `/api/v1/students/{student_id}/progression` | Record Individual Academic Progression | Super Admin, Institutional Admin, Hostel Admin |
| `GET` | `/api/v1/students/{student_id}/progression` | Progression History | Administrative Staff, Student (Self) |
| `POST` | `/api/v1/students/progression/bulk-preview` | Bulk Academic Promotion Preview | Super Admin, Institutional Admin, Hostel Admin |
| `POST` | `/api/v1/students/progression/bulk-execute` | Bulk Academic Promotion Execution | Super Admin, Institutional Admin, Hostel Admin |
| `POST` | `/api/v1/students/transfers` | Submit Student Transfer Request | Super Admin, Admins, Student (Self) |
| `GET` | `/api/v1/students/transfers` | List Transfer Requests | Administrative Staff |
| `POST` | `/api/v1/students/transfers/{id}/review` | Review & Approve/Reject Transfer | Super Admin, Institutional Admin, Hostel Admin |
| `POST` | `/api/v1/students/programme-changes` | Submit Programme/Branch Change | Super Admin, Admins, Student (Self) |
| `GET` | `/api/v1/students/programme-changes` | List Programme Changes | Administrative Staff |
| `POST` | `/api/v1/students/programme-changes/{id}/review` | Review Programme Change | Super Admin, Institutional Admin |
| `POST` | `/api/v1/students/interruptions` | Submit Academic Interruption (Leave) | Super Admin, Admins, Student (Self) |
| `GET` | `/api/v1/students/interruptions` | List Interruptions | Administrative Staff |
| `POST` | `/api/v1/students/interruptions/{id}/review` | Review Interruption | Super Admin, Institutional Admin |
| `POST` | `/api/v1/students/interruptions/{id}/rejoin` | Submit Rejoining Application | Super Admin, Admins, Student (Self) |
| `POST` | `/api/v1/students/interruptions/{id}/approve-rejoin` | Approve Rejoining Application | Super Admin, Institutional Admin |
| `POST` | `/api/v1/students/exits` | Initiate Student Exit (Graduation/Withdrawal) | Super Admin, Institutional Admin, Hostel Admin |
| `GET` | `/api/v1/students/exits` | List Student Exits | Administrative Staff |
| `POST` | `/api/v1/students/exits/{id}/clearance` | Update Departmental Clearance | Department Officers (Hostel, Finance, Library, etc.) |
| `POST` | `/api/v1/students/exits/{id}/finalize` | Finalize Exit & Release Bed | Super Admin, Institutional Admin, Hostel Admin |
| `GET` | `/api/v1/students/{student_id}/timeline` | Immutable Chronological Timeline | Administrative Staff, Student (Self), Parent (Ward) |
| `GET` | `/api/v1/students/lifecycle/kpis` | Real Database Lifecycle Dashboard KPIs | Administrative Staff |
