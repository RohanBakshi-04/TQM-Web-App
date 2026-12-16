# Laundry Management & QR-Based Tracking Documentation (Module 4.8 - Phase 23)
## Enterprise Hostel Management System (HMS) - Enterprise Edition v2.4.0

---

## 1. Executive Summary & Purpose

The **Laundry Management and QR-Based Tracking Module (Module 4.8)** provides an enterprise-grade, total quality management (TQM) garment care platform for residential hostels and institutional campuses. Designed to handle high-throughput student laundry operations with end-to-end traceability, it integrates cryptographic QR tokens, multi-station processing workflows, strict quality gates with poka-yoke rework routing, delivery PIN verification, lost/damaged exception resolution, integer paise billing ($1\text{ INR} = 100\text{ paise}$), fixed asset machinery management, and store consumable inventory.

### Key Objectives:
1. **End-to-End Item Traceability**: Issues non-guessable, cryptographic QR identifiers for laundry orders, individual garment items, and multi-order processing batches.
2. **Sequential & Stage-Skipping Workstations**: Accommodates 9 physical workstations (`Intake`, `Sorting`, `Washing`, `Drying`, `Ironing`, `Folding`, `Quality_Check`, `Dispatch`, `Delivery`) with automatic bypass for services like Iron-Only or Dry-Clean.
3. **Poka-Yoke Quality Enforcement**: Enforces a 5-checkpoint inspection (Cleanliness, Dryness, Ironing, Folding, Packaging). Any quality failure immediately routes the item or order back to the designated rework stage and hard-blocks handover/delivery.
4. **Transparent Handover & Deliveries**: Supports full and partial deliveries with digital signatures, secret acknowledgement PINs, and real-time reconciliation.
5. **Exception Claims & Financial Compensation**: Manages lost, damaged, or stained garments with formal investigation workflows, photographic evidence capture, and financial compensation credits in integer paise.
6. **Cross-Module Enterprise Integrations**:
   - **Fixed Assets (Prompt 20)**: Machinery checkout and operational health tracking.
   - **Maintenance (Prompt 21)**: Auto-dispatches corrective work orders (`work_orders`) upon equipment breakdown.
   - **Store Inventory (Prompt 19)**: Deducts detergents with `Stock_Out` and restocks unused supplies with `Stock_In` in `inventory_transactions`.
   - **Fee Billing (Prompt 11)**: Integrates billing and invoice generation with student institutional accounts.

---

## 2. Architectural Overview

```mermaid
flowchart TD
    subgraph Intake & Identification
        ORD[Laundry Order Created] --> QR_GEN[Cryptographic QR Token Generated]
        QR_GEN --> INTAKE[Intake Station: Weigh-in & Condition Tagging]
    end

    subgraph Batching & Processing
        INTAKE --> SORT[Sorting Workstation]
        SORT --> BATCH[Batch Formation: Compatible Garments]
        BATCH --> WASH[Washing Station]
        WASH --> DRY[Drying Station]
        DRY --> IRON[Steam Press Station]
        IRON --> FOLD[Folding & Packaging Station]
    end

    subgraph Quality Assurance & Poka-Yoke
        FOLD --> QC[Quality Control Inspection]
        QC -->|5 Checkpoints Pass| READY[Ready For Delivery]
        QC -->|Check Defect / Fail| REWORK[Rework Required: Routed to Origin Stage]
        REWORK -->|Wash/Iron Defect| WASH
    end

    subgraph Delivery & Settlement
        READY --> DISPATCH[Dispatch Counter]
        DISPATCH --> DELIV[Delivery Handover: PIN & Acknowledgement]
        DELIV --> INV[Laundry Invoice Generated in Paise]
    end

    subgraph Exceptions & Maintenance
        ORD -->|Damage / Loss Report| EXC[Exception Case: Investigation & Compensation]
        WASH -.->|Machine Fault| ASSET[Fixed Assets: Set Under_Repair]
        ASSET --> WO[Corrective Work Order Dispatched]
    end
```

---

## 3. Core Functional Capabilities

### 3.1 Laundry Service & Pricing Catalog
- Configurable service catalog with 8 standard categories: `Regular_Wash`, `Wash_And_Iron`, `Iron_Only`, `Dry_Clean`, `Delicate`, `Heavy_Linen`, and `Special_Treatment`.
- 5 flexible pricing models: `Per_Item`, `Per_Kg`, `Per_Order`, `Fixed_Charge`, and `Complimentary`.
- All monetary calculations are performed in 64-bit integer paise to prevent floating-point rounding errors.

### 3.2 Cryptographic QR Tracking Engine
- Generates high-entropy opaque tokens (e.g. `QR-ORD-A7C8E9B2F104`, `QR-ITM-...`, `QR-BAT-...`).
- QR tokens never encode raw student PII (Personally Identifiable Information). Scanners query the backend authorization layer to resolve context and permissions.
- Supports physical barcoding and thermal label printing for garment tags.

### 3.3 Quality Gates & Poka-Yoke Rework Rerouting
- Every order passes a 5-checkpoint audit:
  1. Cleanliness Check (stain elimination)
  2. Dryness Check (moisture elimination)
  3. Ironing Check (crease-free steam finish)
  4. Folding Check (standardized uniform fold)
  5. Packaging Check (dust-proof sanitary wrapping)
- If any checkpoint fails, the system enforces a strict poka-yoke invariant: the order is automatically flagged `Rework_Required`, routed back to the appropriate station (e.g. `Washing` or `Ironing`), and delivery attempts return an immediate `400 Bad Request`.

### 3.4 Machinery & Inventory Integration
- Laundry staff checkout washing machines, tumble dryers, and steam press stations.
- When equipment faults occur during checkin, the asset condition is set to `Under_Repair` and a corrective maintenance ticket is automatically inserted into `work_orders`.
- Chemical detergents, fabric softeners, and stain removers are requested from store inventory. Dispensing triggers `Stock_Out` while unused returns trigger `Stock_In` transactions in `inventory_transactions`.

---

## 4. Operational SLAs & Turnaround Times

| Service Category | Priority | Standard Turnaround (Hrs) | Express Turnaround (Hrs) | Escalation Threshold (Hrs) |
|---|---|---|---|---|
| Regular Wash | Standard | 24.0 | 12.0 | 30.0 |
| Wash & Iron | Standard | 36.0 | 18.0 | 42.0 |
| Iron Only | Standard | 12.0 | 6.0 | 16.0 |
| Dry Clean | Standard | 48.0 | 24.0 | 60.0 |
| Delicate Fabric | Standard | 36.0 | 18.0 | 44.0 |
| Heavy Linen | Standard | 48.0 | 24.0 | 60.0 |
| Special Treatment | Standard | 72.0 | 36.0 | 84.0 |

---

## 5. System Invariants & Data Integrity
1. **0 Foreign Key Violations**: Strict relational integrity maintained across all 16 laundry tables.
2. **Target 250 Cohort Preservation**: All 250 cohort resident records, 250 occupied beds, 71 available beds, and 166 rooms remain 100% intact.
3. **Integer Currency Guarantee**: Pricing, subtotals, taxes, discounts, and compensation credits are recorded strictly in integer paise.
