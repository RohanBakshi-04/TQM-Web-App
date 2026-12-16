# HMS Corrective and Preventive Action (CAPA) Guide

## 1. CAPA Framework & Quality Objectives
In accordance with TQM quality standards, every significant security incident or high-risk evaluation must result in accountable, verifiable corrective or preventive actions (`incident_capa_records`).

---

## 2. Action Types & Root Cause Analysis
- **Corrective Action**: Eliminates the root cause of an already materialized incident (e.g., replacing burned circuit breakers, re-keying locks).
- **Preventive Action**: Proactively eliminates potential hazards identified during investigations or risk audits before an incident occurs (e.g., installing automatic hood fire suppressors).
- **Mandatory Root-Cause Analysis**: CAPA records require formal root cause identification (5-Whys, Ishikawa / Fishbone methodology) before proposed work orders can be logged.

---

## 3. Independent Verification & Segregation of Duties
A critical quality failure in enterprise governance is allowing individuals who implement a repair to sign off on their own completion:
- The responsible owner (`responsible_owner_id`) who executed the physical or procedural work CANNOT verify the CAPA.
- Attempting to self-verify returns HTTP `403 Forbidden` (`SoD Violation: The assigned owner of this CAPA cannot perform independent verification`).
- An independent officer (Warden, Chief Security Officer, or Facilities Auditor) must physically inspect and verify implementation evidence before marking status `Verified_Closed`.

---

## 4. Incident Closure Gating
- High and Critical severity incidents CANNOT be formally closed while related CAPAs remain open or pending verification.
- Attempting to close an incident with unresolved CAPAs triggers HTTP `400 Bad Request` with an explicit violation summary.
