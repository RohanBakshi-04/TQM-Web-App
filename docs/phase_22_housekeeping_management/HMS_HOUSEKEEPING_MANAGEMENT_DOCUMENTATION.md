# Housekeeping, Cleaning & Hygiene Management Documentation (Module 4.7 - Phase 22)
## Enterprise Hostel Management System (HMS)

---

## 1. Executive Summary & Purpose

The **Housekeeping, Cleaning & Hygiene Management Module (Module 4.7)** provides a comprehensive, centralized facility sanitation platform for hostel facilities. Designed to meet total quality management (TQM) standards, it orchestrates scheduled cleaning routines, quality inspections, deep cleaning programs, hygiene complaints, material consumption tracking, and equipment maintenance.

### Key Objectives:
1. **Multi-Location Infrastructure Integration**: Links cleaning operations to the institutional physical hierarchy (Institution $\to$ Campus $\to$ Hostel $\to$ Building $\to$ Floor $\to$ Room $\to$ Facility/Area).
2. **Standardized Cleaning Checklists & Quality Gates**: Enforces SOP checklists across 10 location types with critical checkpoint validation blocking completion on quality defects.
3. **Idempotent Schedule Execution**: Proactively plans daily, weekly, monthly, and shift-based cleaning tasks with automated anti-duplicate generation protection.
4. **Segregation of Duties (SoD)**: Enforces `SOD_HOUSEKEEPING_SELF_INSPECTION`, ensuring cleaning staff cannot self-inspect or self-certify their own work.
5. **Store Inventory & Fixed Asset Integration**: Decrements store cleaning consumables with `Stock_Out` and logs asset maintenance work orders upon equipment breakdown.
6. **Executive Visibility**: Delivers real-time dashboards for pending tasks, overdue cleans, inspection pass rates, and consumable expenditure in integer paise ($1\text{ INR} = 100\text{ paise}$).

---

## 2. Architectural Overview

```mermaid
flowchart TD
    subgraph Infrastructure
        LOC[Housekeeping Locations]
        ROOM[Rooms & Facilities]
        LOC --> ROOM
    end

    subgraph Planning & Execution
        SCHED[Cleaning Schedules]
        TSK[Cleaning Tasks]
        CHK[Checklists & Checkpoints]
        SCHED -->|Idempotent Run| TSK
        CHK -->|Attach SOP| TSK
    end

    subgraph Quality Assurance
        INSP[Housekeeping Inspections]
        TSK -->|Awaiting Inspection| INSP
        INSP -->|Pass| VER[Verified Clean]
        INSP -->|Fail / Defect| REW[Rework Required]
        REW -->|Re-clean| TSK
    end

    subgraph Integrations
        INV[Inventory Items / Stores]
        ASSET[Fixed Assets / Equipment]
        WO[Maintenance Work Orders]
        COMP[Hygiene Complaints]
        TSK -->|Issue Consumables| INV
        TSK -->|Equipment Checkout| ASSET
        ASSET -->|Fault Reported| WO
        COMP -->|Complaint Response Task| TSK
    end
```

---

## 3. Core Functional Capabilities

### 3.1 Location Management
Each physical area is registered with:
- `location_code`: Unique reference (e.g., `LOC-ROOM-101`, `LOC-WASH-GFA`, `LOC-MESS-01`).
- `location_type`: Categorized into `Student_Accommodation`, `Washroom`, `Kitchen`, `Dining_Hall`, `Corridor`, `Staircase`, `Common_Room`, `Office`, `Outdoor_Area`, `Special_Facility`.
- `cleaning_category`: `Standard`, `Sanitary`, `Food_Contact`, `High_Traffic`, `Biohazard`, `Outdoor`.
- `current_cleanliness_status`: `Clean`, `Needs_Cleaning`, `In_Progress`, `Inspected_Clean`, `Requires_Rework`.

### 3.2 Cleaning Task Management
- Unique code `TSK-YYYYMMDD-XXXX`.
- Status Lifecycle: `Scheduled` $\to$ `Assigned` $\to$ `Accepted` $\to$ `In_Progress` $\to$ `Completed` $\to$ `Awaiting_Inspection` $\to$ `Verified` (or `Rework_Required`).
- Anti-duplicate submission protection prevents creating identical open tasks for the same location, date, and shift.

### 3.3 Consumable Materials Store Integration
- Requests cleaning chemicals and consumables from store inventory (`inventory_items`).
- Part issues generate a `Stock_Out` record in `inventory_transactions` with unique reference `TXN-OUT-...`.
- Unused materials returned to store create a `Stock_In` transaction with `TXN-IN-...`.
- Costs accrued in integer paise ($1\text{ INR} = 100\text{ paise}$).

### 3.4 Equipment Tracking & Corrective Maintenance
- Connects to Prompt 20 (`fixed_assets`).
- Checks out equipment in `Good` condition.
- When returned with `report_fault=True`, automatically sets asset operational status to `Under_Maintenance`, sets asset condition to `Damaged`, and inserts a corrective maintenance work order in `work_orders` (Prompt 21).

### 3.5 Pest Control Observation Register
- Records pest occurrences (`Cockroaches`, `Rodents`, `Bedbugs`, `Termites`, `Mosquitoes`, `Ants`, `Flies`, `Other`).
- Links external extermination vendors to Prompt 19 suppliers (`suppliers`) and purchase orders (`purchase_orders`).
