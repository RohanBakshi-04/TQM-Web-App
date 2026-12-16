# Certificate Management & Template Customization Guide
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / Module 4.14*

---

## 1. Overview

The Certificate Management engine manages the controlled generation, approval, issuance, and verification of institutional certificates.

## 2. Supported Certificate Types & Categories

| Template Code | Certificate Name | Category | Prerequisites Checked | Validity | Default Signatory |
|---|---|---|---|---|---|
| `TMP-RES-01` | Hostel Residency Certificate | Residency | Active Bed Allocation in Current Term | 365 Days | Chief Warden |
| `TMP-BON-01` | Hostel Bonafide Certificate | Bonafide | Enrolled Student Record | 180 Days | Senior Warden |
| `TMP-NOD-01` | Hostel No-Dues & Clearance Certificate | No_Dues | 0 Unpaid Fines, Room Surrender, Asset Return | Permanent (0) | Estate Administrator |
| `TMP-FEE-01` | Hostel Fee Payment Certificate | Fee_Payment | Valid Payment Receipt Record | 365 Days | Estate Administrator |
| `TMP-SPT-01` | Sports Participation Certificate | Sports_Participation | Athletic Roster / Tournament Match Entry | Permanent (0) | Director of Sports |
| `TMP-CON-01` | Student Conduct & Character Certificate | Conduct | Zero Active Disciplinary Sanctions | 365 Days | Senior Warden |
| `TMP-EMP-01` | Employee Service & Experience Certificate | Service | Active Employee Profile | Permanent (0) | Chief Warden |

---

## 3. Dynamic Template Placeholders

When designing or updating certificate templates (`body_template`), administrators can include the following standard placeholders:

- `{{recipient_name}}`: Full name of student, employee, or official.
- `{{owner_id}}`: Institutional ID of the recipient.
- `{{issue_date}}`: Date of certificate issuance (YYYY-MM-DD).
- `{{hostel_name}}`: Assigned hostel block (e.g. *Boys Hostel Block A*).
- `{{room_number}}`: Assigned room number (e.g. *101*).
- `{{amount_rupees}}`: Formatted fee remittance amount in Rupees.
- `{{receipt_number}}`: Transaction payment reference number.
- `{{sport_type}}`: Sport or athletic discipline (e.g. *Badminton*, *Cricket*).
- `{{team_name}}`: Registered intramural or tournament team.
- `{{designation}}`: Official staff appointment title.

---

## 4. Signatory Credentials & Delegation

Every certificate must be linked to an active signatory in `certificate_signatories`.
- **Digital Fingerprint**: SHA-256 cryptographic hash of signatory name, credential code, and appointment authority.
- **Validity Period**: Bounded by `valid_from` and `valid_until`. Expired signatories cannot be attached to newly issued certificates.
- **Permitted Categories**: Signatories may be restricted to specific categories (e.g. `SIG-SPORTS-01` is restricted to `Sports_Participation,Event_Participation`).

---

## 5. Revocation Protocol

Issued certificates may be formally revoked in the event of administrative error, fraud, or subsequent disciplinary infraction:
1. Administrator executes `PUT /api/v1/certificates/{id}/revoke`.
2. Must supply mandatory `revocation_reason` (min 5 characters).
3. Status changes permanently to `Revoked`.
4. Subsequent public QR verification requests immediately return `status="Revoked"` and `authenticity_verified=false`, displaying the revocation justification to external verifying parties.
