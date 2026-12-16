# Phase 13: Scholarship, Financial Aid, Fee Concession, Waiver & Refund Management Module

## Executive Summary

The **Scholarship, Financial Aid, Fee Concession, Waiver, and Refund Management Module** (Module 3.6 / Phase 13) provides an enterprise-grade, fully audited financial assistance and adjustment backbone for the **Hostel Management System (HMS) Enterprise Edition v2.4.0**.

Designed in strict compliance with the HMS Architectural Manual, this module establishes institutional control over scholarship schemes, dynamic rule evaluation, multi-tier Maker-Checker approvals, dual-mode award disbursements, fee concessions, and payment gateway refund processing.

---

## 1. Core Architectural Pillars

### 1.1 Funding Sources & Budget Enforcement
- **Normalized Capital Tracking**: All financial figures are denominated in integer **paise** (1 INR = 100 paise) to prevent floating-point rounding drifts.
- **Multi-Source Support**: Sources are classified into `Institutional`, `Government`, `Endowment`, and `External_Donor`.
- **Atomic Budget Deduction**: Upon formal award generation, the funding source's `total_disbursed_paise` counter is atomically updated within an ACID SQLite transaction, preventing over-commitment.

### 1.2 Scholarship Programmes & Lifecycle Management
- **Programme Classification**: Categorized into `Merit`, `Need_Based`, `Sports`, `Special_Category`, and `Research_Fellowship`.
- **Lifecycle States**:
  - `Draft`: Initial scheme formulation.
  - `Published`: Scheme visible to students; applications open.
  - `Active`: Applications closed; verification and awards active.
  - `Closed`: Completed academic cycle; historical preservation.
- **Dynamic Rules Engine**: JSON-encoded eligibility matrices defining minimum CGPA, minimum attendance percentage, maximum annual family income, eligible courses, and gender criteria.

### 1.3 Application & Document Verification
- **Self-Service Submissions**: Authenticated students apply directly through the student portal with automated academic/attendance data retrieval.
- **Duplicate Prevention**: Rejects duplicate active applications (`Submitted`, `Under_Review`, `Approved`) for the same student and programme within an academic year.
- **Document Integrity**: Tracked under `scholarship_application_documents` with cryptographic SHA-256 hash validation, MIME type enforcement, and granular verification statuses (`Submitted`, `Verified`, `Rejected`, `Resubmission_Required`).

### 1.4 Dual-Method Award Disbursement
1. **Method A — Direct Fee Adjustment**:
   - Automatically credited against the student's open unpaid or partially paid invoices.
   - Updates `invoices.discount_amount_paise`, reduces outstanding balance, and updates status (`Paid` or `Partially_Paid`).
   - Appends an audit record to `fee_adjustments`.
2. **Method B — Direct Student Payout**:
   - Disburses funds directly to the student's verified bank account via NEFT/RTGS/IMPS.
   - Records bank transaction UTR, payout date, and disbursement batch reference.

### 1.5 Academic Progression & Scholarship Renewal
- Validates student academic progression to the subsequent academic year and semester.
- Enforces minimum CGPA and attendance criteria prior to renewal.
- Creates an independent, fully traceable new award reference (`HMS-SCH-AWD-YYYYMM-XXXXXX`) while preserving historical award linkages.

### 1.6 Fee Concession & Waiver Engine
- Institutional policies for staff wards, sibling discounts, sports excellence, and economic hardship.
- Maker-Checker approval workflow with real-time outstanding invoice balance validation.
- Automatic invoice recalculation and discount posting.

### 1.7 Dynamic Refund Calculation & Gateway Integration
- Dynamic calculation engine factoring in institutional retention policies, elapsed days, non-refundable fee heads, and prior refunds.
- Full integration with Phase 12 `PaymentAdapterFactory` (`MockSandboxAdapter`, `RazorpayAdapter`, `CashfreeAdapter`) and offline bank transfer mode.
- Audit logging into `refund_transactions` and synchronization with legacy `refunds` table.

---

## 2. Entity Relationship Overview

```
funding_sources (1) ──────────< scholarship_programmes (N)
                                      │
                                      ▼ (1)
                           scholarship_applications (N)
                                 │            │
                                 ▼ (1)        ▼ (1)
            scholarship_application_docs (N) scholarship_awards (1)
                                                      │
                                                      ├────< scholarship_disbursements (N)
                                                      └────< scholarship_renewals (N)

concession_policies (1) ───────< concession_requests (N) ───────> invoices (1)

refund_policies (1) ───────────< refund_requests (N) ───────────> payments (1)
                                      │
                                      ▼ (1)
                              refund_transactions (1)
```

---

## 3. Security, Auditing & Access Control

- **Role-Based Access Control (RBAC)**:
  - `Superadmin` / `Admin`: Full scheme formulation, policy definition, and disbursement authorization.
  - `Accountant` / `Finance Officer`: Financial review, award processing, fee adjustment, and refund execution.
  - `Warden`: Document verification and student recommendation.
  - `Student`: Self-service portal access restricted to personal applications, awards, concessions, and refunds.
- **Maker-Checker Segregation**:
  - A reviewer/approver cannot be the applicant student or requester.
  - Decisions are immutable and cryptographically audited with timestamped user IDs.
