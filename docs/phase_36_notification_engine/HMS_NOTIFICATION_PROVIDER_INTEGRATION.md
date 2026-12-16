# Centralized Notification Engine: Provider Integration Guide

**Integration Reference**: PROV-INT-M421  
**Module**: Centralized Notification Engine  

---

## 1. Supported Adapters & Sandboxes

The notification engine provides clean provider abstraction interfaces:

### A. SMTP / Transactional Email Adapter
- **Provider Type**: `smtp`
- **Supported Integrations**: Standard RFC 5321 SMTP, SendGrid, Amazon SES, Mailgun, Postmark.
- **Sandbox Mode**: `Mock_SMTP_Provider` generates local delivery tokens without establishing external network sockets.

### B. SMS Gateway Adapter
- **Provider Type**: `sms`
- **Supported Integrations**: Twilio, MSG91, Textlocal, Gupshup.
- **Payload Formatting**: Strips non-ASCII characters if single-part SMS (160 GSM chars) or preserves Unicode for multi-part Hindi SMS (70 chars/segment).
- **Sandbox Mode**: `Mock_SMS_Gateway` records simulated SMS dispatch tokens (`MOCK-SMS-XXXXXXXXXXXX`).

### C. Web Push / FCM Adapter
- **Provider Type**: `push`
- **Supported Integrations**: Firebase Cloud Messaging (FCM), Apple Push Notification service (APNs), Standard VAPID Web Push.
- **Payload Schema**: Includes title, body, icon URL, badge, and deep-link click action (`action_url`).
- **Sandbox Mode**: `Mock_WebPush_Gateway` simulates push ticket receipt (`MOCK-FCM-XXXXXXXXXXXX`).

---

## 2. Secure Credential Masking

When configuring providers via `POST /api/v1/notifications/providers`:
1. Sensitive fields (`api_key`, `password`, `auth_token`, `secret`) are masked into `masked_credentials_json` using SHA-256 obscured asterisks: `••••••••••••`.
2. Plaintext secrets are never returned over REST API responses or written to audit logs.
