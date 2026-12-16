# Privacy API, Database & RBAC Technical Documentation
## Hostel Management System (HMS) — Module 4.33

---

### 1. REST API Endpoint Reference

All privacy and personal data endpoints reside under prefix `/api/v1/privacy`:

| Method | Endpoint | Authorized Roles | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/dashboard` | 1, 2, 3, 12, 22, 44 | Executive privacy governance metrics. |
| `GET` | `/inventory` | 1, 2, 3, 12, 22, 44 | List all personal data inventory categories. |
| `POST` | `/inventory` | 1, 2, 44 | Register a new personal data inventory category. |
| `GET` | `/purposes` | Authenticated | List documented processing purposes. |
| `POST` | `/purposes` | 1, 2, 44 | Register a new processing purpose. |
| `GET` | `/consents` | Authenticated | List consents (filtered by user for non-admins). |
| `GET` | `/consents/me` | Authenticated | Get current user's active/withdrawn consents. |
| `POST` | `/consents` | Authenticated | Record an explicit processing consent. |
| `POST` | `/consents/{code}/withdraw` | Authenticated | Withdraw an active consent with reason. |
| `GET` | `/consents/{id}/history` | Authenticated | View consent modification audit trail. |
| `GET` | `/notices/active` | Public / All | Get current active institutional privacy notice. |
| `GET` | `/notices` | 1, 2, 3, 12, 22, 44 | List all privacy notice versions. |
| `POST` | `/notices` | 1, 2, 44 | Publish a new privacy notice (supersedes old). |
| `POST` | `/notices/{id}/acknowledge`| Authenticated | Record user acknowledgment of notice. |
| `POST` | `/requests` | Authenticated | Submit DSR (Access, Correction, Portability, Erasure). |
| `GET` | `/requests` | 1, 2, 22, 44 | Admin/Officer view of all privacy requests. |
| `GET` | `/requests/me` | Authenticated | Resident view of their submitted DSRs. |
| `GET` | `/requests/{code}` | Requester / Admin | View specific DSR status and decision. |
| `POST` | `/requests/{code}/review` | 1, 2, 22, 44 | Issue decision (evaluates legal holds for erasure). |
| `POST` | `/requests/{code}/fulfill`| 1, 2, 22, 44 | Fulfill request with evidence reference. |
| `POST` | `/corrections` | Authenticated | Submit personal data correction request. |
| `POST` | `/corrections/{code}/review`| 1, 2, 22, 44 | Review & apply data correction with audit diff. |
| `GET` | `/incidents` | 1, 2, 22, 44 | List recorded privacy incidents. |
| `POST` | `/incidents` | 1, 2, 3, 20, 22, 44 | Report a potential privacy incident. |
| `PUT` | `/incidents/{code}` | 1, 2, 22, 44 | Update containment & investigation status. |
| `POST` | `/exports/request` | 1, 2, 6, 10, 44 | Request bulk personal data export. |
| `POST` | `/exports/{code}/review` | 1, 2, 44 | Approve or reject export authorization. |
| `GET` | `/export-data/me` | Authenticated | Generate portable JSON bundle of personal data. |

---

### 2. RBAC Permissions Matrix

Seeded in migration 078:
- `privacy.inventory.view`: Roles 1, 2, 3, 12, 22, 44
- `privacy.consent.manage`: Roles 1, 2, 5, 11, 44
- `privacy.request.manage`: Roles 1, 2, 3, 12, 22, 44
- `privacy.request.submit`: Roles 1, 2, 5, 11, 44
- `privacy.correction.manage`: Roles 1, 2, 22, 44
- `privacy.incident.manage`: Roles 1, 2, 22, 44
- `privacy.export.authorize`: Roles 1, 2, 44
- `privacy.dashboard.view`: Roles 1, 2, 3, 12, 22, 44
