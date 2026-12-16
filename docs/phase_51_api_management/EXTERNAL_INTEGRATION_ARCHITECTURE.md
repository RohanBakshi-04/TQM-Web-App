# External Integration Architecture & Adapter Framework

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Standard:** Extensible Adapters, Loose Coupling & Circuit Breaker Fault Isolation

---

### 1. Architectural Philosophy

HMS avoids hardcoding third-party API dependencies into business domain services. Instead, external communications are routed through an extensible Adapter Registry:

```mermaid
flowchart TD
    APP[HMS Business Core Services] --> DISPATCH[Central Adapter Dispatcher]
    
    subgraph Circuit Breaker Protection
        DISPATCH --> CB{Circuit State?}
        CB -- OPEN --> FAST_FAIL[Reject Request HTTP 503 / Circuit Open]
        CB -- CLOSED / HALF_OPEN --> EXEC[Execute Domain Adapter]
    end

    subgraph 5 Standard Adapter Categories
        EXEC --> C1[1. Communication: SendGrid, Twilio, FCM]
        EXEC --> C2[2. Payments: Razorpay UPI, Cashfree Gateway]
        EXEC --> C3[3. Identity: SAML 2.0 SSO, Campus LDAP]
        EXEC --> C4[4. Hardware: ZKTeco Turnstile, QR Scanner, CCTV, GPS]
        EXEC --> C5[5. Institutional: Banner SIS, SAP ERP, Moodle LMS]
    end

    EXEC --> LOG[integration_sync_logs: Duration, Payload, State]
```

---

### 2. Standard Integration Catalog (14 Seeded Adapters)

All 14 standard integration adapters are classified into real vs mock-ready states:

| Integration Code | Category | Provider Name | Operational Purpose | Configuration Status |
| :--- | :--- | :--- | :--- | :--- |
| `INT-COMM-EMAIL-01` | Communication | SendGrid / SMTP | Transaction receipts & parent notices | **Configured (Active / Sandbox)** |
| `INT-COMM-SMS-01` | Communication | Twilio SMS | Urgent curfew & security alerts | **Unconfigured (Mock Ready)** |
| `INT-COMM-PUSH-01` | Communication | Firebase FCM | Native mobile push notices | **Unconfigured (Mock Ready)** |
| `INT-PAY-UPI-01` | Payments | Razorpay UPI / NPCI | Dynamic QR fee collection | **Configured (Active / Sandbox)** |
| `INT-PAY-GATEWAY-01` | Payments | Cashfree Payments | NetBanking & card fee orders | **Configured (Active / Sandbox)** |
| `INT-ID-SSO-01` | Identity | SAML 2.0 / Shibboleth | Campus federated single sign-on | **Unconfigured (Mock Ready)** |
| `INT-ID-LDAP-01` | Identity | Active Directory | Staff & warden directory sync | **Unconfigured (Mock Ready)** |
| `INT-HW-BIOMETRIC-01`| Hardware | ZKTeco Push Protocol | Facial / fingerprint turnstiles | **Configured (Active / Sandbox)** |
| `INT-HW-QR-01` | Hardware | HMS Dynamic QR | Gate security outpass scanner | **Configured (Active / Sandbox)** |
| `INT-HW-CCTV-01` | Hardware | Hikvision / RTSP | ANPR vehicle plate recognition | **Unconfigured (Mock Ready)** |
| `INT-HW-GPS-01` | Hardware | Teltonika Telematics | Campus shuttle fleet telemetry | **Unconfigured (Mock Ready)** |
| `INT-INST-SIS-01` | Institutional | Ellucian Banner SIS | Student enrollment & academic data| **Configured (Active / Sandbox)** |
| `INT-INST-ERP-01` | Institutional | SAP S/4HANA / Tally | General ledger journal sync | **Unconfigured (Mock Ready)** |
| `INT-INST-LMS-01` | Institutional | Moodle LTI 1.3 | Curfew study exemption sync | **Unconfigured (Mock Ready)** |

---

### 3. Circuit Breaker Mechanics

To prevent network timeouts or failing external providers from degrading core hostel operations:
1. **Failure Threshold**: If an integration fails 5 consecutive times, its state transitions to `OPEN`.
2. **Fast-Failing**: Calls to an `OPEN` circuit immediately return an error without blocking worker threads or holding database locks.
3. **Recovery Window**: After 60 seconds, the circuit transitions to `HALF_OPEN`, allowing a canary probe request.
4. **Resolution**: If the canary request succeeds, the circuit resets to `CLOSED` and failure counters are cleared.
