# Laundry Operational Workflows & Quality Gate SOPs (Module 4.8 - Phase 23)
## Enterprise Hostel Management System (HMS)

---

## 1. End-to-End Processing Workflow

The laundry operations lifecycle follows an auditable, multi-stage state machine:

```mermaid
stateDiagram-v2
    [*] --> Created : Student / Staff Order Submission
    Created --> Received : Intake Weigh-in & Inspection
    Received --> Sorting : Segregation by Color & Fabric
    Sorting --> Washing : Machine Load Assigned
    Washing --> Drying : Tumble Dry Cycle
    Drying --> Ironing : Commercial Steam Press
    Ironing --> Folding : Standard Fold & Package
    Folding --> Quality_Check : 5-Checkpoint QC Audit
    Quality_Check --> Ready_For_Delivery : All 5 Checkpoints Pass
    Quality_Check --> Rework_Required : Quality Defect Detected
    Rework_Required --> Washing : Re-wash / Stain Removal
    Rework_Required --> Ironing : Re-press Crease Defect
    Ready_For_Delivery --> Delivered : Handover with Student PIN
    Ready_For_Delivery --> Partial_Delivered : Handover of partial items
    Partial_Delivered --> Delivered : Final Remaining Items Delivered
    Created --> Cancelled : Order Cancelled
    Delivered --> [*]
```

---

## 2. Workstation Quality Gates & Invariants

### 2.1 Poka-Yoke Rework Rerouting
- Every laundry batch or order entering the `Quality_Check` station is evaluated across five distinct checkpoints:
  1. **Cleanliness**: Verifies removal of all organic, chemical, and soil stains.
  2. **Dryness**: Ensures zero residual moisture inside seams, cuffs, collars, and waistbands.
  3. **Ironing**: Verifies crisp, wrinkle-free finish without scorching or shine marks.
  4. **Folding**: Enforces institutional uniform folding dimensions.
  5. **Packaging**: Requires dust-proof, moisture-barrier packaging.
- **Strict Invariant**:
  ```python
  if overall_result in ('Fail', 'Rework_Required'):
      # Reroutes order back to rework stage (Washing or Ironing)
      # Hard-blocks premature handover
      assert delivery_attempt_status_code == 400
  ```

---

## 3. Handover & Delivery Verification SOP

1. **Student Notification**: When an order reaches `Ready_For_Delivery`, the system generates an SMS/email notification with an encrypted PIN (e.g., `PIN-8821`).
2. **Counter Identification**: Student presents their student ID card or mobile screen displaying their unique order QR code at the laundry desk.
3. **PIN or Digital Signature Validation**: Staff scans the student's order QR, selects items being handed over, enters the student's verification PIN, and confirms delivery.
4. **Partial Delivery Support**: If delicate or dry-cleaned garments are still undergoing prolonged treatment, daily garments can be partially delivered. The order status automatically transitions to `Partial_Delivered` with full item-level audit traceability.

---

## 4. Exception Case & Loss Investigation SOP

1. **Reporting Incident**: Student or staff logs an exception case (`Missing_Item`, `Damaged_Garment`, `Color_Bleed`, `Wrong_Delivery`, `Count_Discrepancy`).
2. **Item Status Locking**: Affected garments are immediately flagged as `Damaged` or `Lost`, locking them from standard batch delivery.
3. **Investigation & Photographic Proof**: Facility supervisors inspect CCTV footage, workstation scan timestamps, and intake photos.
4. **Financial Compensation Settlement**: Upon approving compensation, the system credits the student's institutional ledger in integer paise ($1\text{ INR} = 100\text{ paise}$) and closes the case.
