# HMS Enterprise Edition — Purchase Order Management & Amendments Guide

## 1. Overview
The Purchase Order (PO) Management subsystem represents the legally binding commercial contract issued by the institution to an approved supplier. It binds items, quantities, agreed rates, delivery locations, terms, and financial budget commitments.

---

## 2. PO Creation & Prompt 15 Budget Commitment Hold

```
[ PO Draft / Submitted ] ──> [ PO Approval ] ──> [ Budget Commitment Hold ] ──> [ Issued to Vendor ]
                                                   (institutional_budgets)
```

1. **Requisition to PO Conversion**:
   - Generates unique PO reference: `HMS-PO-YYYYMM-XXXX`.
   - Links back to the source `purchase_requisition_id` and optional winning `vendor_quotation_id`.
   - Automatically synchronizes line items into `purchase_order_items` with ordered quantities, unit prices (in integer paise), and total line amounts.
2. **Budget Commitment Hold**:
   - When a PO is approved (`Approved` status), the system increments `committed_paise` in `institutional_budgets` for the linked budget category and cost centre:
     $$\text{committed\_paise} \leftarrow \text{committed\_paise} + \text{po.total\_amount\_paise}$$
   - This prevents over-commitment of funds across departments.
   - If a PO is subsequently cancelled, the commitment is automatically released.

---

## 3. Purchase Order Amendments & Versioning
When specifications, delivery dates, or prices change post-issuance, the system forbids silent overwrites. Instead, formal amendments are tracked:

- **Amendment History (`purchase_order_amendments`)**:
  - `revision_number`: Increments sequentially ($v1 \rightarrow v2 \rightarrow v3$).
  - `amendment_type`: `Quantity_Change`, `Price_Adjustment`, `Delivery_Date_Extension`, `Terms_Modification`.
  - `previous_amount_paise` vs `new_amount_paise`.
  - Net budget adjustment applied to `institutional_budgets.committed_paise`.
  - Mandatory approval notes and acting manager ID.
