# HMS Security Investigation Workspace & Operational Guide

## 1. Investigation Workspace Overview
When an incident is triaged and requires formal investigation, a specialized investigation record (`incident_investigations`) is created under an authorized Lead Investigator.
The workspace manages notes, witness depositions, evidence items, event correlation, and formal findings across a 9-stage workflow.

---

## 2. 9-Stage Structured Investigation Workflow
1. **Stage 1: Initial Assessment & Triage**: Validating incident severity, priority, and jurisdiction.
2. **Stage 2: Investigation Planning**: Formulating scope objectives, deadlines, and secondary team members.
3. **Stage 3: Evidence Collection**: Ingesting physical exhibits, digital files, and cryptographic hashes.
4. **Stage 4: Witness Interviews**: Conducting confidential depositions and transcribing statements.
5. **Stage 5: Event Reconstruction**: Correlating CCTV and physical access control telemetry into a verified timeline.
6. **Stage 6: Findings Preparation**: Documenting formal factual conclusions and preventive recommendations.
7. **Stage 7: Supervisory Review & Approval**: Dual-signoff by Warden / Security Admin (Maker-Checker enforced).
8. **Stage 8: Corrective Action Deployment**: Issuing CAPA work orders to relevant departments.
9. **Stage 9: Case Closure & Legal Archival**: Final closure sign-off with permanent audit retention.

---

## 3. Segregation of Duties (Maker-Checker SoD)
- The Lead Investigator who formulated the findings (`lead_investigator_id`) is strictly prohibited from approving the investigation report (`reviewer_id`).
- Attempting to self-approve returns HTTP `403 Forbidden` (`SoD Violation: The lead investigator cannot approve their own findings`).
- Review decisions include:
  - `Approved`: Investigation validated; case moves to CAPA / Closure.
  - `Revisions_Required`: Returned to investigator with review remarks for supplementary evidence.
  - `Escalated`: Elevated to institutional disciplinary board or statutory authority.

---

## 4. Investigator Notes & Hypotheses
Investigators record contemporaneous working notes in `investigation_notes`:
- Types: `Observation`, `Interview_Note`, `Evidence_Note`, `Hypothesis`, `Supervisory_Remark`.
- Confidentiality flag (`is_confidential`): Allows investigators to record sensitive working hypotheses without exposing them to general report viewers.
