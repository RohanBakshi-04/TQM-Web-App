# Lost & Found User Guide (Residents, Employees & Staff)
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 30 / Module 4.15*

---

## 1. Reporting Lost Belongings (Residents & Staff)

If you have misplaced an item on hostel premises or around campus:
1. Log in to your Student or Employee Portal.
2. Navigate to **Services > Lost & Found > Report Lost Item**.
3. Select the appropriate category (e.g. *Mobile Phones*, *Wallets*, *Watches*, *Keys*).
4. Enter detailed item information:
   - Make / Model / Brand (e.g. *Apple iPhone 14 Pro*)
   - Primary colour (e.g. *Space Black*)
   - Distinguishing characteristics known only to you (scratches, stickers, custom engraving)
   - Date, approximate time, and last known location (e.g. *Block A 2nd Floor Common Room*)
5. Submit the report. You will receive an official report reference (e.g. `LOST-2026-A1B2C3`).
6. The system automatically searches for existing or incoming found items and alerts you when a potential match is identified.

---

## 2. Browsing Found Items & Claim Submission

1. Open **Services > Lost & Found > Found Items Directory**.
2. Browse active found belongings. Note that sensitive identifying marks and serial numbers are masked to prevent fraudulent claims.
3. If you spot an item resembling your lost property:
   - Click **Claim This Item**.
   - Provide your ownership description and confidential details (e.g. *Phone passcode, lock screen picture, contents of wallet, purchase receipt link*).
   - Submit claim (`CLM-2026-XXXXXX`).
4. A hostel warden or security administrator will verify your evidence against the physical item in custody.

---

## 3. Registering Found Belongings (Good Samaritans & Staff)

When an unattended belonging is found:
1. Hand over the item to the Hostel Security Desk or Warden Office immediately.
2. Staff records the found item details (`POST /api/v1/lost-found/found-items`), tags the item with a generated QR code, and deposits it in a designated storage locker.
3. The finder's details are noted for appreciation or return if unclaimed.

---

## 4. Collecting an Approved Item

1. Upon claim approval, an in-app notification schedules an in-person handover.
2. Present a valid government or institutional photo ID (Student ID, Aadhaar, Passport).
3. The releasing officer inspects the item condition with you, records your ID, and generates an official Handover Release Receipt (`RCP-LF-2026-XXXX`).
4. Both parties digitally confirm receipt.
