# PWA Installation & Device Integration Guide

## Overview
The HMS Progressive Web Application provides a native app-like experience across desktop and mobile platforms without requiring distribution through third-party app stores.

---

## 1. Web App Manifest Specifications

The application manifest is hosted at `/manifest.json` with the following parameters:

```json
{
  "id": "/?source=pwa",
  "name": "Hostel Management System - Enterprise Edition",
  "short_name": "HostelFlow",
  "description": "Enterprise-grade Hostel Management and Student Life Platform",
  "start_url": "/?source=pwa",
  "scope": "/",
  "display": "standalone",
  "orientation": "any",
  "theme_color": "#1e293b",
  "background_color": "#0f172a",
  "categories": ["education", "productivity", "management"]
}
```

---

## 2. Platform Installation Procedures

### Chrome / Chromium / Edge (Desktop)
1. Navigate to the HMS URL via HTTPS.
2. An "Install App" button appears in the top navigation bar when the `beforeinstallprompt` event is intercepted.
3. Alternatively, click the install icon in the browser address bar.
4. Click **Install**. The application launches in a standalone window free of browser chrome.

### iOS / iPadOS Safari (Mobile)
1. Open Safari and navigate to the HMS portal.
2. Tap the **Share** button (box with upward arrow).
3. Scroll down and tap **Add to Home Screen**.
4. Confirm name as "HostelFlow" and tap **Add**.
5. Launch the application directly from the Home Screen.

### Android Chrome (Mobile)
1. Open Chrome and navigate to the HMS portal.
2. Tap the in-app **Install App** button or Chrome's three-dot menu -> **Install app**.
3. Tap **Install** to add the WebAPK to your app drawer and home screen.

---

## 3. Quick Action Shortcuts

The application defines 4 immediate operational shortcuts:
1. **Attendance Marking** (`/?action=attendance`): Quick jump for wardens and staff to mark evening roll call.
2. **Maintenance Report** (`/?action=maintenance`): Quick fault logging and inspection checklist.
3. **Outpass Request** (`/?action=outpass`): Student leave and movement request form.
4. **Offline Sync Center** (`/?action=offline-sync`): Status dashboard and conflict management.
