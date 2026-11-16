# HMS Multi-Department Clearance Engine Workflow

## 1. Architectural Architecture
To guarantee complete zero-defect departures, the HMS Multi-Department Clearance Engine automatically partitions clearance sign-offs across 6 statutory departments upon check-out initiation:
1. `Hostel Administration`: Room key surrender, resident conduct, warden sign-off.
2. `Finance and Accounts`: Fee invoices, mess dues, fine balances, security deposit refund approval.
3. `Inventory and Assets`: Furniture inventory, wardrobe keys, study table fixtures.
4. `Library`: Book returns, journal checkouts, overdue reading materials.
5. `IT Administration`: Wi-Fi credentials revocation, institutional equipment returns.
6. `Security`: Gate pass reconciliation, biometrics de-registration, vehicle sticker return.

## 2. Clearance Status Matrix
Each department record in `checkout_departmental_clearances` maintains one of the following states:
- `Pending`: Intake awaiting departmental officer evaluation.
- `Under Review`: Department officer reviewing physical inventory or ledger records.
- `Blocked`: Outstanding liabilities, unreturned books, or damages pending.
- `Cleared`: All departmental requirements satisfied without reservation.
- `Rejected`: Clearance declined due to serious irregularity or legal notice.
- `Waived`: Clearance excused under authorized executive prerogative.

## 3. Strict Poka-Yoke Final Check-Out Guard
The check-out execution engine (`POST /api/v1/clearance/checkouts/{id}/execute`) enforces an automated safety gate:
If ANY mandatory department clearance has a status other than `Cleared` or `Waived`, the system immediately rejects the transaction with HTTP 400 Bad Request:
`Cannot execute final check-out. Outstanding clearances remain pending: [Department List].`

## 4. Executive Waiver Protocol
In extenuating circumstances (e.g., medical emergency, exchange scholar transfer), high-privilege administrators may waive a clearance.
- **Enforcement**: Providing a substantive `waiver_justification` is strictly mandatory.
- **Defect Prevention**: Attempting to set `status = 'Waived'` without a non-empty `waiver_justification` triggers immediate HTTP 400 rejection:
`Mandatory justification is required to waive departmental clearance.`
