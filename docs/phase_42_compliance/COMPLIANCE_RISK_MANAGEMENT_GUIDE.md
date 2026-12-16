# COMPLIANCE RISK MANAGEMENT GUIDE

**Module Code:** M4.27  
**Audience:** Enterprise Risk Officers, Compliance Committee, Operations Heads  

---

## 1. PURPOSE & METHODOLOGY

Institutional non-compliance carries severe legal, financial, operational, and reputational risks. The **Compliance Risk Subsystem (`compliance_risks`)** applies an objective quantitative risk evaluation model based on standard enterprise risk management (ERM) principles.

---

## 2. THE $5 \times 5$ RISK MATRIX

Risk score is computed deterministically as:
$$\text{Risk Score} = \text{Likelihood} \times \text{Impact}$$

Where Likelihood ($1-5$) and Impact ($1-5$) represent:

| Score Band | Severity Level | Institutional Response |
|:---|:---|:---|
| **$15 - 25$** | **Critical** | Immediate executive notification, priority board escalation, formal CAPA within 48h. |
| **$10 - 14$** | **High** | Action plan required within 7 days, bi-weekly progress review by department head. |
| **$5 - 9$** | **Medium** | Standard mitigation plan, monthly monitoring cycle. |
| **$1 - 4$** | **Low** | Routine operational control, quarterly review. |

---

## 3. INHERENT VS. RESIDUAL RISK

```mermaid
flowchart LR
    IR[Inherent Risk: Likelihood x Impact] --> EC[Existing Operational Controls]
    EC --> PM[Proposed Mitigation Strategy]
    PM --> RR[Residual Risk: Likelihood x Impact]
    RR --> Monitor[Review & Audit History Trail]
```

### 3.1 Inherent Risk
The raw risk score before accounting for controls or corrective interventions.

### 3.2 Residual Risk
The projected or realized risk score after implementing proposed mitigations. The system tracks both inherent and residual scores, demonstrating measurable risk reduction over time.

---

## 4. RISK REGISTER RECORD ATTRIBUTES

- `risk_code`: Unique code (e.g., `RISK-COMP-2026-001`).
- `requirement_id`: Link to the relevant obligation in `compliance_requirements`.
- `risk_title`: Clear risk description.
- `likelihood` & `impact`: Values between $1$ and $5$.
- `inherent_risk_score` & `inherent_risk_level`: Automatically computed.
- `risk_owner_id`: Accountable risk officer.
- `existing_controls`: Current defense barriers.
- `proposed_mitigation`: Strategic remediation plan.
- `target_mitigation_date`: Due date for full mitigation deployment.
- `residual_likelihood` & `residual_impact`: Re-assessed post-mitigation.
- `residual_risk_score` & `residual_risk_level`: Automatically computed.
- `status`: `Open`, `Mitigating`, `Residual_Accepted`, `Closed`.
- `review_history`: Append-only timestamped audit trail of review remarks.

---

## 5. API SPECIFICATIONS

- **List Risks:** `GET /api/v1/compliance/risks?level=High&status=Open`
- **Get Risk:** `GET /api/v1/compliance/risks/{id}`
- **Create Risk:** `POST /api/v1/compliance/risks`
- **Update Risk / Log Review:** `PUT /api/v1/compliance/risks/{id}`
