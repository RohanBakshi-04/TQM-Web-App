# Module 4.13: Equipment Catalog, Issuance & SOD Return Manual
## Enterprise Edition v2.4.0 — Phase 28/60

---

### 1. Equipment Catalog & Asset Inventory

Athletic gear, racquets, balls, protective pads, and weights are tracked in `sports_equipment`.
- Direct linkage to `fixed_assets(id)` for institutional asset register tracking.
- Direct linkage to `inventory_items(id)` for consumable replenishment (e.g., shuttlecocks, tennis balls).
- Condition classification: `New`, `Good`, `Fair`, `Needs_Repair`, `Damaged`, `Under_Maintenance`, `Retired`.

---

### 2. Issuance Workflow

Sports gear is issued to verified resident students or campus employees:
- **API Endpoint**: `POST /api/v1/sports/issuances`
- **Authorized Roles**: `super_admin`, `hostel_admin`, `sports_coordinator`, `warden`
- **Payload**:
  ```json
  {
    "equipment_id": 1,
    "student_id": 1,
    "quantity": 2,
    "condition_at_issue": "Good",
    "expected_return_at": "2026-12-01T20:00:00"
  }
  ```
- **Validation**: Automatically validates that `quantity <= available_quantity` and decrements `available_quantity` atomically.

---

### 3. Separation of Duties (SOD) on Equipment Return

To prevent inventory shrinkage, unverified returns, and uncollected damage fines, the module strictly enforces Separation of Duties:

> [!CAUTION]
> **SOD Enforcement Rule (`SOD_SPORTS_EQUIPMENT_RETURN`)**:
> Resident students (`role == 'student'`) are forbidden from verifying their own equipment returns. Any return attempt by a student user returns **HTTP 403 Forbidden**.
> Verification must be conducted by Sports Staff, Hostel Admin, or Warden.

#### Staff Return Verification Workflow:
- **API Endpoint**: `POST /api/v1/sports/issuances/{id}/return`
- **Payload**:
  ```json
  {
    "return_condition": "Good",
    "damage_notes": "",
    "penalty_fine_paise": 0
  }
  ```
- **Execution**:
  1. Verifies that the returning user is NOT a student.
  2. Updates issuance record with `returned_at`, `return_condition`, `verified_by_staff_id`.
  3. If condition is `Good` or `Fair`, restores `available_quantity`.
  4. If condition is `Damaged` or `Lost`, flags equipment for repair/write-off and records penalty fine in paise against the student ledger.
