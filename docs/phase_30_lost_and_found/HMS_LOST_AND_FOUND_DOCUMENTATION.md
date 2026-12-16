# Module 4.15: Lost & Found, Student Belongings & Personal Property Management Documentation
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 30 / 60-Prompt Roadmap*
*Course Reference: BBAT104 - Fundamentals of Total Quality Management (TQM)*
*Quality Objective: Q05 - Zero-Defect Chain of Custody, Dispute Prevention & Secure Handover Accountability*

---

## 1. Executive Overview

The **Lost & Found, Student Belongings & Personal Property Management Module** (Module 4.15 / Phase 30) establishes a transparent, accountable, and secure framework for managing lost, found, claimed, and recovered personal belongings within the hostel and campus ecosystem.

In accordance with institutional property ethics, privacy mandates, and TQM principles, the module ensures:
- Personal property is strictly segregated from institutional inventory and fixed assets.
- Complete chain-of-custody tracking across staff transitions and secure locker assignments.
- Anti-fraud privacy masking preventing opportunistic claimants from viewing confidential identifying features.
- Multi-claimant dispute management freezing release until authorized investigation.
- Non-colliding QR tracking and tamper-evident digital acknowledgment receipts.
- Voluntary identification registry for student valuables (laptops, watches, bicycles).

---

## 2. Core Functional Architecture

```
                  +----------------------------------------------+
                  |  Student / Staff / Warden Self-Service Portals|
                  +----------------------+-----------------------+
                                         |
                                         v
                  +----------------------+-----------------------+
                  |    FastAPI REST Layer (/api/v1/lost-found)   |
                  +----------------------+-----------------------+
                                         |
                                         v
                  +----------------------+-----------------------+
                  |             LostFoundService                 |
                  |  - Advisory Matching Engine                  |
                  |  - Maker-Checker Claim Verification          |
                  |  - Chain-of-Custody & Locker Tracking        |
                  |  - Dispute Resolution & Security Escalation  |
                  +------------+--------------------+------------+
                               |                    |
                               v                    v
              +----------------+------+   +---------+----------------+
              | Relational Database   |   | Protected Image Storage  |
              | 11 Module Tables      |   | data/uploads/lost_found/ |
              | (477 Total System)    |   +--------------------------+
              +-----------------------+
```

---

## 3. End-to-End Operational Lifecycle

### 3.1 Lost Item Ingestion
- Resident or employee reports lost property detailing item category, description, distinguishing marks, brand, model, colour, date lost, approximate time, and specific location.
- Generates unique tracking code (`LOST-2026-XXXX`).
- System immediately triggers background advisory matching against all active found items.

### 3.2 Found Item Ingestion & Secure Custody
- Campus staff, security officers, or housekeepers register found items (`FND-2026-XXXX`).
- Categorized into Personal, Electronics, Common, Institutional, or High_Value.
- High-value items (wallets, phones, laptops, jewelry, documents) automatically trigger special handling protocols and secure safe storage.
- Storage locker reference assigned (`storage_locker_ref`).
- Generates unique QR token (`QR-FND-XXXX`).
- **Privacy Masking**: Public views for students mask distinguishing marks (`[RESTRICTED: Submit claim to verify ownership]`) to prevent fraudulent claims.

### 3.3 Advisory Matching Engine
- Multi-criteria heuristic scoring engine evaluates:
  - Exact category match (+30 pts)
  - Color similarity (+20 pts)
  - Brand and model alignment (+20 pts)
  - Date proximity within $\pm 7$ days (+15 pts)
  - Location/hostel proximity (+15 pts)
- Yields a confidence rating (`Low`, `Medium`, `High`, `Exact`).
- Staff reviews suggestions to confirm or reject without automating ownership release.

### 3.4 Claim Submission & Maker-Checker Verification
- Potential owners submit claims detailing private distinguishing marks (e.g. phone lock screen wallpaper, specific internal scratches, wallet contents).
- **Maker-Checker SoD**: Finding or reporting users cannot verify or approve their own claims ($u_{\text{claimant}} \neq u_{\text{verifier}}$).
- Verification requires authorized staff to cross-examine private details and proof of purchase.

### 3.5 Disputed Ownership & Controlled Freezing
- When competing claims are filed on a single item, status transitions to `Disputed`.
- Handover is frozen until an investigating officer evaluates retail invoices, box serial numbers, or security footage, recording an official resolution decision.

### 3.6 Item Handover & Return Receipts
- Handover recorded with verified photo ID (Student ID, Aadhaar, Passport).
- System computes a SHA-256 digital acknowledgment hash and issues an official handover receipt (`RCP-LF-2026-XXXX`).
- Item status transitions to `Returned`, and any linked lost report transitions to `Recovered`.

### 3.7 Unclaimed Property Governance
- Items remaining unclaimed past category holding limits (30–180 days) enter the Unclaimed Property Review workflow.
- Recommendations (`Auction`, `Donate_To_Charity`, `Institutional_Repurpose`, `Recycle_Purge`, `Extend_Holding`) require independent administrative approval.

---

## 4. Student Belongings Voluntary Identification Registry

Students may voluntarily register personal valuables (`BEL-XXXX-XXXX`) including serial numbers, brands, and photos:
- Acts as a pre-verified ownership proof should the item ever be misplaced.
- Strictly student-controlled and non-mandatory.
- Never classified as institutional fixed assets or inventory.
