# Configurable Consent Management Guide
## Hostel Management System (HMS) — Module 4.33

---

### 1. Consent Architecture

Where consent serves as the legal basis for processing, HMS enforces strict compliance standards:
- **Freely Given**: Essential services (room allotment, food dining) are never conditional upon optional consent (e.g., promotional newsletters).
- **Specific & Granular**: Separate opt-ins for distinct processing categories.
- **Informed**: Explicit notice version reference (`notice_version`) linked to the granted consent.
- **Unambiguous**: Positive affirmative action required (e.g., clicking a confirmation or signing an admission portal declaration).
- **Easily Revocable**: Data subjects can withdraw consent at any time through the self-service student/parent portal.

---

### 2. Supported Consent Categories

1. `OPTIONAL_COMMUNICATION`: Discretionary SMS/Email alerts for cultural fests, non-mandatory workshops, and hostel surveys.
2. `BIOMETRIC_ACCESS`: Opt-in facial recognition verification at automated turnstiles (alternative: physical RFID smart card tap).
3. `EMERGENCY_MEDICAL_SHARING`: Pre-authorization to share student medical files with external super-specialty hospitals during acute medical emergencies.
4. `PARENT_NOTIFICATIONS`: Parental notification settings for approved weekend leave departures.
5. `CAREER_PLACEMENT_SHARING`: Authorization to share resident contact information and academic GPA with visiting corporate recruiters.
6. `MEDIA_ALBUM`: Permission to publish student photographs in annual hostel magazines or institutional social media archives.
7. `THIRD_PARTY_SERVICE`: Discretionary integrations with campus laundry or food delivery partners.

---

### 3. Consent Lifecycle Operations

```mermaid
stateDiagram-v2
    [*] --> PENDING: Admission / Portal Onboarding
    PENDING --> ACTIVE: Explicit User Declaration (POST /api/v1/privacy/consents)
    ACTIVE --> WITHDRAWN: Subject Revocation (POST /api/v1/privacy/consents/{code}/withdraw)
    ACTIVE --> EXPIRED: Policy Expiry / Academic Completion
    WITHDRAWN --> ACTIVE: Re-grant Consent
    EXPIRED --> [*]
```

### 4. Withdrawal Protocol & Ripple Effect

When a consent record transitions to `WITHDRAWN`:
1. `privacy_consents.status` is set to `WITHDRAWN`, with `withdrawn_at` timestamp and mandatory user reason.
2. A lifecycle history entry is recorded in `privacy_consent_history`.
3. An immutable audit record is logged to `enterprise_audit_events`.
4. Downstream automated systems (e.g. bulk notification dispatcher) check consent status before including the user in optional dispatches.
