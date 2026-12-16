# COMPLIANCE REGISTER GUIDE

**Module Code:** M4.27  
**Audience:** Compliance Officers, Department Heads, Wardens, Internal Auditors  

---

## 1. PURPOSE & ARCHITECTURE

The **Centralized Compliance Register (`compliance_requirements`)** serves as the authoritative single source of truth for all statutory, regulatory, and policy obligations across the institution.

Each obligation registered in the system establishes:
- Exact authority and clause reference.
- Explicit department and individual compliance owner accountability.
- Objective applicability status and mandatory justification.
- Current evaluation state and risk classification.
- Documented evidence requirements and renewal frequency.

---

## 2. COMPLIANCE REQUIREMENT LIFECYCLE

```mermaid
stateDiagram-v2
    [*] --> Not_Assessed
    Not_Assessed --> Applicable: Scope Assessment
    Not_Assessed --> Not_Applicable: Mandatory Justification Provided
    Applicable --> In_Progress: Action Initiated
    In_Progress --> Evidence_Pending: Evidence Required
    Evidence_Pending --> Under_Review: Evidence Submitted
    Under_Review --> Compliant: Evidence Verified & Approved
    Under_Review --> Partially_Compliant: Minor Findings
    Under_Review --> Non_Compliant: Statutory Gap / Breach
    Non_Compliant --> In_Progress: CAPA Remediation Initiated
    Compliant --> Under_Review: Periodic Review Triggered
```

---

## 3. APPLICABILITY & NOT APPLICABLE JUSTIFICATIONS

Institutions must not casually declare statutory obligations as "Not Applicable". 

### 3.1 Strict System Rule
The system strictly enforces at both the database and service layer that if a requirement is marked `applicability_status = 'Not_Applicable'`, a non-empty `not_applicable_justification` **MUST** be supplied.
Attempting to mark a requirement Not Applicable without justification raises an immediate `HTTP 400 Bad Request` / `ValueError`.

### 3.2 Legitimate Examples of Justifications:
- *"Facility does not possess an on-campus swimming pool; testing guidelines are not applicable."*
- *"Campus operates under municipal water line; on-site deep bore-well groundwater extraction permits not applicable."*

---

## 4. REGISTER ATTRIBUTES

| Attribute | Description | Example Values |
|:---|:---|:---|
| `requirement_code` | Unique obligation code | `COMP-FIRE-001`, `COMP-FOOD-002` |
| `framework_id` | Foreign key to compliance_frameworks | `1` (`FW-UGC`), `2` (`FW-NBC-FIRE`) |
| `category_id` | Foreign key to compliance_categories | `4` (`CAT-FIRE`), `9` (`CAT-MESS`) |
| `title` | Clear title of obligation | Annual Fire NOC & Inspection |
| `description` | Comprehensive description of requirements | Maintain valid NOC with bi-annual drill |
| `authority_source_reference` | Statutory citation | National Building Code Part 4 |
| `responsible_department_id` | Accountable department | Department 5 (`Audit and Compliance`) |
| `compliance_owner_id` | Accountable officer | User 1 (`superadmin`) |
| `current_status` | Status in lifecycle | `Compliant`, `Under_Review`, `Evidence_Pending` |
| `risk_level` | Severity ranking | `Low`, `Medium`, `High`, `Critical` |
| `review_frequency_months` | Review interval | `1`, `6`, `12`, `24` |
| `due_date` | Next required review date | `2026-12-31` |
| `evidence_requirements_summary` | Summary of artifacts required | Fire NOC, Inspection Report, Drill Log |

---

## 5. API OPERATIONS

- **List Requirements:** `GET /api/v1/compliance/requirements?status=Compliant&risk_level=High`
- **Get Requirement:** `GET /api/v1/compliance/requirements/{id}`
- **Create Requirement:** `POST /api/v1/compliance/requirements`
- **Update Requirement:** `PUT /api/v1/compliance/requirements/{id}`
