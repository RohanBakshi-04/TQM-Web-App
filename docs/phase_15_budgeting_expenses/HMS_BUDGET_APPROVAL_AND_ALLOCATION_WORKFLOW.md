# Budget Approval & Reallocation Workflow Guide
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### 1. Maker-Checker Segregation of Duties
To guarantee regulatory compliance, strict Maker-Checker separation is enforced:
1. **Maker (Cost Centre Owner / Warden / Dept Head)**:
   - Formulates annual or quarterly budget proposals.
   - Submits formal reallocation or transfer requests (`HMS-REALLOC-YYYYMM-XXXXXX`).
   - Identifies financial year, category, and proposed expenditure justifications.
2. **Checker (Finance Officer / Chief Accountant / Management)**:
   - Scrutinizes justification, historical spend, and available institutional liquidity.
   - Has exclusive authority to `APPROVE`, `REJECT`, or `RETURN` (for amendment).
   - Invariant: A user cannot approve their own budget creation or reallocation request ($Maker \neq Checker$), strictly enforced at backend service level (HTTP 403 Forbidden).

---

### 2. Budget Approval State Machine
```mermaid
stateDiagram-v2
    [*] --> Draft: Cost Centre Creation
    Draft --> Submitted: Submit for Review
    Submitted --> Under_Review: Finance Audit
    Under_Review --> Approved: Authorized by Checker
    Under_Review --> Rejected: Disapproved (Reason Stored)
    Under_Review --> Draft: Returned for Revision
    Approved --> Active: Period Commences
    Active --> Closed: Period Ended / Expended
```

---

### 3. Budget Reallocations & Transfers
Inter-budget and inter-category reallocations allow financial flexibility while preventing deficit spending:
1. **Source Balance Verification**:
   - The system verifies that the source budget's remaining balance satisfies:
     $$\text{Remaining}_{\text{source}} \ge \text{Reallocation Amount}$$
   - If insufficient, an immediate HTTP 400 Bad Request error is returned.
2. **Reallocation Execution**:
   - Upon checker approval, atomic database transactions update:
     $$\text{Revised}_{\text{source}} \leftarrow \text{Revised}_{\text{source}} - \Delta$$
     $$\text{Revised}_{\text{dest}} \leftarrow \text{Revised}_{\text{dest}} + \Delta$$
   - Complete audit trail is preserved in `budget_reallocations` table with timestamps, requester, approver, and rationale.
