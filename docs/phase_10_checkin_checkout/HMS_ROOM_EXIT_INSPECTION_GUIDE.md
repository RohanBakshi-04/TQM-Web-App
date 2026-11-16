# HMS Room Exit Physical Inspection & Damage Assessment Guide

## 1. Inspection Purpose & Role
Prior to releasing any bed or issuing a No-Dues Certificate, a physical room inspection must be conducted by the Hostel Warden, Caretaker, or Maintenance Supervisor. This inspection establishes whether property loss or damage occurred during the residency period.

## 2. Inspection Identification & Standards
Every inspection generates a unique audit reference:
`HMS-EXI-YYYYMM-XXXXXX` (e.g., `HMS-EXI-202611-949AE8`).

### Evaluation Criteria
- **Overall Condition**: `No Damage`, `Normal Wear and Tear`, `Damage Requiring Repair`, `Missing Property`, `Cleaning Required`.
- **Furniture Condition**: Bed frame, study table, ergonomic chair, wardrobe doors.
- **Electrical Condition**: LED fixtures, switches, ceiling fan, power sockets, MCB switches.
- **Civil & Sanitary**: Washroom taps, flush tank, window latches, door locks, mirror.
- **Cleanliness Status**: `Clean`, `Satisfactory`, `Needs Deep Cleaning`.
- **Key Surrender**: Room door key, wardrobe lock key (Boolean flag `keys_returned`).

## 3. Damage Recovery Billing
If damage is detected (`damage_detected = True`):
1. Inspector records damage description and estimated charge in INR/paise.
2. Approved damage charge is committed to `checkout_exit_inspections.approved_charge_paise`.
3. An automated invoice is appended to the resident's ledger or deducted from caution deposit.
