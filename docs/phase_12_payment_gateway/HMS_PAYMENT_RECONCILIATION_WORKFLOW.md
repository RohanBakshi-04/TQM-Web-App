# HMS Enterprise Edition — Payment Reconciliation Workflow Manual

## 1. Executive Summary
This document specifies the payment reconciliation engine implemented in **Phase 12 of the HMS Enterprise Edition v2.4.0 roadmap**. It provides automated cross-checking between internal HMS ledger records and external gateway settlement/transaction reports.

---

## 2. Reconciliation Engine Workflow
1. **Batch Execution (`POST /api/v1/payments/reconciliation/run`):**
   - Financial administrators specify a gateway provider and date range (`start_date` to `end_date`).
   - The engine generates a unique batch reference `HMS-REC-YYYYMM-XXXXXX` and queries all HMS payments and gateway statements in that range.
2. **Discrepancy Categorization:**
   Each record in `reconciliation_records` is classified into one of the following statuses:
   - `Matched`: Transaction ID, amount, and payment status agree completely between HMS and gateway.
   - `Amount_Mismatch`: Gateway captured an amount differing from the internal ledger.
   - `Status_Mismatch`: Gateway reports success but HMS marked failed, or vice versa.
   - `Unmatched`: Transaction present in gateway feed but completely absent in HMS records.
   - `Pending_Investigation`: Transaction completed in HMS but gateway UTR / transaction ID is unpopulated.
   - `Resolved`: Discrepancy manually investigated and confirmed by financial officers.
3. **Controlled Resolution Workflow:**
   Financial officers and accountants can mark a discrepancy as `Resolved` via `POST /api/v1/payments/reconciliation/records/{id}/resolve` with mandatory justification notes without silently overwriting ledger history.
