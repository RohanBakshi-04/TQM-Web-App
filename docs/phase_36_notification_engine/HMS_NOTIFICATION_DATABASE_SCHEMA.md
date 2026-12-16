# Centralized Notification Engine: Database Schema Reference

**Schema Reference**: DB-SCH-M421  
**Migration**: `066_m421_centralized_notification_engine`  
**Total Tables**: 9 new tables (554 cumulative system tables)  

---

## 1. Detailed Schema Definitions

### A. `notification_event_registry`
```sql
CREATE TABLE IF NOT EXISTS notification_event_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_code TEXT NOT NULL UNIQUE,
    event_name TEXT NOT NULL,
    source_module TEXT NOT NULL,
    default_priority TEXT DEFAULT 'Normal' CHECK(default_priority IN ('Low', 'Normal', 'High', 'Critical')),
    allowed_channels TEXT NOT NULL DEFAULT 'in_app,email,sms,push',
    is_mandatory INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### B. `notification_templates`
```sql
CREATE TABLE IF NOT EXISTS notification_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_code TEXT NOT NULL,
    event_code TEXT NOT NULL,
    channel TEXT NOT NULL CHECK(channel IN ('in_app', 'email', 'sms', 'push')),
    language TEXT NOT NULL DEFAULT 'en' CHECK(language IN ('en', 'hi')),
    subject TEXT,
    body_template TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Draft', 'Active', 'Archived')),
    created_by_user_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_code) REFERENCES notification_event_registry(event_code),
    FOREIGN KEY (created_by_user_id) REFERENCES users(id),
    UNIQUE(event_code, channel, language, version)
);
```

### C. `user_notification_preferences_v2`
```sql
CREATE TABLE IF NOT EXISTS user_notification_preferences_v2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    email_enabled INTEGER NOT NULL DEFAULT 1,
    sms_enabled INTEGER NOT NULL DEFAULT 1,
    push_enabled INTEGER NOT NULL DEFAULT 1,
    in_app_enabled INTEGER NOT NULL DEFAULT 1,
    preferred_language TEXT NOT NULL DEFAULT 'en' CHECK(preferred_language IN ('en', 'hi')),
    quiet_hours_enabled INTEGER NOT NULL DEFAULT 0,
    quiet_hours_start TEXT DEFAULT '22:00',
    quiet_hours_end TEXT DEFAULT '07:00',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

### D. `notification_queue`
```sql
CREATE TABLE IF NOT EXISTS notification_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_id TEXT NOT NULL UNIQUE,
    idempotency_key TEXT UNIQUE,
    event_code TEXT NOT NULL,
    recipient_user_id INTEGER NOT NULL,
    channel TEXT NOT NULL CHECK(channel IN ('in_app', 'email', 'sms', 'push')),
    priority TEXT NOT NULL DEFAULT 'Normal' CHECK(priority IN ('Low', 'Normal', 'High', 'Critical')),
    title TEXT NOT NULL,
    message_body TEXT NOT NULL,
    metadata_json TEXT DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'Queued' CHECK(status IN ('Created', 'Pending', 'Queued', 'Processing', 'Submitted', 'Sent', 'Delivered', 'Read', 'Acknowledged', 'Failed', 'Retry_Scheduled', 'Dead_Letter', 'Cancelled')),
    scheduled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 5,
    last_attempt_at TIMESTAMP,
    provider_name TEXT,
    provider_response_id TEXT,
    failure_reason TEXT,
    delivered_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_code) REFERENCES notification_event_registry(event_code),
    FOREIGN KEY (recipient_user_id) REFERENCES users(id)
);
```
