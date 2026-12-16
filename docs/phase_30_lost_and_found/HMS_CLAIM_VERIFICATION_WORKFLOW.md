# Claim Verification & Dispute Resolution Workflow
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 30 / Module 4.15*

---

## 1. Ownership Claim Verification Workflow

```
             +-----------------------------------------+
             |       Claimant Submits Claim            |
             | (Ownership description & secret details)|
             +--------------------+--------------------+
                                  |
                                  v
             +--------------------+--------------------+
             |        Staff Review & Verification      |
             |  - Cross-check secret details           |
             |  - Compare invoice serial numbers       |
             |  - Review lock-screen password proof    |
             +--------------------+--------------------+
                                  |
             +--------------------+--------------------+
             |                                         |
             v (Verified Authentic)                    v (Insufficient / Mismatch)
    +--------+---------+                     +---------+---------+
    | Check for other  |                     |  Reject or Request|
    | active claims    |                     |  Additional Proof |
    +--------+---------+                     +-------------------+
             |
             +-----------------------------------+
             |                                   |
             v (Single claimant)                 v (Multiple claimants)
   +---------+---------+                +--------+---------+
   |  Status: Approved |                | Status: Disputed |
   |  Schedule Handover|                | Freeze Item      |
   +-------------------+                +--------+---------+
                                                 |
                                                 v
                                        +--------+---------+
                                        | Investigating    |
                                        | Officer Inquest  |
                                        | & Award Decision |
                                        +------------------+
```

---

## 2. Maker-Checker Segregation of Duties

To eliminate insider theft and fraudulent claims:
- No staff member, warden, or student may approve their own claim ($u_{\text{claimant}} \neq u_{\text{verifier}}$).
- Attempts to self-approve result in immediate `HTTP 403 Forbidden` with an audit alert logged.

---

## 3. Disputed Ownership Resolution Protocol

When two or more individuals claim the same belonging:
1. System flags the item as `Disputed`. Handover is strictly locked.
2. An investigating officer is assigned (`investigating_officer_id`).
3. Evidence gathering:
   - Retail invoices with matching date and IMEI/Serial.
   - Cloud account proof (e.g. *Find My Device* active link).
   - In-person unlock verification under surveillance camera observation.
4. Formal resolution recorded in `item_disputes`, awarding item to verified owner and rejecting false claim.
