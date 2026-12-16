# COMPLIANCE EVIDENCE MANAGEMENT GUIDE

**Module Code:** M4.27  
**Audience:** Compliance Officers, Document Reviewers, Facility Engineers, Department Staff  

---

## 1. PURPOSE & PRINCIPLES

An obligation in the compliance register cannot be considered verified without auditable supporting evidence. The **Compliance Evidence Management Subsystem (`compliance_evidence_records`)** provides a secure repository and verification pipeline for all physical and digital artifacts.

---

## 2. SUPPORTED EVIDENCE TYPES

1. `Policy_Document`: Signed institutional policies, codes of conduct, charters.
2. `Certificate`: Official statutory certificates (e.g., Fire NOC, FSSAI Food License).
3. `Inspection_Report`: Official municipal or third-party engineering inspection reports.
4. `Audit_Report`: Financial, environmental, or electrical audit dossiers.
5. `Approval_Record`: Board resolutions, committee approvals, ministry sanctions.
6. `Training_Record`: Attendance sheets and certification logs for safety drills and anti-ragging seminars.
7. `Maintenance_Record`: Equipment calibration, fire pump servicing, elevator AMC logs.
8. `Financial_Record`: Statutory tax remittance receipts, fee regulatory filings.
9. `Safety_Record`: Water potability laboratory test certificates, hygiene swab reports.
10. `CAPA_Evidence`: Evidence of completed corrective and preventive action implementations.
11. `Photograph_Attachment`: Dated photographic evidence of physical installations or signage.
12. `Other`: Miscellaneous statutory exhibits.

---

## 3. EVIDENCE SUBMISSION & VERIFICATION WORKFLOW

```mermaid
flowchart TD
    Staff[Authorized Staff / Department User] -->|Upload Evidence| Sub[Evidence Record Created with Status: Pending]
    Sub --> Auto1[Requirement transitions to 'Under_Review']
    Sub --> Rev[Authorized Compliance Reviewer / Admin]
    Rev -->|Verify & Sign Off| Ver[Status: Verified]
    Rev -->|Reject with Notes| Rej[Status: Rejected]
    
    Ver --> CheckAll{Are all evidence items verified?}
    CheckAll -->|Yes| Comp[Requirement transitions to 'Compliant']
    CheckAll -->|No| Wait[Requirement remains 'Under_Review']
    
    Rej --> Pend[Requirement transitions to 'Evidence_Pending']
```

---

## 4. CONFIDENTIALITY & ACCESS CONTROL

### 4.1 Sensitive Evidence Flag (`is_confidential`)
Certain compliance artifacts contain highly sensitive data (e.g., legal council privilege assessments, anti-ragging inquiry testimonies, internal whistleblower reports).
- Evidence marked `is_confidential = 1` is **strictly isolated**.
- Only users with administrative privileges (`super_admin`, `hostel_admin`) can view confidential records.
- Standard queries executed by students, staff, or general inspectors automatically exclude confidential records.
- Confidential compliance evidence is never exposed via Global Search (`searchable_entity_registry`) or public verification interfaces.

---

## 5. API SPECIFICATIONS

- **List Evidence Records:** `GET /api/v1/compliance/evidence?requirement_id=1&verification_status=Verified`
- **Submit Evidence:** `POST /api/v1/compliance/evidence`
- **Review & Verify Evidence:** `PUT /api/v1/compliance/evidence/{id}/verify`
