# HMS Enterprise Edition — Billing Period & Invoice Generation Workflow

## 1. Billing Lifecycle
```mermaid
flowchart TD
    A["Create Billing Period (BP-YYYYMM-XXXX)"] --> B["Preview Billing Run (/runs/preview)"]
    B --> C["Review Expected Totals & Exclusions"]
    C --> D["Execute Billing Run (/runs/execute)"]
    D --> E["Invoices Generated (HMS-INV-YYYYMM-XXXXXX)"]
    E --> F["Itemized Components Copied to invoice_items"]
    F --> G["Billing Period Status -> Invoiced"]
```

## 2. Pre-Execution Validation
During preview mode (`/api/v1/billing/runs/preview`):
- Eligible student assignments are counted.
- Duplicate invoices matching `(student_id, fee_structure_id, billing_period_id)` are detected.
- Total expected billable revenue in paise is computed.
- Zero database mutations occur in preview mode.

## 3. Idempotent Batch Execution
In execution mode (`/api/v1/billing/runs/execute`):
- Each student invoice is generated transactionally.
- Unique invoice numbering: `HMS-INV-YYYYMM-XXXXXX`.
- Fee components are cloned into `invoice_items`.
- Retrying an identical billing run results in `0 duplicate invoices` generated.
