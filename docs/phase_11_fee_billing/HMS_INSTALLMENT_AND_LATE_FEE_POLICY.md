# HMS Enterprise Edition — Installment Schedules & Late Fee Policy

## 1. Installment Schedules
- **Eligibility**: Invoices with active balances can be split into 2–12 installments.
- **Plans Supported**:
  - `Equal`: Balances divided equally across monthly/custom intervals.
  - `Custom`: Administrator-defined discrete amounts.
- **Reconciliation Invariant**:
  $$\sum 	ext{Installment Amounts} = 	ext{Invoice Net Balance}$$
- **References**: `HMS-INS-YYYYMM-XXXXXX`.
- **Statuses**: `Scheduled`, `Due`, `Partially Paid`, `Paid`, `Overdue`, `Cancelled`.

## 2. Late Fee & Penalty Assessment Engine
- **Configurable Rules**: Fixed daily fines, flat fees, or percentage-based penalties with grace periods and maximum caps.
- **Assessment Rules**:
  - Calculation start date is strictly after `due_date + grace_period_days`.
  - Duplicate penalties are prevented for the same assessment date.
  - Penalties cannot accrue on fully paid or settled invoices.
- **Executive Waiver Protocol**:
  - Late fee assessments can be waived via `POST /api/v1/billing/late-fees/assessments/{id}/waive`.
  - Mandatory executive justification is enforced.
  - Overdue fine amount on invoice is automatically reversed.
