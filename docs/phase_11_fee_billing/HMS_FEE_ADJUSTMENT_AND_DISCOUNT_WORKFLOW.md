# HMS Enterprise Edition — Fee Adjustments & Maker-Checker Workflow

## 1. Adjustment Types
1. `Institutional_Discount`: Merit or sibling institutional concessions.
2. `Early_Payment_Discount`: Incentives for pre-due-date settlements.
3. `Concession`: Authorized hardship waivers.
4. `Administrative_Adjustment`: Billing correction for erroneous fee structures.
5. `Penalty_Waiver`: Waiver of accrued late fee assessments.

## 2. Maker-Checker Control Protocol
To maintain strict segregation of duties and prevent financial fraud:
- **Maker**: Finance staff / Accountant initiates adjustment request (`HMS-ADJ-YYYYMM-XXXXXX`) in `Pending` state.
- **Checker**: Executive Administrator (`super_admin` or `admin`) reviews and decides (`Approved` or `Rejected`).
- **Enforcement**: An accountant or staff user **cannot self-approve** an adjustment they requested. Self-approval attempts return `403 Forbidden`.

```mermaid
sequenceDiagram
    autonumber
    actor Maker as Accountant (Maker)
    participant API as Billing API
    participant DB as SQLite WAL DB
    actor Checker as Super Admin (Checker)

    Maker->>API: POST /api/v1/billing/adjustments (Concession Request)
    API->>DB: INSERT fee_adjustments (status='Pending')
    API-->>Maker: Return Adjustment Code (HMS-ADJ-XXXXXX)
    
    Maker->>API: Self-Approve Attempt
    API-->>Maker: 403 Forbidden (Maker-Checker Violation)

    Checker->>API: POST /api/v1/billing/adjustments/{id}/decision (Approved)
    API->>DB: UPDATE fee_adjustments (status='Approved')
    API->>DB: UPDATE invoices (discount_amount_paise += amount)
    API-->>Checker: 200 OK (Adjustment Applied)
```
