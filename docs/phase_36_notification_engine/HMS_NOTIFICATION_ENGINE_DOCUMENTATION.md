# Centralized Multi-Channel Notification Engine: System Documentation

**Milestone**: Module 4.21 — Centralized Notification Engine: Email, SMS, Push & In-App Notifications (Phase 36)  
**System Architecture**: Enterprise Modular Micro-Kernel / Distributed Event-Driven Broker  
**Quality Compliance**: BBAT104 TQM / ISO 9001:2015 Clause 8.2 & Clause 9.1 / Q05 Sub-10ms UI In-App Notification SLA  
**Platform Version**: v2.4.0 Enterprise Edition  

---

## 1. Executive Summary & Module Purpose

The **Centralized Multi-Channel Notification Engine** delivers an enterprise-grade communications infrastructure that orchestrates notification lifecycle management across four primary channels:
1. **In-App Notifications**: High-speed, persistent alerts stored for user notification centers with sub-10ms read performance, unread counters, and category/priority tagging.
2. **Email Notifications**: Responsive HTML and multipart plain-text transactional emails dispatched via secure SMTP / modern transactional relay adapters.
3. **SMS Alerts**: Concise, regulatory-compliant transactional SMS dispatched via mock telecom SMS gateways with international E.164 phone formatting and length boundaries.
4. **Web Push Notifications**: Real-time push payloads adhering to standard Web Push RFC 8291/8292 specifications targeting service-worker registered PWA clients.

The engine establishes a clean separation between **event generation**, **recipient resolution**, **template rendering**, **channel policy enforcement**, **queueing & retry handling**, and **delivery acknowledgment**.

---

## 2. Architectural Principles & Zero-Defect Standards

1. **Poka-Yoke Idempotency**:
   Every notification dispatch carries an optional or system-generated idempotency key (`idempotency_key`). Repeated submissions of duplicate requests return the original dispatch tracking identifier without double-queuing or multi-charging SMS/Email channels.
2. **Strict User Preference & Quiet Hours Guarding**:
   Users can configure channel toggles (enable/disable email, SMS, push) and scheduled quiet hours (e.g., 22:00 to 07:00). Non-critical notifications are held in `Pending` state and automatically deferred until quiet hours end.
3. **Emergency & Mandatory Event Overrides**:
   Events designated as `Critical` or registered as `is_mandatory = 1` (such as `EMERGENCY_EVACUATION_ALERT` or severe disciplinary summons) strictly bypass quiet-hour deferrals and channel disablements, guaranteeing 100% emergency reachability.
4. **Multilingual Inclusivity (English & Hindi)**:
   The system natively supports English (`en`) and Hindi (`hi` Unicode UTF-8) with automated fallback to English when localized templates are absent.
5. **Secure Masked Credential Storage**:
   Provider API secrets and SMTP passwords are never stored in plaintext. They are encrypted/masked (`••••••••`) before storage in `notification_providers`.

---

## 3. Core Database Tables (Phase 36 Schema additions)

| Table Name | Primary Purpose | Row Constraints / Indexes |
| :--- | :--- | :--- |
| `notification_event_registry` | Canonical catalog of all system events triggering alerts | `event_code` UNIQUE, `source_module`, `default_priority` |
| `notification_templates` | Versioned templates in English & Hindi with `{{var}}` placeholders | `(event_code, channel, language, version)` UNIQUE |
| `user_notification_preferences_v2` | Per-user granular channel toggles and quiet hour windows | `user_id` UNIQUE, FK to `users(id)` |
| `notification_queue` | Durable outbox, queue lifecycle, exponential retry scheduling | `tracking_id` UNIQUE, `idempotency_key` UNIQUE, `status` |
| `bulk_broadcast_campaigns` | Batch announcements with approval gates for > 100 recipients | `campaign_code` UNIQUE, `status`, `requires_approval` |
| `notification_acknowledgments` | Tracking explicit read/action confirmations for mandatory alerts | `(queue_id, user_id)` UNIQUE |
| `scheduled_notification_jobs` | Automated recurring or deferred notification trigger definitions | `job_code` UNIQUE, `cron_expression`, `status` |
| `notification_providers` | Managed configurations for SMTP, SMS, FCM gateways | `provider_name` UNIQUE, `masked_credentials_json` |
| `notification_audit_log` | Immutable append-only audit trail for every notification action | `tracking_id`, `event_type`, `performed_by` |

---

## 4. Operational Invariants Verified

- Total Table Count: **554 Tables** (545 baseline + 9 Phase 36 tables)
- Active Resident Student Cohort: **250 verified residents**
- Bed Inventory: **250 Occupied / 71 Available / 321 Total Capacity**
- Room Inventory: **166 Rooms across 4 Hostels**
- Zero Foreign Key Violations (`PRAGMA foreign_key_check` returns empty)
- SQLite Database Integrity: **ok** (`PRAGMA integrity_check`)
