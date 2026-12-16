# RBAC & Permissions Matrix: Lost & Found Management
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 30 / Module 4.15*

---

## 1. Permissions Taxonomy

| Permission Code | Description | Module | Roles Assigned |
|---|---|---|---|
| `lost_found.view` | View found items and public registers | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5), Parent (11) |
| `lost_found.report_lost` | Submit report for lost personal belongings | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5) |
| `lost_found.report_found` | Register found belongings in institutional custody | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.custody_manage` | Manage secure item custody and storage lockers | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.custody_transfer` | Transfer item custody between staff members | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.matches_review` | Review and action advisory heuristic matches | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.claim_submit` | Submit ownership claim with secret details | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3), Student (5) |
| `lost_found.claim_verify` | Verify proof of ownership and purchase invoices | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.claim_approve` | Formally approve or reject ownership claims | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.disputes_manage` | Investigate and resolve ownership disputes | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.handover_release` | Execute physical item release & receipt generation | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.unclaimed_manage` | Review and process unclaimed belongings | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.disposal_approve` | Authorize final disposal or auction of property | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44) |
| `lost_found.belongings_manage`| Manage registered personal belongings | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.security_escalate`| Escalate lost property to formal security incident | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.reports_view` | View operational analytics and reports | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `lost_found.dashboard_view` | View executive lost & found dashboard | Lost & Found | Super Admin (1), Hostel Admin (2), Inst Admin (44), Warden (3) |
| `portal.student.lost_found.report` | Student self-service lost reporting | Student Portal | Student (5) |
| `portal.student.lost_found.claim` | Student self-service claim submission | Student Portal | Student (5) |
| `portal.student.belongings.register`| Student voluntary personal belongings registration | Student Portal | Student (5) |
| `portal.student.belongings.view` | Student personal belongings directory view | Student Portal | Student (5) |

---

## 2. Maker-Checker Segregation of Duties (SoD)

1. **Claim Verification**:
   $$\text{Claimant}(\text{claim}) \neq \text{Verifier}(\text{approval})$$
   Claimants cannot verify or approve their own claims.
2. **Unclaimed Property Disposal**:
   $$\text{Reviewer}(\text{recommendation}) \neq \text{Approver}(\text{disposal})$$
   Reviewers cannot self-approve the disposal or auction of unclaimed property.
