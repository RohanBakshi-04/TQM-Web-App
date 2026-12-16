# HMS Enterprise Edition — Purchase Return & Vendor Claims Guide

## 1. Overview
The Purchase Return and Vendor Claims subsystem manages the reversal, debit note generation, and credit note settlement for goods that fail quality inspection, are delivered damaged, or violate purchase specifications.

---

## 2. Return Authorization & Settlement Workflow

```
[ Rejection in Quality Inspection ] ──> [ Initiate Purchase Return ] ──> [ Vendor Notification & Debit Note ]
                                                                                       │
                                                                                       ▼
[ Vendor Credit Note Settlement ] <─────────────────────────────────── [ Physical Return of Goods ]
 (Offset against pending liability)
```

1. **Initiation (`purchase_returns`)**:
   - `return_number`: Format `HMS-PRN-YYYYMM-XXXX`.
   - Links to `po_id`, `grn_id`, and `supplier_id`.
   - Detailed return items: item ID, item name, quantity returned, original unit price in paise, condition notes.
2. **Stock Reduction**:
   - If items were previously credited to inventory, the system decrements `inventory_items.quantity_in_stock`:
     $$\text{quantity\_in\_stock} \leftarrow \max(0, \text{quantity\_in\_stock} - \text{quantity\_returned})$$
   - An outward transaction is logged in `inventory_transactions` with `transaction_type = 'Stock_Out'`.
3. **Credit Note Settlement (`settle_purchase_return_credit_note`)**:
   - Captures the supplier's credit note reference (`credit_note_reference`) and settled amount (`credit_note_amount_paise`).
   - Updates return status to `Credit_Note_Received`.
   - Allows financial reconciliation to deduct the credited amount from the vendor's pending invoices or future PO payouts.
