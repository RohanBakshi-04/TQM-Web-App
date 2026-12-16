# HMS Enterprise Edition — Centralized Asset Register & Classification (Phase 20)

## 1. Overview
The Centralized Asset Register (`fixed_assets`) serves as the authoritative single source of truth for all institutional fixed assets, plant, machinery, furniture, fixtures, and IT hardware across campuses, hostels, and departments.

## 2. Asset Tagging Standards
Every physical asset is assigned a system-generated unique tag conforming to the standard institutional masking pattern:
$$\text{HMS-AST-YYYYMM-XXXX}$$
- `HMS`: Institution namespace prefix.
- `AST`: Fixed Asset entity designation.
- `YYYYMM`: 6-digit year and calendar month of asset creation.
- `XXXX`: Zero-padded 4-digit sequential integer counter resetting monthly.

In addition to the asset tag, each record tracks:
- `serial_number`: OEM/Manufacturer unique hardware serial number (with strict uniqueness checks).
- `barcode`: Code 128 / EAN-13 barcode data representation.
- `qr_code_data`: Cryptographically formatted QR hash string containing asset tag, category code, and verification URL.

## 3. Asset Categories Master (`asset_categories`)
The system provides a configurable hierarchy of asset categories linking physical assets to accounting classes and depreciation defaults:

| Category Code | Category Name | Default Useful Life | Default Depreciation Method | Default GL Account |
| :--- | :--- | :--- | :--- | :--- |
| `AST-FURN` | Furniture & Fixtures | 10.0 Years | Straight_Line | 1510 (Furniture & Fixtures) |
| `AST-ELEC` | Electrical Equipment | 5.0 Years | Straight_Line | 1520 (Electrical & Electronics) |
| `AST-HVAC` | HVAC & Air Conditioning | 7.0 Years | Straight_Line | 1520 (Electrical & Electronics) |
| `AST-ITHW` | IT & Computer Hardware | 3.0 Years | Written_Down_Value | 1530 (Computer Hardware & IT) |
| `AST-NETW` | Network Infrastructure | 5.0 Years | Straight_Line | 1530 (Computer Hardware & IT) |
| `AST-KITC` | Commercial Kitchen Equipment | 7.0 Years | Straight_Line | 1540 (Machinery & Plant) |
| `AST-SECU` | Security & Surveillance | 5.0 Years | Straight_Line | 1520 (Electrical & Electronics) |
| `AST-LAUN` | Commercial Laundry Machines | 5.0 Years | Straight_Line | 1540 (Machinery & Plant) |
| `AST-PLMB` | Plumbing & Water Supply Pumps | 7.0 Years | Straight_Line | 1540 (Machinery & Plant) |
| `AST-VEHI` | Institutional Transport Vehicles | 8.0 Years | Written_Down_Value | 1550 (Vehicles & Fleet) |
| `AST-MEDI` | Clinic & Medical Devices | 5.0 Years | Straight_Line | 1540 (Machinery & Plant) |
| `AST-BLDG` | Building Infrastructure & Elevators| 20.0 Years | Straight_Line | 1510 (Building & Infrastructure)|

## 4. Duplicate Prevention Constraints
The service layer enforces strict integrity checks:
1. Asset Tag Uniqueness: Cannot register two assets with the identical `asset_tag`.
2. Hardware Serial Uniqueness: Validates that OEM `serial_number` is unique across active and non-disposed assets.
3. Category Code Integrity: Category codes are unique across the institutional cluster.

## 5. Asset Lifecycle Statuses
Assets transition through controlled operational states:
- `Draft`: Registered but awaiting financial capitalization.
- `Available`: Capitalized and in stock, ready for room/employee assignment.
- `Assigned`: Deployed to a specific room or employee.
- `In_Transit`: Dispatched under an approved asset transfer ticket.
- `Under_Maintenance`: Temporarily removed for repairs or servicing.
- `Damaged`: Condition flagged as impaired pending assessment.
- `Lost`: Missing during physical audit or reported lost.
- `Disposed`: Formally retired, sold, or scrapped with GL derecognition.
