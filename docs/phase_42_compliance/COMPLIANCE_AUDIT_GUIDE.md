# COMPLIANCE AUDIT MANAGEMENT GUIDE

**Module Code:** M4.27  
**Audience:** Internal Auditors, External Certifiers, Quality Managers  

---

## 1. INTEGRATION WITH TQM QUALITY AUDIT ENGINE

To prevent duplicate audit engines or disconnected findings, the **Compliance Audit Subsystem** integrates directly with the **Phase 41 TQM Quality Audit Engine (`tqm_quality_audits`)**.

When an authorized administrator schedules a compliance audit, the system automatically:
1. Creates a record in `compliance_audits`.
2. Automatically generates a synchronized linked record in `tqm_quality_audits` with `audit_type = 'Process_Specific'`.
3. Maintains bi-directional trace between regulatory compliance findings and institutional quality audits.

---

## 2. AUDIT EXECUTION WORKFLOW

```mermaid
sequenceDiagram
    participant LeadAuditor as Lead Auditor
    participant CompAudit as Compliance Audit Engine
    participant ReqRegister as Compliance Register
    participant TQMNC as TQM Nonconformities (Phase 41)
    participant TaskEngine as Task Engine (Phase 38)

    LeadAuditor->>CompAudit: Schedule Compliance Audit (Title, Dates, Scope)
    CompAudit-->>LeadAuditor: Audit Scheduled (COMP-AUD-2026-001)
    
    loop For Each Applicable Requirement
        LeadAuditor->>CompAudit: Record Assessment (Requirement ID, Status, Finding)
        alt Assessed as Compliant
            CompAudit->>ReqRegister: Update Requirement to 'Compliant'
        else Assessed as Non-Compliant / Breach
            CompAudit->>ReqRegister: Update Requirement to 'Non_Compliant'
            CompAudit->>TQMNC: Auto-Create Nonconformity (Severity, Target Date)
            TQMNC->>TaskEngine: Dispatch Containment Task
        end
    end

    LeadAuditor->>CompAudit: Complete Audit (Rating, Summary Findings)
    CompAudit-->>LeadAuditor: Audit Completed & Closed
```

---

## 3. AUDIT RATINGS & ASSESSMENT OPTIONS

### 3.1 Requirement Assessment Finding Types
When assessing an individual requirement during an audit (`POST /api/v1/compliance/audits/{id}/assessments`):
- `None`: Fully compliant, no issues observed.
- `Observation`: Minor room for operational improvement; not a violation.
- `Minor_Gap`: Administrative lapse without safety or statutory compromise.
- `Major_Noncompliance`: Direct statutory deviation requiring formal CAPA.
- `Critical_Breach`: Severe life-safety, health, or legal hazard requiring immediate containment.

### 3.2 Overall Audit Compliance Ratings
Upon concluding the audit (`PUT /api/v1/compliance/audits/{id}`):
- `Satisfactory`: $\ge 90\%$ compliance, zero major or critical breaches.
- `Needs_Improvement`: $70\% - 89\%$ compliance, isolated minor gaps.
- `Unsatisfactory`: $< 70\%$ compliance or multiple major findings.
- `Critical_Gaps`: Active critical statutory breaches threatening institutional licensing.

---

## 4. API SPECIFICATIONS

- **Schedule Audit:** `POST /api/v1/compliance/audits`
- **List Audits:** `GET /api/v1/compliance/audits?status=Scheduled`
- **Get Audit & Assessments:** `GET /api/v1/compliance/audits/{id}`
- **Record Assessment:** `POST /api/v1/compliance/audits/{id}/assessments`
- **Update / Complete Audit:** `PUT /api/v1/compliance/audits/{id}`
