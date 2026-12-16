# Parent / Guardian Approval Workflow Guide
**Milestone:** Phase 32 / 60 — Student Movement, Gate Pass & Curfew Management  
**Quality Goal:** Q05 — Multi-Stakeholder Transparency & Guardian Verification  

---

## 1. Guardian Consent Requirements

Under institutional safeguarding policies, extended and overnight leaves mandate explicit parental/guardian consent before administrative outpasses are generated:
- **Overnight Leave** (`OVERNIGHT_LEAVE`) — Mandatory Guardian Consent
- **Home Leave** (`HOME_LEAVE`) — Mandatory Guardian Consent
- **Weekend Leave** (`WEEKEND_LEAVE`) — Mandatory Guardian Consent
- **Emergency Leave** (`EMERGENCY_LEAVE`) — Expedited Warden override permitted, with post-facto consent logging.

---

## 2. Consent Acquisition Protocol

1. **Movement Request Creation**:
   When a student submits a request in an overnight category:
   - `guardian_consent_required` is set to `1`.
   - `guardian_consent_status` is initialized to `Pending`.
   - `approval_status` is held at `Pending_Approval`.
2. **Guardian Notification**:
   Automated notification dispatch triggers an SMS / Email alert containing:
   - Student full name and room assignment
   - Planned departure date and return date
   - Stated destination, purpose, and emergency contact phone
   - Actionable consent link with secure authorization token.
3. **Guardian Portal Decision**:
   The parent/guardian signs in or opens the authenticated verification view:
   - Endpoint: `POST /api/v1/movement/requests/{id}/guardian-consent`
   - Decision options: `Approved` or `Rejected`
   - Mandatory remarks field (e.g., "Approved by mother for sibling wedding").
4. **Warden Gating Rule**:
   - Wardens attempting to approve a request where `guardian_consent_required = 1` and `guardian_consent_status != 'Approved'` receive `400 Bad Request: "Parental Approval Required: Guardian consent status is 'Pending'. Guardian approval must be recorded first."`
   - System exception: Institutional Super Administrators (`super_admin`) hold emergency override authority to approve life-safety departures.
