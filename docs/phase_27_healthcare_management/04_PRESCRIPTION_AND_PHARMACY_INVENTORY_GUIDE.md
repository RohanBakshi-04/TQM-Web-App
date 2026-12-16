# Prescription & Pharmacy Inventory Management Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Zero-Defect Medicine Dispensing, Batch Traceability & Safety Guardrails  

---

## 1. Pharmacy Architecture & Closed-Loop Medication Management

The Pharmacy Subsystem enforces a closed-loop medication management lifecycle, ensuring that prescription issuance, batch selection, safety checks, inventory deduction, and billing occur in an integrated, auditable manner.

```mermaid
flowchart TD
    A["Physician Issues Prescription (RX)"] --> B["Prescription Line Items Validated"]
    B --> C["Pharmacist Accesses Pharmacy Portal"]
    C --> D["Batch Selection & Expiry Validation"]
    D --> E{"Safety Checks"}
    E -->|"Batch Expired"| F["Hard Block (400 Bad Request) - Marked Expired"]
    E -->|"Batch Quarantined"| G["Hard Block (400 Bad Request)"]
    E -->|"Insufficient Stock"| H["Hard Block (400 Bad Request)"]
    E -->|"Batch Active & Valid"| I["Deduct Inventory: current_stock - quantity"]
    I --> J["Record Dispensation Log (Paise Pricing)"]
    J --> K["Update Prescription Item Status: Dispensed"]
    K --> L["Auto-Generate Institutional Expense Ledger Record"]
```

---

## 2. Formulary Catalog & Therapeutic Categories

Medicines are cataloged under standardized generic and trade formulations:
- **Therapeutic Categories:** `Antibiotic`, `Analgesic`, `Antipyretic`, `Antihistamine`, `Antacid`, `First_Aid`, `Chronic`, `General`, `Emergency`, `Other`.
- **Dosage Forms:** `Tablet`, `Capsule`, `Syrup`, `Injection`, `Ointment`, `Drops`, `Inhaler`, `Powder`, `Bandage`, `Other`.
- **Prescription Requirement:** Regulated pharmaceuticals require physician authorization (`requires_prescription = 1`). Over-the-counter (OTC) items (e.g., ORS sachets, bandages) may be dispensed directly by clinic nurses during minor first-aid interventions.
- **Reorder Threshold:** Triggers automated procurement notifications when aggregated active stock falls below minimum safety stock levels.

---

## 3. Batch Inventory & Expiry Horizon Tracking

The `pharmacy_batches` ledger tracks pharmaceutical lots with strict regulatory provenance:
- **Batch Provenance:** Unique batch identifier, manufacturer date (`mfg_date`), expiry date (`expiry_date`), supplier name, and receiving date.
- **Financial Precision:** Purchase cost and Maximum Retail Price (MRP) recorded in integer paise ($1\text{ INR} = 100\text{ paise}$).
- **Batch Lifecyle States:**
  - `Active`: Eligible for patient dispensing.
  - `Quarantined`: Withdrawn from distribution pending quality inspection or regulatory advisory.
  - `Expired`: Expiry date elapsed; system blocks dispensing automatically.
  - `Depleted`: Current available stock reached `0`.
  - `Recalled`: Formally recalled by manufacturer or national drug authority.

---

## 4. Structured Clinical Prescriptions

Prescriptions (`medical_prescriptions`) enforce standardized medication directions:
- **Frequency Codes:** Standard medical sig notation (`OD` = Once Daily, `BD` = Twice Daily, `TDS` = Thrice Daily, `QID` = 4 Times Daily, `SOS` = If Needed, `PRN` = As Circumstances Require, `Stat` = Immediately).
- **Therapy Duration:** Number of days prescribed.
- **Specific Directions:** Administration instructions (e.g., *After meals with a full glass of water*).
- **Validity Window:** Hard expiration date preventing dispensing of stale prescriptions.
- **Item Progression:** Tracks `quantity_prescribed` vs `quantity_dispensed` per item, updating states from `Pending` to `Partially_Dispensed` to `Dispensed`.

---

## 5. Automated Dispensation & Expense Sync

Whenever medicine is dispensed:
1. Active batch stock is decremented synchronously within an atomic database transaction.
2. If stock reaches zero, the batch state transitions to `Depleted`.
3. Total price is calculated in integer paise (`unit_price_paise * quantity`).
4. A medical expense record is automatically posted to `medical_expenses` under `Institutional_Free` or `Subsidized` category, ensuring accounting transparency across campus healthcare operations.
