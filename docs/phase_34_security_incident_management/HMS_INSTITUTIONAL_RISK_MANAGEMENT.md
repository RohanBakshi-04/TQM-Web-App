# HMS Institutional Risk Register & Risk Assessment Framework

## 1. Overview & Risk Governance
The Institutional Risk Management subsystem (`institutional_risk_register`, `risk_assessments`) operationalizes Total Quality Management (TQM) principles by shifting security from reactive firefighting to proactive prevention.

---

## 2. Configurable 5x5 Risk Assessment Matrix
Risks are evaluated using a standardized 5x5 probability-impact matrix:
- **Likelihood (1 to 5)**:
  - 1: Rare
  - 2: Unlikely
  - 3: Possible
  - 4: Likely
  - 5: Almost Certain
- **Impact (1 to 5)**:
  - 1: Negligible
  - 2: Minor
  - 3: Moderate
  - 4: Major
  - 5: Catastrophic
- **Risk Score = Likelihood × Impact (1 to 25)**:
  - `1 to 4`: **Low** (Acceptable; standard operational controls)
  - `5 to 9`: **Medium** (Tolerable; scheduled maintenance and monitoring)
  - `10 to 16`: **High** (Unacceptable; mandatory mitigation plan required)
  - `17 to 25`: **Critical** (Severe institutional hazard; immediate executive action required)

---

## 3. Inherent vs. Residual Risk
- **Inherent Risk**: The unmitigated risk exposure of the campus or hostel facility before applying safeguards.
- **Existing Controls**: Active physical, procedural, or digital protections currently operational.
- **Residual Risk**: The remaining risk exposure after accounting for existing controls and mitigation plans.

---

## 4. Incident-Driven Risk Re-Evaluations
Whenever a security breach, electrical fire, or structural safety failure occurs:
1. Investigators correlate the incident to the relevant risk entry in `institutional_risk_register`.
2. A formal re-assessment is submitted via `/api/v1/security-investigations/risks/{id}/assess`.
3. The system archives the assessment in `risk_assessments` and recalibrates residual scores and tiers.
