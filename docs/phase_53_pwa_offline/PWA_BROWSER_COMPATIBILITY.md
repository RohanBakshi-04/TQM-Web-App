# PWA Browser Compatibility & Responsive Guidelines

## Overview
The HMS PWA is engineered to operate seamlessly across all major evergreen desktop and mobile browsers, ensuring parity between high-resolution monitors and low-end mobile devices.

---

## 1. Browser Support Matrix

| Browser Platform | PWA Installability | Service Worker & Cache | IndexedDB Storage | Background Sync |
| :--- | :--- | :--- | :--- | :--- |
| **Google Chrome (Desktop)** | Full (Native Window) | Supported (`CacheStorage`) | Supported | Supported |
| **Google Chrome (Android)** | Full (WebAPK) | Supported | Supported | Supported |
| **Microsoft Edge (Desktop)** | Full (Windows App) | Supported | Supported | Supported |
| **Apple Safari (macOS)** | Full (Sonoma+ Dock) | Supported | Supported | Fallback to Online Event |
| **Apple Safari (iOS / iPadOS)**| Full (Add to Home) | Supported | Supported | Fallback to Online Event |
| **Mozilla Firefox (Desktop)**| Browser Shortcut | Supported | Supported | Fallback to Online Event |

---

## 2. Responsive UI Design & Viewport Adaptability

- **Breakpoints**:
  - Mobile: `< 640px` (single column, full-width touch cards, sticky bottom action bar).
  - Tablet: `640px - 1024px` (2-column layout, adaptive navigation drawer).
  - Desktop: `> 1024px` (multi-column dashboard, collapsible side menu).
- **Touch Target Sizing**:
  - Buttons and interactive elements maintain a minimum touch target size of `48px x 48px` to satisfy WCAG AA standards for mobile accessibility.
- **Offline UI Affordances**:
  - Live pulse indicator in top header:
    - Green dot: **Online**
    - Amber pulsing dot: **Offline Mode**
  - Pending sync badge counter showing number of unsynced operations.
  - Contextual banner informing user that actions are saved locally.
