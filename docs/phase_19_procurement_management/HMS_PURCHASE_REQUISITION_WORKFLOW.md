# HMS Enterprise Edition — Purchase Requisition Workflow Guide

## 1. Overview
The Purchase Requisition subsystem handles the initiation, justification, itemization, and multi-tier approval of procurement requests originating from hostel wardens, mess managers, maintenance supervisors, and administrative departments.

---

## 2. Requisition Lifecycle & Multi-Tier Approvals

```
[ Requisition Raised ] ──> [ Dept Review ] ──> [ Procurement Review ] ──> [ Finance Review ] ──> [ PO / RFQ Ready ]
      (User)                 (Dept Head)           (Procurement Head)        (CFO / Finance)
```

1. **Initiation**:
   - Creator enters department, priority (`Low`, `Medium`, `High`, `Urgent`), requisition type (`Consumable`, `Asset`, `Service`, `Maintenance`), budget category, and justification.
   - Line items define item name, specifications, quantity, unit of measure, and estimated unit cost in paise.
2. **Maker-Checker Constraint**:
   - A user who submits a requisition **CANNOT** approve their own requisition at any review stage. Attempting to do so raises an immediate HTTP 403 Forbidden error with a maker-checker violation message.
3. **Approval Gates**:
   - **Stage 1 (Department Review)**: Confirms operational necessity and specifications.
   - **Stage 2 (Procurement Review)**: Assesses existing inventory stock levels, market availability, and vendor contract options.
   - **Stage 3 (Finance Review)**: For requisitions exceeding institutional thresholds (e.g. > ₹50,000), finance verifies budget allocation and cash flow feasibility.
4. **Rejection & Cancellation**:
   - Reviewers can reject with structured rejection reasons.
   - Requisitions marked as `Rejected` cannot be edited or converted to POs.
