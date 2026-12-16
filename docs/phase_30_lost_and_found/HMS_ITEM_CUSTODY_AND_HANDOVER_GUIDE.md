# Secure Item Custody & Handover Procedures Guide
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 30 / Module 4.15*

---

## 1. Storage & Custody Security Standards

Every found item entering institutional custody must be secured according to risk classification:
- **Common & Clothing**: Stored in clean, ventilated property bins with physical reference tags.
- **Electronics (Laptops, Tablets, Phones)**: Placed in anti-static ESD bags, secured in keycard/PIN-controlled electronic lockers.
- **High-Value & Wallets (Cash, Jewelry, IDs)**: Stored in the institutional master safe under dual-custody access rules.

---

## 2. Chain of Custody & Transfers

Whenever an item is relocated (e.g. from Hostel Security Desk to Central Vault):
1. Both custodians must verify physical item condition.
2. A formal custody transfer is logged (`POST /api/v1/lost-found/custody/transfers`).
3. Records transfer code (`TRF-2026-XXXX`), sender ID, recipient ID, origin location, destination location, condition rating, and transfer reason.
4. An immutable audit record is saved in `lost_found_audit_logs`.

---

## 3. Physical Handover Protocol

Before releasing any item to an approved claimant:
1. **Verification Confirmation**: Ensure claim status is officially `Approved` in the system.
2. **Physical Turnout**: Claimant must appear in person or furnish a written legal power of attorney approved by the Chief Warden.
3. **ID Inspection**: Verify photo ID matches claimant record (`Student_ID`, `Employee_ID`, `Aadhaar`, `Passport`).
4. **Condition Inspection**: Record item condition at release (`Good`, `Pristine`, `Damaged`).
5. **Receipt Generation**: Generate digital acknowledgment hash and issue receipt (`RCP-LF-2026-XXXX`).
6. **Status Transition**: Automatically transitions found item to `Returned` and freezes future claims.
