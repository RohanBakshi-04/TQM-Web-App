# Centralized Notification Engine: RBAC Matrix

**Matrix Reference**: RBAC-MAT-M421  
**Module**: Centralized Notification Engine  

---

## 1. Granular Permission Mapping

| Permission Code | Description | Super Admin | Warden | Student | Parent/Guardian | Security Guard |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `notif:dispatch:send` | Dispatch transactional notifications | Yes | Yes | No | No | Yes |
| `notif:view:own` | View own notifications and preferences | Yes | Yes | Yes | Yes | Yes |
| `notif:view:all` | View global notification logs | Yes | Yes | No | No | No |
| `notif:events:manage` | Register and configure events | Yes | No | No | No | No |
| `notif:templates:manage` | Create and version templates | Yes | Yes | No | No | No |
| `notif:queue:manage` | Manage delivery queue and retries | Yes | No | No | No | No |
| `notif:broadcast:manage` | Create and approve bulk broadcasts | Yes | Yes | No | No | No |
| `notif:providers:configure` | Configure SMTP, SMS, FCM credentials| Yes | No | No | No | No |
| `notif:analytics:view` | View notification analytics and metrics| Yes | Yes | No | No | No |
| `notif:audit:view` | Inspect notification audit logs | Yes | No | No | No | No |
