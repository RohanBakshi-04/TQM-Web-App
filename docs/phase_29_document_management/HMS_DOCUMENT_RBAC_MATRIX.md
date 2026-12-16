# RBAC & Permissions Matrix: Document & Certificate Management
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / Module 4.14*

---

## 1. Permissions Taxonomy

| Permission Code | Description | Module | Roles Assigned |
|---|---|---|---|
| `documents.view` | View documents & metadata | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5), Parent (11) |
| `documents.upload` | Upload & register new documents | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Student (5) |
| `documents.download` | Download authenticated file stream | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5), Parent (11) |
| `documents.version_manage` | Register new document versions | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.verify` | Perform document verification reviews | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `documents.reject` | Reject invalid documents with reasons | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `documents.request_correction` | Request document corrections | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `documents.approve` | Approve document multi-level steps | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `documents.delete` | Delete unverified draft documents | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.share` | Manage access grants and sharing | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.archive` | Move documents to archival storage | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.retention_manage` | Configure retention policies | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.disposal_request` | Request authorized document disposal | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.disposal_approve` | Approve and execute document purge | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.categories_manage` | Configure category taxonomies | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `documents.reports_view` | View operational document reports | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `documents.dashboard_view` | View executive document dashboard | Documents | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `certificates.view` | View issued certificates | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5), Parent (11) |
| `certificates.request` | Request certificate issuance | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5) |
| `certificates.approve` | Approve certificate issuance requests | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `certificates.generate` | Generate and issue certificates | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `certificates.download` | Download certificate PDF files | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5) |
| `certificates.revoke` | Revoke certificates with cause | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `certificates.verify_public` | Public QR code verification | Certificates | Public (All / No Auth Required) |
| `certificates.templates_view` | View certificate templates | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `certificates.templates_manage`| Edit/create certificate templates | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `certificates.signatories_manage`| Manage authorized signatories | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `certificates.reports_view` | View certificate reports | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `certificates.dashboard_view` | View certificate operational dashboard | Certificates | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `portal.student.documents.upload`| Upload personal documents | Student Portal | Student (5) |
| `portal.student.documents.view` | View own documents & status | Student Portal | Student (5) |
| `portal.student.certificates.request`| Request certificate via self-service| Student Portal | Student (5) |
| `portal.student.certificates.download`| Download issued certificate | Student Portal | Student (5) |

---

## 2. Maker-Checker Segregation of Duties (SoD)

For sensitive categories (`Confidential`, `Restricted`), the system strictly validates:
$$\text{CreatedBy}(\text{doc}) \neq \text{ActionBy}(\text{approval})$$
If the creator attempts to approve their own document submission or disposal request, the server returns `HTTP 403 Forbidden` with an explicit SoD violation notice.
