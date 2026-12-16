# Vendor Payment & 3-Way Matching Management Guide
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### 1. Vendor Invoice Processing & 3-Way Matching
The **3-Way Matching Engine** verifies vendor claims before liability approval:
1. **Purchase Order (PO)**: Authorized order specifying agreed pricing, quantity, and budget commitment.
2. **Goods Receipt Note (GRN) / Stock-In**: Physical verification of delivered commodities logged in `inventory_transactions`.
3. **Vendor Invoice**: Formal payment claim submitted by external supplier (`HMS-VINV-YYYYMM-XXXXXX`).

#### Matching Verification Invariants:
- **Amount Matching**: Compares PO total against Invoice total. A configurable tolerance limit of $2.0\%$ accounts for statutory cess or freight variances. If variance exceeds $2.0\%$, the invoice is flagged with `match_status = 'Mismatch'`.
- **Quantity Matching**: Compares delivered stock quantities logged under `inventory_transactions` with PO item line limits.
- **Direct / PO-Exempt Invoices**: For direct operational charges without prior POs (e.g. utility bills), the system assigns `match_status = 'Exempt'`.

```mermaid
flowchart TD
    PO[Purchase Order] --> MatchEngine[3-Way Match Engine]
    GRN[Goods Receipt Notes / Inventory] --> MatchEngine
    VINV[Vendor Invoice] --> MatchEngine
    MatchEngine --> |Within Tolerance| Matched[Status: Matched]
    MatchEngine --> |Variance > 2%| Mismatch[Status: Mismatch Details]
    MatchEngine --> |Direct Expense| Exempt[Status: Exempt]
```

---

### 2. Double-Entry General Ledger Posting for Invoices
Upon authorized invoice approval:
- **Debit**: Operational Expense Account (e.g. `5010 Mess Food & Provision Expenses` or `5030 Facility Repairs`)
- **Credit**: `2110 Sundry Creditors & Vendor Payables`
- Vouchers are recorded with status `Posted` in `journal_entries` and link back to `vendor_invoices.journal_entry_id`.

---

### 3. Vendor Payment Request Lifecycle
1. **Request Creation (`HMS-VPMT-YYYYMM-XXXXXX`)**:
   - Accounts clerk submits payment request against approved invoice.
   - Guard condition: Requested amount cannot exceed outstanding invoice balance ($\text{Amount} \le \text{Balance}$).
2. **Maker-Checker Approval**:
   - Authorized finance manager approves payment method (`NEFT`, `RTGS`, `IMPS`, `Cheque`, `Bank_Transfer`, `Cash`).
3. **Settlement & Bank Liquidation**:
   - Bank settlement reference / UTR number entered.
   - Automated double entry posted:
     - **Debit**: `2110 Sundry Creditors & Vendor Payables`
     - **Credit**: `1020 Primary Bank Account (SBI)`
   - Invoice balance decrements:
     $$\text{Balance} \leftarrow \text{Total Amount} - \text{Paid Amount}$$
     If balance reaches $0$, status automatically transitions to `Paid`.
