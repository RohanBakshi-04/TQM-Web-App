# HMS Enterprise Edition — Fixed Asset, Equipment & Institutional Asset Lifecycle Management (Phase 20)

## 1. Executive Summary
The **Fixed Asset, Equipment, Furniture, and Institutional Asset Lifecycle Management Module (Module 4.5)** equips the Hostel Management System (HMS) Enterprise Edition v2.4.0 with an institutional-grade physical asset governance framework. It oversees the complete lifecycle of capital infrastructure and movable equipment—from procurement acquisition and capitalization through hierarchical room assignments, custodial tracking, multi-step transfers, preventive maintenance, warranty claims, periodic physical audits, automated straight-line and WDV depreciation, and gain/loss disposal derecognition.

Module 4.5 enforces strict institutional internal controls, preventing duplicate asset tag generation, securing maker-checker gates on asset capitalization and disposal, and synchronizing with Prompt 14 (Double-Entry General Ledger) without mixing long-term capital assets with consumable inventory items.

---

## 2. Core Architectural Pillars

```
                     ┌──────────────────────────────────────────────┐
                     │         Asset Categories Master              │
                     │  (Code, Name, Class, Useful Life, GL Accts)  │
                     └──────────────────────┬───────────────────────┘
                                            │
                                            ▼
                     ┌──────────────────────────────────────────────┐
                     │          Fixed Asset Master Register         │
                     │ (Asset Tag, Serial, Barcode, QR Hash, Value) │
                     └───────┬──────────────────────────────┬───────┘
                             │                              │
         Direct Registration │                              │ Prompt 19 PO / GRN
                             ▼                              ▼
                     ┌──────────────────────────────────────────────┐
                     │       Asset Capitalization Engine            │
                     │  - Maker-Checker CFO Approval                │
                     │  - Prompt 14 Double-Entry GL Journal         │
                     │    (Dr. 1510-1550 Asset / Cr. 2010 Payable)  │
                     └──────────────────────┬───────────────────────┘
                                            │
         ┌──────────────────────────────────┼──────────────────────────────────┐
         │                                  │                                  │
         ▼                                  ▼                                  ▼
┌──────────────────┐               ┌──────────────────┐               ┌──────────────────┐
│ Asset Assignment │               │ Controlled Asset │               │ Maintenance &    │
│ & Room Custody   │               │ Transfer Flow    │               │ Warranty/Insure  │
│ (Hostel/Room/Emp)│               │ (Req->Disp->Recv)│               │ (Costs, Claims)  │
└────────┬─────────┘               └────────┬─────────┘               └────────┬─────────┘
         │                                  │                                  │
         └──────────────────────────────────┼──────────────────────────────────┘
                                            │
                                            ▼
                     ┌──────────────────────────────────────────────┐
                     │       Periodic Physical Verification         │
                     │ - Session Code & Scope Definition            │
                     │ - Barcode / QR Scanning Observation          │
                     │ - Discrepancy Flagging (Zero Record Deletion)│
                     └──────────────────────┬───────────────────────┘
                                            │
                                            ▼
                     ┌──────────────────────────────────────────────┐
                     │     Depreciation & Valuation Engine          │
                     │ - Straight-Line (SLM) & Written Down (WDV)   │
                     │ - Automated Monthly/Annual Depreciation Run  │
                     │ - Prompt 14 GL Journal (Dr. 5080 / Cr. 1590) │
                     └──────────────────────┬───────────────────────┘
                                            │
                                            ▼
                     ┌──────────────────────────────────────────────┐
                     │        Asset Disposal & Retirement           │
                     │ - Maker-Checker Finalization                 │
                     │ - Net Book Value vs Proceeds (Gain / Loss)   │
                     │ - GL Derecognition & Non-Destructive Archive │
                     └──────────────────────────────────────────────┘
```

1. **Separation of Concerns: Fixed Assets vs Consumable Inventory**:
   - Consumable supplies (cleaning chemicals, bed linens, stationery, food grains) flow through `inventory_items` and `inventory_transactions` (Module 4.4 / Prompt 19), expensed at consumption.
   - Long-term capital assets (furniture, air conditioners, water coolers, CCTV servers, biometric turnstiles, diesel generators) are tracked in `fixed_assets` (Module 4.5 / Prompt 20), tagged with permanent serial identifiers, capitalized to Balance Sheet asset accounts (`1510`–`1550`), and depreciated over useful life.
2. **Automated Prompt 14 Double-Entry GL Integration**:
   - Capitalization automatically debits the respective fixed asset account and credits accounts payable or capital clearing.
   - Periodic depreciation debits Depreciation Expense (`5080`) and credits Contra-Asset Accumulated Depreciation (`1590`).
   - Disposal derecognizes original cost and accumulated depreciation, logs cash/bank proceeds, and books Net Gain (`4090`) or Net Loss (`5090`).
3. **Multi-Tier Location Hierarchy & Custody Assurance**:
   - Every asset is mapped to institutional nodes: Campus $\to$ Hostel $\to$ Building $\to$ Floor $\to$ Room, or assigned to a designated staff member / department.
   - Full chain-of-custody audit logs preserve historical handovers without overwriting past allocations.
4. **Controlled Transfer Workflow with Immutable Invariants**:
   - Transfer requests transition through strict states: `Requested` $\to$ `Under_Review` $\to$ `Approved` $\to$ `Dispatched` $\to$ `Received` $\to$ `Completed`.
   - Asset location and custodian are updated **strictly upon receiving confirmation**, ensuring intransit accountability.
5. **Loss & Incident Tracking & Shared Reservations**:
   - Damage, theft, and loss incidents are recorded with police FIR tracking, recovery metrics, and repair cost estimations.
   - Shared equipment (projectors, audio systems, emergency backup gear) is managed via reservation slots with automated double-booking prevention.

---

## 3. Database Schema Overview (Migration 050)

Migration `050_m45_fixed_assets_and_equipment_lifecycle` introduced 16 normalized tables:
- `asset_categories`: Master classifications and default GL account associations.
- `fixed_assets`: Centralized master register with unique tags, serial numbers, barcodes, QR hashes, and net book values.
- `asset_acquisitions`: Linkage to POs, GRNs, vendors, invoice references, and capitalized costs.
- `asset_assignments`: Room and employee custody allocations and return histories.
- `asset_transfers`: Multi-step inter-hostel and inter-department transfer tickets.
- `asset_warranties`: Vendor and OEM warranty coverage, expiry tracking, and claims.
- `asset_insurances`: Asset insurance policies, premia, and claims.
- `asset_maintenance_records`: Scheduled preventive and breakdown repairs, labor/parts costs, downtime hours.
- `asset_verification_sessions`: Scheduled physical audit campaigns.
- `asset_verification_records`: Item-by-item tag scanning results and discrepancy logs.
- `asset_depreciation_profiles`: Configured depreciation policies (SLM, WDV, useful life, salvage value).
- `asset_depreciation_entries`: Calculated periodic depreciation records and journal vouchers.
- `asset_disposals`: Asset retirement records, sale proceeds, scrap values, and gain/loss journals.
- `asset_incidents`: Incident tracking for damage, theft, and missing equipment.
- `asset_reservations`: Time-window booking engine for shared institutional assets.
- `asset_lifecycle_documents`: Attachments for purchase bills, warranty cards, AMC contracts, and disposal certificates.
