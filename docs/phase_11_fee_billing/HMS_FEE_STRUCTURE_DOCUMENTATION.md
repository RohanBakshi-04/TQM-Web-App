# HMS Enterprise Edition — Fee Structure Configuration & Architecture

## 1. Overview
The Fee Structure Configuration Engine provides a centralized, multi-tenant administrative system for defining, pricing, categorizing, approving, and versioning institutional fee obligations. It guarantees decimal safety, immutable historical billing preservation, and flexible frequency configurations.

## 2. Core Entities & Lifecycle
Fee structures operate under the following state lifecycle:
- **Draft**: Initial configuration by finance staff / accountant.
- **Active**: Approved structure available for student assignment and billing runs.
- **Revised**: New version generated following an amount alteration on an invoiced structure.
- **Archived**: Deactivated structure preserved for audit and historical reporting.

```mermaid
stateDiagram-v2
    [*] --> Draft: Configuration Created
    Draft --> Active: Executive Approval
    Active --> Revised: Modification Post-Invoicing (New Version)
    Active --> Archived: Term Expiration / Deactivation
    Archived --> [*]
```

## 3. Scope & Dimensional Parameters
Fee structures support scoping across:
1. **Institution & Campus**: Multi-tenant isolation.
2. **Academic Year & Semester**: Term-specific schedules (e.g., 2026-27, Semester 5).
3. **Room & Accommodation Category**: Single, Double, Triple, Dormitory; AC vs. Non-AC.
4. **Programme & Department**: Degree-specific tuition and laboratory fees.
5. **Student Quotas / Categories**: General, Merit, Sports, Staff Ward.

## 4. Controlled Versioning Protocol
When a fee structure has already generated active student invoices:
- The system **strictly forbids** in-place alteration of historical fee amounts.
- Any modification automatically creates a new snapshot row in `fee_structure_versions`.
- The `fee_structures.version` integer is incremented.
- Historical invoices remain linked to their original version amounts without corruption.
