# HMS Enterprise Edition — Master Data Permission Matrix
**Document Reference:** `docs/phase_03_master_data/HMS_MASTER_DATA_PERMISSION_MATRIX.md`  
**Phase:** 03 of 60 — Master Data Management & Institutional Configuration Engine  
**Classification:** Enterprise RBAC Specification & Access Control Standard  
**System Version:** HMS Enterprise Edition 2.4.0  

---

## 1. Executive Summary

Master data entities represent the foundational infrastructure and business rules of the institution. Permitting unauthorized modifications risks systemic data corruption and compromised compliance. The **HMS Enterprise Edition** enforces a strict Role-Based Access Control (RBAC) permission matrix across all 32 stakeholder roles.

---

## 2. Permission Codes for MDM Operations

- `mdm:read`: View master entity registries and hierarchy trees.
- `mdm:create`: Register new master entities (hostels, rooms, programmes, designations).
- `mdm:update`: Modify descriptive metadata and contact information.
- `mdm:activate`: Perform atomic operational switches (e.g., set current Academic Year).
- `mdm:retire`: Deprecate master entities without deleting historical linkages.
- `mdm:delete`: Hard-purge unreferenced draft records (Super Admin only).
- `mdm:audit`: Review change history ledgers and pre/post state captures.

---

## 3. Comprehensive 32-Stakeholder MDM Permission Matrix

| Stakeholder Role | Facility Hierarchy | Academic Calendar | Staff Designations | Service Catalog | System Settings | MDM Audit Logs |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Super Admin** | Full CRUD | Full CRUD & Activate | Full CRUD | Full CRUD | Full CRUD | Full Audit Access |
| **2. Hostel Director** | Read, Update | Read, Propose | Read, Update | Read, Update | Read, Update (Scoped) | View Audit Logs |
| **3. Institutional Admin** | Read, Update | Full CRUD & Activate | Read, Propose | Read | Read, Update (Scoped) | View Audit Logs |
| **4. Chief Warden** | Read (All Hostels) | Read | Read | Read | Read | Read (Own Hostel) |
| **5. Assistant Warden** | Read (Assigned Hostel)| Read | Read | Read | None | None |
| **6. Hostel Clerk** | Read (Assigned Hostel)| Read | Read | Read | None | None |
| **7. Admission Officer** | Read (Capacities) | Read (Terms) | Read | None | Read (Admission) | None |
| **8. Room Allotment Officer**| Read (Rooms & Beds) | Read | Read | None | Read (Allocation) | None |
| **9. Accountant** | Read | Read (Billing Terms)| Read | None | Read (Finance) | None |
| **10. Financial Cashier** | Read | Read | None | None | None | None |
| **11. TQM Auditor** | Read | Read | Read | Read | Read (All) | Full Audit Access |
| **12. Security Supervisor**| Read (Gates & Blocks)| None | Read (Security Staff)| None | None | None |
| **13. Security Guard** | Read (Gates Only) | None | None | None | None | None |
| **14. Surveillance Operator**| Read (Zones & Cameras)| None | None | None | None | None |
| **15. Mess Manager** | Read (Hostel Messes)| Read | None | None | Read (Mess) | None |
| **16. Head Chef** | Read (Kitchen Assets) | None | None | None | None | None |
| **17. Maintenance Manager** | Read (All Facilities)| None | Read (Technicians) | Full CRUD | Read (Maintenance)| None |
| **18. Maintenance Staff** | Read (Work Order Loc)| None | Read (Own Record) | Read (Catalog) | None | None |
| **19. Electrician** | Read (Work Order Loc)| None | None | Read (Electrical) | None | None |
| **20. Plumber** | Read (Work Order Loc)| None | None | Read (Plumbing) | None | None |
| **21. Carpenter** | Read (Work Order Loc)| None | None | Read (Carpentry) | None | None |
| **22. Housekeeping Staff** | Read (Assigned Floors)| None | None | None | None | None |
| **23. Laundry Staff** | Read (Linen Stores) | None | None | None | None | None |
| **24. Medical Officer** | Read (Clinic Wing) | None | Read (Medical Staff)| None | Read (Medical) | None |
| **25. IT Administrator** | Full Read | Full Read | Full Read | Full Read | Full CRUD | Full Audit Access |
| **26. Inventory Manager** | Read (Stores & Bins) | None | None | Read | Read (Inventory) | None |
| **27. Procurement Manager**| Read | None | None | Read | Read (Purchasing) | None |
| **28. Student Resident** | Read (Own Bed/Room)| Read (Calendar) | None | Read (Catalog) | None | None |
| **29. Parent / Guardian** | Read (Ward's Bed) | Read (Calendar) | None | None | None | None |
| **30. Transport Supervisor**| Read (Campus Stops) | None | Read (Drivers) | None | None | None |
| **31. Sports Coordinator** | Read (Sports Grounds)| None | None | None | None | None |
| **32. Grievance Officer** | Read (All Hostels) | Read | Read | Read | None | None |

---

## 4. Enforcement Mechanism

Permissions are enforced at the API gateway layer via FastAPI dependency injection:
- `require_permission("mdm:read")`
- `require_permission("mdm:create")`
- `require_permission("mdm:activate")`
- `require_permission("mdm:update")`
- `require_role(["super_admin", "institutional_admin", "hostel_admin"])`

Unauthorized calls automatically return `HTTP 403 Forbidden` with a standardized security violation payload.
