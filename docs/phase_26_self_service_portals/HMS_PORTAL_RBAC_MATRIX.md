# HMS Portal Role-Based Access Control (RBAC) Matrix
**Module 4.11 / Phase 26 — Student & Parent/Guardian Self-Service Portals**
**Hostel Management System (HMS) Enterprise Edition v2.4.0**

---

## 1. Granular Permission Catalog

| Permission Code | Description | Module |
|---|---|---|
| `portal.student.dashboard.view` | View student self-service dashboard telemetry | Student Portal |
| `portal.student.profile.view` | View student profile details | Student Portal |
| `portal.student.profile.update_request` | Submit profile update requests | Student Portal |
| `portal.student.attendance.view` | View personal attendance records | Student Portal |
| `portal.student.attendance.dispute` | Submit attendance dispute requests | Student Portal |
| `portal.student.room.view` | View room and bed allocation details | Student Portal |
| `portal.student.room.transfer_request` | Submit room change requests | Student Portal |
| `portal.student.leave.view` | View personal leave and outpasses | Student Portal |
| `portal.student.leave.request` | Submit leave and outpass requests | Student Portal |
| `portal.student.finance.view` | View invoices and payment receipts | Student Portal |
| `portal.student.mess.view` | View mess menus and schedules | Student Portal |
| `portal.student.mess.feedback` | Submit mess feedback | Student Portal |
| `portal.student.laundry.view` | View laundry orders and status | Student Portal |
| `portal.student.laundry.order` | Create laundry orders | Student Portal |
| `portal.student.transport.view` | View transport route and passes | Student Portal |
| `portal.student.maintenance.view` | View submitted maintenance requests | Student Portal |
| `portal.student.maintenance.create` | Submit maintenance or housekeeping requests | Student Portal |
| `portal.student.grievance.view` | View personal grievance status | Student Portal |
| `portal.student.grievance.create` | Submit grievances | Student Portal |
| `portal.student.medical.view` | View personal medical appointments | Student Portal |
| `portal.student.medical.request` | Request medical appointment | Student Portal |
| `portal.student.documents.view` | View personal documents | Student Portal |
| `portal.student.documents.request` | Request certificates and letters | Student Portal |
| `portal.student.preferences.manage` | Manage student portal preferences | Student Portal |
| `portal.guardian.dashboard.view` | View parent/guardian ward dashboard | Guardian Portal |
| `portal.guardian.profile.view` | View guardian profile and settings | Guardian Portal |
| `portal.guardian.ward.view` | View authorized linked ward profile | Guardian Portal |
| `portal.guardian.attendance.view` | View authorized ward attendance | Guardian Portal |
| `portal.guardian.finance.view` | View authorized ward invoices and dues | Guardian Portal |
| `portal.guardian.leave.view` | View authorized ward leave and outpasses | Guardian Portal |
| `portal.guardian.transport.view` | View authorized ward transport info | Guardian Portal |
| `portal.guardian.documents.view` | View authorized ward documents | Guardian Portal |
| `portal.guardian.requests.create` | Submit guardian inquiries and requests | Guardian Portal |
| `portal.guardian.requests.view` | View guardian inquiries and responses | Guardian Portal |
| `portal.guardian.preferences.manage` | Manage guardian notification preferences | Guardian Portal |
| `portal.admin.guardian_verification.manage` | Verify guardian KYC and identity | Portal Administration |
| `portal.admin.linking.manage` | Manage student-guardian relationships | Portal Administration |
| `portal.admin.scopes.manage` | Manage guardian access consent scopes | Portal Administration |
| `portal.admin.profile_requests.manage` | Review student profile update requests | Portal Administration |
| `portal.admin.attendance_disputes.manage` | Review student attendance disputes | Portal Administration |
| `portal.admin.guardian_requests.manage` | Respond to guardian inquiries | Portal Administration |
| `portal.admin.audit.view` | View portal access audit logs | Portal Administration |

---

## 2. Role-to-Permission Mapping Matrix

| Role | System Role Name | Permissions Granted |
|---|---|---|
| **Super Admin** | `super_admin` | All `portal.*` permissions (Full administrative, student view & guardian view) |
| **Hostel Director** | `hostel_admin` | All `portal.admin.*` permissions and view access across all campuses |
| **Chief Warden** | `warden` | `portal.admin.profile_requests.manage`, `portal.admin.attendance_disputes.manage`, `portal.admin.guardian_requests.manage`, `portal.admin.linking.manage` (Facility scoped) |
| **Assistant Warden** | `assistant_warden` | `portal.admin.profile_requests.manage`, `portal.admin.attendance_disputes.manage`, `portal.admin.guardian_requests.manage` |
| **Student** | `student` | All `portal.student.*` permissions (Strictly isolated to own linked student record) |
| **Parent / Guardian** | `parent_guardian` | All `portal.guardian.*` permissions (Strictly isolated to verified linked wards within granted scopes) |
| **IT Administrator** | `it_admin` | **Explicitly restricted from private student personal records & ward telemetry** |
