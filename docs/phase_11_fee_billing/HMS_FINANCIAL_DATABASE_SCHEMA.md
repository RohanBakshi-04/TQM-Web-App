# HMS Enterprise Edition — Financial Database Schema & Architecture

## 1. Migration Overview
- **Migration**: `041_m34_fee_structure_billing_invoice_management`
- **Total Database Tables**: 203
- **Foreign Key Enforcement**: 0 Violations (`PRAGMA foreign_key_check = empty`)
- **Integrity**: `ok` (`PRAGMA integrity_check`)

## 2. Entity Relational Diagram
```mermaid
erDiagram
    fee_structures ||--o{ fee_components : "contains"
    fee_structures ||--o{ fee_structure_versions : "versions"
    fee_structures ||--o{ student_fee_assignments : "assigned_to"
    fee_categories ||--o{ fee_components : "categorizes"
    billing_periods ||--o{ billing_runs : "executes"
    billing_periods ||--o{ invoices : "bills_for"
    students ||--o{ student_fee_assignments : "has"
    students ||--o{ invoices : "invoiced"
    invoices ||--o{ invoice_items : "items"
    invoices ||--o{ invoice_installments : "scheduled"
    invoices ||--o{ late_fee_assessments : "penalties"
    invoices ||--o{ fee_adjustments : "adjustments"
    invoices ||--o{ payment_allocations : "settled_by"
    payments ||--o{ payment_allocations : "allocates"
```

## 3. Table Catalog
1. `fee_categories`: Configurable classifications with accounting codes.
2. `fee_structures`: Core pricing schedules with multi-tenant scopes.
3. `fee_structure_versions`: Immutable snapshots of historical versions.
4. `fee_components`: Line items belonging to fee structures.
5. `student_fee_assignments`: Links between students and fee structures.
6. `billing_periods`: Temporal billing cycles and payment deadlines.
7. `billing_runs`: Audit trail of batch billing executions.
8. `invoice_installments`: Multi-part scheduled installment plans.
9. `late_fee_rules`: Configurable overdue penalty calculation formulas.
10. `late_fee_assessments`: Individual penalty assessments.
11. `fee_adjustments`: Maker-checker concession and discount records.
12. `payment_allocations`: Verified payment distributions across invoices.
13. `invoice_status_history`: Tamper-evident lifecycle transition log.
