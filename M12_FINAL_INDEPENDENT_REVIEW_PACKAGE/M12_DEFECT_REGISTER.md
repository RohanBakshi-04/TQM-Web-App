# M1.2 — DEFECT REGISTER & REMEDIATION REPORT
**Milestone:** M1.2 — Institutional Governance & Administrative Management  
**Branch:** `feature/m12-institutional-governance`  
**Current Checkpoint:** `acaa131`  
**Quality Policy:** TQM Zero Defect Standard — Complete Remediation & Regression Closure

---

## 1. Defect Summary Log

All six defects identified across independent audits and review cycles were root-caused, repaired in application and test code, and certified via dedicated regression tests. Zero known defects remain open.

```mermaid
pie title Defect Severity Distribution
    "High Severity" : 2
    "Medium Severity" : 3
    "Low / Cosmetic" : 1
```

---

## 2. Detailed Itemization of Discovered & Resolved Defects

### DEF-01: Incomplete Policy Lifecycle State Transitions (Reject & Supersede)
- **Severity:** High
- **Category:** Business Logic & State Machine Completeness
- **Symptom:** The governance service lacked dedicated endpoints for rejecting submitted policies back to `Draft` and superseding active policies with newer revisions.
- **Root Cause:** Rejection was conflated with deletion, and supersession was performed informally without linking `superseded_by_policy_id`.
- **Remediation:**
  1. Added `reject_policy()` in `GovernanceService` and route `POST /api/v1/governance/policies/{id}/reject`, requiring mandatory reviewer notes.
  2. Added `supersede_policy()` in `GovernanceService` and route `POST /api/v1/governance/policies/{id}/supersede`, linking `superseded_by_policy_id`.
  3. Added full audit log dispatch for `GOVERNANCE_POLICY_REJECTED` and `GOVERNANCE_POLICY_SUPERSEDED`.
- **Verification Proof:** Test case `test_10_advanced_policy_lifecycle_and_concurrent_maker_checker` in `test_m12_governance_service_and_api.py`.

---

### DEF-02: Missing Field in `PolicyResponse` DTO
- **Severity:** Medium
- **Category:** Schema & DTO Contract
- **Symptom:** `KeyError: 'superseded_by_policy_id'` occurred when asserting client response after superseding a policy.
- **Root Cause:** Column `superseded_by_policy_id` existed in table `governance_policies` but was omitted from the Pydantic `PolicyResponse` schema in `backend/app/models/governance_dto.py`.
- **Remediation:** Added `superseded_by_policy_id: Optional[int] = None` to `PolicyResponse` model.
- **Verification Proof:** Verified via `test_10` assertions on `resp.json()["superseded_by_policy_id"]`.

---

### DEF-03: Missing Frontend Governance Subtabs (Configs & Notices)
- **Severity:** Medium
- **Category:** Frontend UI / UX
- **Symptom:** Governance console in `frontend/index.html` lacked dedicated navigation tabs and view panels for 4-tier configuration cascade and institutional notices.
- **Root Cause:** The frontend template previously included tabs only for hierarchy, staff, policies, calendar, and inspections.
- **Remediation:**
  1. Added `<button @click="govSubTab = 'configs'">Configs (4-Tier)</button>` and `<button @click="govSubTab = 'notices'">Institutional Notices</button>` to subtab bar.
  2. Added container panels `x-show="govSubTab === 'configs'"` and `x-show="govSubTab === 'notices'"` rendering effective inheritance rules and active notice cards.
- **Verification Proof:** Playwright test `test_11_m12_governance_and_administration` successfully switches to and asserts both tabs in real browser execution.

---

### DEF-04: Notice Schema Enum Formatting Mismatch in Test Payload
- **Severity:** Low
- **Category:** Validation & Automated Testing
- **Symptom:** `POST /api/v1/announcements` returned `422 Unprocessable Entity` in test 11.
- **Root Cause:** Test payload supplied `category="Maintenance"` and `target_audience="Students Only"`, which violated Pydantic regex patterns (`Maintenance Notice` and `Hostel Residents`/`All Students`).
- **Remediation:** Corrected test input to valid institutional category and audience enums conforming to `AnnouncementCreate`.
- **Verification Proof:** `test_11_institutional_notices_full_lifecycle` completed with HTTP 201 Created and full acknowledgement tracking.

---

### DEF-05: Documentation Discrepancy on SoD Table vs Rule
- **Severity:** Low
- **Category:** Documentation & Architectural Transparency
- **Symptom:** Preliminary reports referenced `governance_sod_rules`, creating confusion as to whether 8 or 9 tables were introduced by Migration 025.
- **Root Cause:** Descriptive nomenclature in report referred to the rule as a table. Migration 025 creates exactly 8 physical tables and inserts rule `SOD_POLICY_MAKER_CHECKER` into pre-existing table `separation_of_duties_rules`.
- **Remediation:** Formally documented table inventory and clarified rule insertion in `M12_MIGRATION_025_SCHEMA_PRESERVATION.md`.
- **Verification Proof:** Database inspection confirmed 95 user tables (87 + 8) and zero table omissions.

---

### DEF-06: Formalization of `Under_Review` State & `Published` Operational Alias
- **Severity:** Medium
- **Category:** State Machine Completeness & Schema Alignment
- **Symptom:** The `Under_Review` state existed in SQLite `CHECK` constraints but lacked a dedicated service transition method; `Published` existed as an alias for `Active` without explicit dual-status support in supersession logic.
- **Root Cause:** Service methods lacked `start_review()`, and `supersede_policy()` restricted status strictly to `"Active"`.
- **Remediation:**
  1. Added `GovernanceService.start_review()` and route `POST /api/v1/governance/policies/{id}/review`, setting `status = 'Under_Review'` and `reviewer_user_id`.
  2. Enforced SoD rule: author cannot claim review of their own policy.
  3. Updated `supersede_policy()` to accept `status IN ('Active', 'Published')`.
  4. Updated `get_governance_summary()` to query `status IN ('Active', 'Published')`.
- **Verification Proof:** Test case `test_13_policy_under_review_and_full_lifecycle_state_machine` in `test_m12_governance_service_and_api.py`.

---

## 3. Remediation Status Summary

| Defect ID | Description | Severity | Fix State | Regression Test |
| :---: | :--- | :---: | :---: | :--- |
| **DEF-01** | Missing policy rejection and supersession endpoints | High | **RESOLVED** | `test_10` |
| **DEF-02** | Omission of `superseded_by_policy_id` in DTO | Medium | **RESOLVED** | `test_10` |
| **DEF-03** | Missing Configs & Notices tabs in UI | Medium | **RESOLVED** | Playwright `test_11` |
| **DEF-04** | Notice category/audience regex mismatch | Low | **RESOLVED** | `test_11` |
| **DEF-05** | SoD table vs rule documentation ambiguity | Low | **RESOLVED** | Migration check |
| **DEF-06** | Formalization of `Under_Review` & `Published` alias | Medium | **RESOLVED** | `test_13` |

---

## 4. Sign-Off Verdict

**STATUS: 100% DEFECTS RESOLVED**  
Zero unresolved defects remain in the codebase. All fixes have been integrated with passing regression tests.
