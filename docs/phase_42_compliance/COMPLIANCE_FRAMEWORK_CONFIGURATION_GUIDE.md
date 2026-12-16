# COMPLIANCE FRAMEWORK CONFIGURATION GUIDE

**Module Code:** M4.27  
**Audience:** Compliance Administrators, Legal Officers, Institutional Management  

---

## 1. PURPOSE & PRINCIPLES

Institutions operate in diverse legal and regulatory environments. A residential university campus may be subject to national statutory standards (e.g., University Grants Commission regulations, Fire Safety codes), state municipal health laws, and internal institutional policies.

The **Compliance Framework Configuration Engine** allows institutions to establish and customize regulatory bodies, frameworks, and categories without hardcoding legal assumptions into the codebase.

---

## 2. CONFIGURING A REGULATORY FRAMEWORK

### 2.1 Framework Attributes
Each framework record in `compliance_frameworks` contains:
- `framework_code`: Unique uppercase code (e.g., `FW-UGC`, `FW-NBC-FIRE`, `FW-FSSAI`).
- `framework_name`: Full descriptive title.
- `issuing_authority`: Body governing the standard (e.g., Ministry, Board, Municipality).
- `jurisdiction`: `National`, `State`, `Municipal`, or `Institutional`.
- `scope`: `Institution_Wide`, `Hostel`, `Department`, or `Facility`.
- `is_mandatory`: Integer boolean (`1` for statutory legal requirements, `0` for voluntary excellence standards).
- `status`: `Draft`, `Active`, `Under_Review`, `Superseded`, `Archived`.

### 2.2 API Endpoint
```http
POST /api/v1/compliance/frameworks
Content-Type: application/json
Authorization: Bearer <token>

{
  "framework_code": "FW-UGC-2026",
  "framework_name": "UGC Higher Education Student Accommodation Directives",
  "issuing_authority": "University Grants Commission",
  "jurisdiction": "National",
  "scope": "Institution_Wide",
  "is_mandatory": 1,
  "description": "Statutory minimum specifications for hostel facilities, safety, and welfare."
}
```

---

## 3. SEEDED DEFAULT FRAMEWORKS

1. **`FW-UGC`**: University Grants & Statutory Educational Regulations (National)
2. **`FW-NBC-FIRE`**: National Building Code & Fire Life Safety Standards (Municipal/State)
3. **`FW-FSSAI`**: Food Safety and Standards Regulations (National)
4. **`FW-DPDP`**: Digital Personal Data Protection Governance Framework (National)
5. **`FW-OHS`**: Occupational Safety, Health & Working Environment (National)

---

## 4. THE 17 COMPLIANCE CATEGORIES

The system pre-configures 17 standard organizational categories (`compliance_categories`):

| Code | Category Name | Primary Responsible Department |
|:---|:---|:---|
| `CAT-GOV` | Institutional Governance | Executive Administration |
| `CAT-ADM` | Student Admission and Records | Admission and Accommodation |
| `CAT-ACC` | Accommodation and Infrastructure | Hostel Administration |
| `CAT-FIRE` | Fire and Life Safety | Security & Estate Maintenance |
| `CAT-SEC` | Security and Visitor Management | Campus Security |
| `CAT-WEL` | Student Welfare | Hostel Administration & Student Affairs |
| `CAT-RAG` | Anti-Ragging and Grievance Handling | Audit and Compliance |
| `CAT-HLTH`| Healthcare and Sanitation | Healthcare Center |
| `CAT-MESS`| Food and Mess Operations | Mess & Dining Management |
| `CAT-HR`  | Employee and HR Administration | Human Resources |
| `CAT-FIN` | Financial Management | Finance and Accounts |
| `CAT-PROC`| Procurement and Vendor Management | Procurement |
| `CAT-ENV` | Environmental and Utility Management | Maintenance & Estate |
| `CAT-DPP` | Data Protection and Privacy | Information Technology |
| `CAT-CYBER`| IT and Cybersecurity | Information Technology |
| `CAT-DOC` | Document Retention | Executive Administration |
| `CAT-EMERG`| Emergency Preparedness | Campus Security |
