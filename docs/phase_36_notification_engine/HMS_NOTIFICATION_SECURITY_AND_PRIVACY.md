# Centralized Notification Engine: Security, Privacy & Compliance

**Security Reference**: SEC-NOTIF-M421  
**Module**: Centralized Notification Engine  

---

## 1. Information Security & Tenant Privacy

1. **Confidentiality & Tenant Isolation**:
   - Notifications destined for residents of one hostel/institution are isolated by tenant identifiers and role groups.
   - Cross-hostel broadcasts require administrative authorization (`notif:broadcast:manage`).
2. **PII Masking**:
   - Guardian phone numbers and email addresses are resolved strictly from verified student profile records without exposing contact databases to external callers.
3. **Template XSS Prevention**:
   - Strict `html.escape` sanitation eliminates HTML script injection in in-app alerts.
4. **Append-Only Audit Logging**:
   - Every dispatch, retry, preference modification, and template update generates an immutable entry in `notification_audit_log` detailing `performed_by_user_id`, client IP address, and payload parameters.
