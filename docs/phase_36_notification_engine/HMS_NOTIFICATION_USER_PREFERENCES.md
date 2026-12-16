# Centralized Notification Engine: User Preferences V2 & Quiet Hours

**Specification Reference**: PREF-MAN-M421  
**Module**: Centralized Notification Engine  

---

## 1. Granular User Controls

Every student, guardian, and staff member possesses fine-grained notification preference controls stored in `user_notification_preferences_v2`:

- `email_enabled`: Toggle delivery to registered institutional email.
- `sms_enabled`: Toggle delivery of transactional SMS.
- `push_enabled`: Toggle push notifications to mobile browser / PWA.
- `in_app_enabled`: Toggle notification bell alerts (default: `1`).
- `preferred_language`: ISO 639-1 code (`en` or `hi`).
- `quiet_hours_enabled`: Boolean enabling curfew-style mute periods.
- `quiet_hours_start`: 24-hour time string (e.g., `22:00`).
- `quiet_hours_end`: 24-hour time string (e.g., `07:00`).

---

## 2. Quiet Hours Deferral Workflow

When a notification is dispatched:
1. The engine checks `quiet_hours_enabled` for each recipient.
2. If the current server time falls between `quiet_hours_start` and `quiet_hours_end`:
   - Non-critical alerts are placed into `notification_queue` with status `Pending`.
   - The queue processor defers processing until the quiet window elapses.
3. If the event priority is `Critical` or registered as `is_mandatory = 1`:
   - Quiet hours are strictly ignored and delivery proceeds immediately.
