# HMS Infrastructure & Facility Management RBAC Matrix
**Document ID:** HMS-PHASE08-DOC-08  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Permission Matrix

| Role | View Hierarchy | Block Facility | Conduct Inspection | Manage Amenities | Configure Room/Bed | Analytics & Reports |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Super Admin** | Full | Yes | Yes | Yes | Yes | Full (JSON/CSV) |
| **Hostel Warden** | Assigned Hostel | Yes | Yes | Yes | Yes | Hostel Scope |
| **Allotment Officer** | Full | Yes | View Only | View Only | Yes | Full (JSON/CSV) |
| **Estate/Facility Mgr**| Full | Yes | Yes | Yes | Yes | Full (JSON/CSV) |
| **Maintenance Staff** | Assigned Tasks | View Only | Yes | Update Condition | Status Update | View Only |
| **Student Resident** | Personal Room | No | No | View Room Assets | No | No |
| **Parent / Guardian** | Ward's Room | No | No | No | No | No |

---

## 2. Poka-Yoke & Guard Rail Enforcement
- **Student Isolation:** Students cannot modify or access infrastructure configuration, blocking actions, or uninspected defect logs.
- **Warden Scope:** Wardens can inspect, report, and manage blocks within their operational authority.
- **Capacity Override Prevention:** No role—including Super Admin—can violate the Poka-Yoke rule of reducing a room's capacity below its current active occupants without first formally reallocating or checking out residents.
