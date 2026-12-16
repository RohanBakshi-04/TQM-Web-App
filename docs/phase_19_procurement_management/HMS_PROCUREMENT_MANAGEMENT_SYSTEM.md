# HMS Enterprise Edition — Procurement, Vendor & Purchase Order Management System (Phase 19)

## 1. Executive Summary
The **Procurement, Vendor & Purchase Order Management Module (Module 4.4)** transforms the Hostel Management System (HMS) Enterprise Edition v2.4.0 into a unified, institutional-grade procurement platform. It governs the complete purchasing lifecycle from demand identification, vendor onboarding, and competitive bidding through multi-level approval hierarchies, purchase order generation, goods receipt, rigorous quality inspection, three-way matching, purchase returns, and supplier performance scoring.

Built to comply with strict institutional financial controls, public procurement standards, and Indian GST statutory frameworks, Module 4.4 enforces separation of duties (maker-checker controls), prevents duplicate vendor fraud, ensures budget commitment reservations before PO release, and synchronizes seamlessly with Prompt 14 (General Ledger double-entry accounting) and Prompt 15 (Budgeting & Expense Management).

---

## 2. Architectural Pillars

```
                                      [ Centralized Vendor Master ]
                                       (PAN, GSTIN, Bank, Docs, KYC)
                                                     │
                                                     ▼
┌───────────────────────┐            ┌──────────────────────────────┐
│ Purchase Requisition  │ ─────────> │  Multi-Tier Approval Engine  │
│ (Department Demand)   │            │   (Dept -> Proc -> Finance)  │
└───────────────────────┘            └──────────────┬───────────────┘
                                                    │
                                                    ▼
┌───────────────────────┐            ┌──────────────────────────────┐
│ Vendor Quotations &   │ <───────── │ Request for Quotation (RFQ)  │
│ Evaluation Workspace  │            │     (Competitive Bidding)    │
└──────────┬────────────┘            └──────────────────────────────┘
           │
           ▼
┌───────────────────────────────────────────────────────────────────┐
│              Purchase Order (PO) Management & Amendments          │
│               - Institutional Budget Commitment Hold              │
│               - Milestone Terms, SLA, Delivery Tracking           │
└──────────────────────────────────┬────────────────────────────────┘
                                   │
                                   ▼
┌───────────────────────────────────────────────────────────────────┐
│        Goods Receipt Note (GRN) & Quality Inspection (QI)         │
│         - Physical Challan Verification & Batch Tagging           │
│         - Strict Stock Update ONLY for Accepted Goods             │
│         - Quarantine / Rejection Routing                          │
└──────────────────┬───────────────────────────────┬────────────────┘
                   │                               │
                   ▼                               ▼
┌──────────────────────────────────┐ ┌──────────────────────────────┐
│ 3-Way Match & Supplier Invoice   │ │ Purchase Returns & Claims    │
│  - PO vs GRN vs Vendor Invoice   │ │  - Credit Note Settlement    │
│  - Prompt 14 GL Journal Entries  │ │  - Stock Reduction Outward   │
└──────────────────────────────────┘ └──────────────────────────────┘
```

1. **Centralized Vendor Master & KYC Verification**:
   - Single source of truth for all campus and institutional suppliers (`suppliers` table safely extended).
   - Validation against duplicate Indian Income Tax PAN numbers (`[A-Z]{5}[0-9]{4}[A-Z]{1}`) and GSTIN records (`[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}`).
   - Maker-checker verification with encrypted document audit trail (`vendor_documents` and `vendor_verification_logs`).
2. **Multi-Stage Purchase Requisition Lifecycle**:
   - Requisition creation with category tagging, urgency indicators, and line-item specifications.
   - Maker-checker constraint: requesting users cannot review or approve their own requisitions.
   - Sequential approval gates: `Department_Review` -> `Procurement_Review` -> `Finance_Review`.
3. **RFQ Bidding & Quotation Comparison Matrix**:
   - Invitation of pre-qualified vendors for competitive bidding.
   - Side-by-side quotation comparison calculating unit cost, landed cost, discount, and warranty.
   - Transparent evaluation matrix recording technical score, commercial score, and award recommendation.
4. **Budget-Committed Purchase Orders**:
   - PO creation automatically reserves funds in `institutional_budgets.committed_paise`.
   - Formal amendment workflow maintaining revision increments (`revision_number`) and reason logs.
5. **Quality Inspection & Selective Stock Inwarding**:
   - Physical delivery recorded in Goods Receipt Notes (GRN).
   - Independent quality inspection categorizing defects and item disposition.
   - **Critical Invariant**: Stock is credited to `inventory_items` and logged in `inventory_transactions` **strictly for accepted quantities**. Rejected units are routed to quarantine.
6. **Automated 3-Way Matching & Accounting**:
   - Verification across PO authorized amount, GRN accepted quantity, and Vendor Invoice billed amount.
   - Tolerance thresholds (maximum 2% price variance).
   - Automatic generation of Prompt 14 double-entry journal vouchers crediting Accounts Payable (`2010`) and debiting Expense/Inventory (`5020` / `1050`).
7. **Purchase Returns & Credit Note Settlement**:
   - Formal return authorization for defective or non-compliant goods.
   - Stock reduction in inventory ledger.
   - Settlement against vendor credit notes or deduction from pending invoice balances.
8. **Vendor Performance Evaluation**:
   - Periodic reviews scoring timeliness (35%), quality (35%), quantity accuracy (15%), and pricing compliance (15%).
   - Dynamic recalculation of vendor star rating (1.0 to 5.0 scale).

---

## 3. Financial Integrity & Precision Standards
- **Currency Arithmetic**: 100% integer paise arithmetic ($1.00\text{ INR} = 100\text{ paise}$). Zero floating-point rounding errors in budget commitments, PO line items, taxes, or credit notes.
- **Audit Logging**: Every transition (vendor verification, PR approval, PO amendment, quality rejection, return settlement) records the acting `user_id`, timestamp, and rationale.
- **Cohort Preservation**: Zero disruption to the active 250 resident cohort (`2410301057` + `26HMS002`–`26HMS250`), 250 occupied beds, 71 available beds, and 166 rooms.
