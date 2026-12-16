# Hostel Management System (HMS) Enterprise Edition
## Data Classification Standards & Masking Rules Guide
### Document Reference: `DATA_CLASSIFICATION_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. 4-Tier Data Classification Taxonomy

HMS Enterprise enforces a standard 4-tier data sensitivity classification model:

| Classification Tier | Sensitivity Level | Definition & Criteria | Example Entity Attributes |
| :--- | :--- | :--- | :--- |
| **Public** | Low | Information intended or approved for public dissemination | Hostel directory names, hostel rules, public notices, published fee structures |
| **Internal** | Moderate | Operational information accessible across all authenticated hostel staff | Room numbers, bed status, maintenance categories, inventory stock levels |
| **Confidential** | High | Personally Identifiable Information (PII) or sensitive operational data | Student phone numbers, email addresses, payment transaction IDs, security logs |
| **Highly Restricted**| Critical | Special category data requiring utmost restriction and strict audit trails | Medical diagnoses, disciplinary committee notes, biometric logs, private credentials |

---

## 2. Field-Level Masking Rules

The `data_classification_catalog` table links each classified entity attribute to an active enforcement rule:

| Masking Rule Code | Description | Transformation Example | Target Roles |
| :--- | :--- | :--- | :--- |
| `NONE` | No masking applied | `Aarav Sharma` -> `Aarav Sharma` | All authorized roles |
| `PARTIAL_PHONE` | Redacts middle digits | `+91 98765 43210` -> `+91 ******210` | Non-admin staff |
| `PARTIAL_EMAIL` | Redacts username part | `resident@domain.edu` -> `r***@domain.edu` | Non-admin staff |
| `REDACT_FULL` | Fully obfuscates text | `Flat 402, Green Avenue` -> `******` | General auditors |
| `HASH` | Cryptographic pseudonym | `26HMS001` -> `a3f89e...` | Research / Analytics |

---

## 3. Configuring Classifications via API

Administrators can inspect or update field-level classification rules:

```http
POST /api/v1/governance/classifications
Content-Type: application/json

{
  "entity_type": "students",
  "field_name": "emergency_contact_phone",
  "classification_tier": "Confidential",
  "data_category": "PII",
  "masking_rule": "PARTIAL_PHONE",
  "is_encrypted_at_rest": true,
  "owner_department": "STUDENT_AFFAIRS",
  "description": "Parent or guardian emergency contact mobile"
}
```
