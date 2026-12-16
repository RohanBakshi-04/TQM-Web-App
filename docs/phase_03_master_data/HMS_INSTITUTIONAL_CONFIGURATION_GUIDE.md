# HMS Enterprise Edition — Institutional Configuration Engine Guide
**Document Reference:** `docs/phase_03_master_data/HMS_INSTITUTIONAL_CONFIGURATION_GUIDE.md`  
**Phase:** 03 of 60 — Master Data Management & Institutional Configuration Engine  
**Classification:** Enterprise System Architecture & Configuration Standard  
**System Version:** HMS Enterprise Edition 2.4.0  

---

## 1. Executive Summary

Enterprise-grade residential systems must adapt to variable institutional policies across different campuses, academic terms, and jurisdictional requirements without code deployments. The **HMS Institutional Configuration Engine** unifies all system parameters, operational thresholds, financial business rules, and security policies into a centralized, dynamically hot-reloadable configuration store.

All settings are validated against strict JSON and primitive type schemas, persisted in WAL-backed SQLite tables, versioned across changes, and cached in application memory for sub-millisecond retrieval.

---

## 2. Configuration Storage Architecture

HMS maintains a dual-layer configuration topology:

```
+--------------------------------------------------------------------------------------------------+
|                                CONFIGURATION RESOLUTION HIERARCHY                                |
|                                                                                                  |
|   Tier 1: Environment Variables (.env / .env.local)                                              |
|           (Highest Precedence: Database path, Master encryption keys, JWT secrets)              |
|                                         |                                                        |
|                                         v                                                        |
|   Tier 2: WAL-Backed Database Settings (`system_settings` / `institutional_configs`)             |
|           (Dynamic Operational Settings: Curfews, Attendance deadlines, Late fine fees)          |
|                                         |                                                        |
|                                         v                                                        |
|   Tier 3: Built-In Application Defaults (Pydantic SystemSettingsDefaults)                        |
|           (Fail-Safe Fallbacks: SLA deadlines, Pagination limits, Session timeouts)             |
+--------------------------------------------------------------------------------------------------+
```

### 2.1 Database Schema Reference
- **`system_settings` Table:**
  - `setting_key` (TEXT PRIMARY KEY): Unique namespaced key (e.g., `curfew_time_boys`, `tax_percentage`).
  - `setting_value` (TEXT NOT NULL): Serialized value string or JSON object.
  - `setting_category` (TEXT NOT NULL): Domain grouping.
  - `description` (TEXT): Administrative usage guideline.
  - `is_encrypted` (INTEGER DEFAULT 0): Flags sensitive credential values.
  - `updated_at` (DATETIME): Timestamp of last modification.
- **`system_settings_history` Table:**
  - Immutable audit trail capturing `old_value`, `new_value`, `changed_by_user_id`, `change_reason`, and `timestamp`.

---

## 3. Configuration Domain Categories

| Category | Typical Keys | Description & Operational Impact |
| :--- | :--- | :--- |
| **`general`** | `institution_name`, `system_logo_url`, `support_email` | Institutional branding and global contact points. |
| **`localization`** | `timezone`, `currency_code`, `date_format` | Sets institutional timezone (`Asia/Kolkata`), currency (`INR`), and date format. |
| **`finance`** | `late_fee_per_day`, `tax_percentage`, `fee_grace_period_days` | Automated billing rules, late penalties, and tax calculation formulas. |
| **`academic`** | `default_academic_year`, `semester_duration_months` | Active academic term boundaries and enrollment windows. |
| **`admission`** | `auto_approve_registrations`, `require_guardian_consent` | Workflow toggles for student onboarding and verification. |
| **`allocation`** | `allow_cross_gender_allocation`, `max_bed_occupancy_hard_limit` | Poka-Yoke room allocation constraints preventing policy breaches. |
| **`attendance`** | `curfew_time_boys`, `curfew_time_girls`, `roll_call_cutoff` | Night check-in deadlines and automated absence flagging. |
| **`leave`** | `max_outpass_hours`, `warden_approval_threshold_days` | Automatic parent notification rules and warden review tiers. |
| **`visitor`** | `visiting_hours_start`, `visiting_hours_end`, `require_photo_id` | Gate security rules and visitor pass validity windows. |
| **`notification`** | `enable_sms_alerts`, `enable_email_receipts`, `push_service_worker` | Event notification channels and background worker dispatching. |
| **`security`** | `session_timeout_minutes`, `max_login_attempts`, `mfa_enforced` | Authentication policies, brute-force locks, and session expiration. |

---

## 4. Runtime Validation & Type Enforcement

To eliminate configuration drift and run-time crashes, settings are strictly validated upon submission via Pydantic validators:

1. **Time Strings:** Must adhere to 24-hour military format (`^([01]\d|2[0-3]):[0-5]\d$`).
2. **Monetary Amounts:** Non-negative numeric values; currency codes must match ISO-4217 (`INR`, `USD`).
3. **Percentages:** Constrained between `0.00` and `100.00`.
4. **Booleans:** Canonicalized to `true`/`false` (`1`/`0`).
5. **JSON Payloads:** Must parse cleanly as valid schema-compliant JSON dictionaries.

---

## 5. Dynamic Configuration API Endpoints

The configuration engine exposes secure administrative endpoints:
- `GET /api/v1/admin/settings`: Retrieves all configured settings, optionally filtered by `?category=...`.
- `PUT /api/v1/admin/settings`: Atomically applies a batch of key-value pairs with audit attribution and change reason.
- `GET /api/v1/admin/settings/history`: Returns the chronological change ledger with pre- and post-values.

---

## 6. Zero-Downtime Hot Reloading

When settings are modified via `/api/v1/admin/settings`:
1. The updates are committed within a single database transaction.
2. The change log is written to `system_settings_history`.
3. The in-memory cache is invalidated atomically.
4. Subsequent requests in the same application process immediately reflect new business rules without server restarts.
