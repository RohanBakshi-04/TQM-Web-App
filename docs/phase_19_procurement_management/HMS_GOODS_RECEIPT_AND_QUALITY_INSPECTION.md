# HMS Enterprise Edition — Goods Receipt Note & Quality Inspection Guide

## 1. Overview
The Goods Receipt Note (GRN) and Quality Inspection subsystem governs the physical intake, verification, testing, and stock ledger entry of delivered items.

---

## 2. Invariant: Selective Stock Inwarding

> [!IMPORTANT]
> In HMS Enterprise Edition, delivery arrival or PO creation does **NOT** increment inventory balances. Stock is credited to `inventory_items` and logged in `inventory_transactions` **strictly after physical quality inspection, and exclusively for accepted quantities**.

```
[ Physical Delivery ] ──> [ Create GRN ] ──> [ Quality Inspection ]
                                                      │
                       ┌──────────────────────────────┴──────────────────────────────┐
                       ▼                                                             ▼
            [ Accepted Quantity ]                                         [ Rejected Quantity ]
                       │                                                             │
                       ▼                                                             ▼
         ┌───────────────────────────┐                                 ┌───────────────────────────┐
         │ 1. Increment Stock in     │                                 │ 1. Route to Quarantine    │
         │    inventory_items        │                                 │ 2. Defect logged          │
         │ 2. Create 'Stock_In' tx   │                                 │ 3. Available for Purchase │
         │    in inventory_txs       │                                 │    Return & Credit Note   │
         └───────────────────────────┘                                 └───────────────────────────┘
```

---

## 3. GRN & Quality Inspection Data Flow

1. **Goods Receipt Note (`goods_receipt_notes`)**:
   - `grn_number`: Unique reference (`HMS-GRN-YYYYMM-XXXX`).
   - Links to `po_id`, `supplier_id`, `delivery_challan_number`, and `receipt_date`.
   - `goods_receipt_items` records ordered quantity, delivered quantity, accepted quantity, rejected quantity, and unit price in paise.
2. **Quality Inspection (`quality_inspections`)**:
   - `inspection_reference`: `HMS-QIN-YYYYMM-XXXX`.
   - `defect_classification`: `None`, `Minor`, `Major`, `Critical`.
   - `action_taken`: `Accepted`, `Partially_Accepted`, `Rejected`.
   - Detailed inspection checklist JSON verifying electrical, physical, or dimensional standards.
3. **Automated Stock Increment**:
   - For every item with `accepted_quantity > 0`:
     - Updates `inventory_items.quantity_in_stock = quantity_in_stock + accepted_quantity`.
     - Logs record in `inventory_transactions` with `transaction_type = 'Stock_In'`, `approval_status = 'Approved'`, and transaction reference.
   - For items with `rejected_quantity > 0`:
     - Items remain in inspection quarantine awaiting return to vendor.
