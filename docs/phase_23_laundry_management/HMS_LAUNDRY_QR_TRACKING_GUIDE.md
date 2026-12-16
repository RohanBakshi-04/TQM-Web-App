# Cryptographic QR-Based Garment Tracking Guide (Module 4.8 - Phase 23)
## Enterprise Hostel Management System (HMS)

---

## 1. Architectural Principles of HMS QR Tracking

The QR tracking engine provides an auditable, high-entropy identification mechanism for garments, orders, and processing batches:

```
[Order Creation / Garment Intake]
               │
               ▼
   Cryptographic Token Issued
   (e.g., QR-ORD-A7C8E9B2F104)
               │
               ▼
┌───────────────────────────────┐
│     Thermal Label Printed     │
│  (Waterproof Heat-Seal Tag)   │
└──────────────┬────────────────┘
               │
               ▼
┌───────────────────────────────┐
│   Workstation Scan & State    │
│  Intake -> Sort -> Wash ->    │
│  Dry -> Iron -> Fold -> QC    │
└──────────────┬────────────────┘
               │
               ▼
┌───────────────────────────────┐
│       Delivery Handover       │
│  (PIN Verification & Receipt) │
└───────────────────────────────┘
```

### Key Security & Privacy Rules:
1. **No Sensitive PII Embedded in QR Code**: The QR token contains only an opaque, randomized cryptographic identifier (`QR-{TYPE}-{UUID_HEX}`). Personal information (student name, room number, contact details) is strictly resolved server-side through authorized API calls.
2. **Immutable Scan Audit Trail**: Every physical scan event records the operator's user ID, timestamp, workstation station name, device metadata, previous status, and new status in `laundry_scan_events`.
3. **Anti-Duplicate Scan Throttling**: The scanning engine protects against inadvertent double-scans from rapid-fire handheld scanners.

---

## 2. Token Format Specification

| Entity Type | Token Prefix | Format | Example |
|---|---|---|---|
| Order | `QR-LND-` | `QR-LND-[12-HEX]` | `QR-LND-9A2E8B1C4D7F` |
| Item / Garment | `QR-ITM-` | `QR-ITM-[12-HEX]` | `QR-ITM-3F8D1A9B6C4E` |
| Batch | `QR-BAT-` | `QR-BAT-[12-HEX]` | `QR-BAT-7C1E4A9F2D8B` |

---

## 3. Workstation Scanning SOP

### Station 1: Intake Station
- **Hardware**: Barcode scanner & weighing platform connected via USB/Bluetooth.
- **Action**: Scan incoming laundry bag QR. Verify garment count. Enter gross weight in kg. Inspect and tag existing tears or missing buttons.
- **Result**: Order status advances from `Created` to `Received`.

### Station 2: Sorting Station
- **Action**: Scan individual garment tags. Segregate by fabric type (whites, darks, delicates, heavy linens).
- **Result**: Item status advances to `Sorting`.

### Station 3: Washing Station
- **Action**: Form batch, scan machine asset QR code (fixed asset), scan batch QR code.
- **Result**: Batch status advances to `Washing`. All garments in batch inherit `Washing` status.

### Station 4: Drying Station
- **Action**: Scan batch out of washer and into industrial tumble dryer.
- **Result**: Status advances to `Drying`.

### Station 5: Ironing & Steam Press Station
- **Action**: Scan garment tag at commercial steam pressing station.
- **Result**: Status advances to `Ironing`.

### Station 6: Folding & Quality Control Station
- **Action**: Perform 5-checkpoint quality audit.
- **Result**: If passed, status advances to `Ready_For_Delivery`. If failed, status switches to `Rework_Required` and garment is routed back to the designated rework stage.

### Station 7: Dispatch & Handover Counter
- **Action**: Scan student delivery PIN or signature.
- **Result**: Status advances to `Delivered`.
