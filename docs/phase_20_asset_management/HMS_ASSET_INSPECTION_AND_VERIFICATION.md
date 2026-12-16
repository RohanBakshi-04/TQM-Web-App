# HMS Enterprise Edition — Physical Verification & Discrepancy Audits (Phase 20)

## 1. Overview
The Physical Asset Verification subsystem (`asset_verification_sessions`, `asset_verification_records`) enables internal audit, estates, and warden teams to conduct structured physical audits of institutional assets using barcode / QR scanners or mobile devices.

## 2. Verification Sessions & Audit Scoping
Audit sessions can be configured for specific scopes:
- **Comprehensive Annual Audit**: Covers all active assets across all institutional campuses.
- **Hostel-Specific Audit**: Scoped strictly to one designated hostel (e.g., Boy's Hostel Block A).
- **Departmental Audit**: Scoped to specific operational units (e.g., Central Kitchen / Dining Hall, Security Post).

Session statuses transition from `Scheduled` $\to$ `In_Progress` $\to$ `Under_Review` $\to$ `Completed`.

## 3. Item Scanning & Observation Recording
Auditors physically scan asset tags or enter serial numbers. For each item observed, the system records:
- `scanned_tag`: Scanned barcode or alphanumeric asset tag.
- `expected_location_str` vs `found_location_str`: Auto-detects unrecorded relocations.
- `expected_custodian_id` vs `found_custodian_id`: Highlights custodian discrepancies.
- `condition_found`: Assesses state (`Good`, `Fair`, `Damaged`, `Obsolete`).
- `verification_outcome`:
  - `Verified`: Physically located at expected location and in acceptable condition.
  - `Location_Mismatch`: Located in an unexpected room or wing.
  - `Condition_Mismatch`: Condition impaired or damaged compared to register records.
  - `Missing`: Not physically observed during audit session.
  - `Unregistered_Found`: Asset exists physically but lacks registration in HMS.

## 4. Invariant: Zero Record Deletion on Audit Discrepancies
When an asset is marked as `Missing`, `Damaged`, or `Location_Mismatch`:
- **The asset database record is NEVER deleted or purged.**
- In case of damage, `fixed_assets.asset_condition` is updated to reflect the impaired state, preserving complete asset history, depreciation schedules, and historical capitalization journals.
- In case of missing items, an incident record is flagged for investigation (`asset_incidents`), and an audit discrepancy report is generated for institutional leadership.
