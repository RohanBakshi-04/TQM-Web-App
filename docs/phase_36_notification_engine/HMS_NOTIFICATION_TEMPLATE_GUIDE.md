# Centralized Notification Engine: Template Guide & Sanitization

**Guide Reference**: TPL-MAN-M421  
**Module**: Centralized Notification Engine  

---

## 1. Multilingual Support (English & Hindi)

Templates support dual-language representation:
- **English (`en`)**: Default language for institutional and administrative communications.
- **Hindi (`hi`)**: Devanagari script UTF-8 encoded text for domestic students and guardians preferring regional notices.

When a student's preferred language is Hindi, the engine dynamically selects the `hi` template. If a Hindi template is not defined for that event, it transparently falls back to `en`.

---

## 2. Variable Interpolation Syntax

Placeholders inside subjects and body templates use double-curly braces:
`{{variable_name}}`

### Example English Template:
```
Subject: Room Allotment Confirmed - Room {{room_number}}
Body: Dear {{student_name}}, your room allotment for Bed {{bed_number}} in {{hostel_name}} is confirmed.
```

### Example Hindi Template:
```
Subject: कमरा आवंटन पुष्टि - कक्ष {{room_number}}
Body: प्रिय {{student_name}}, छात्रावास {{hostel_name}} में बिस्तर {{bed_number}} के लिए आपका कमरा आवंटन पुष्ट हो गया है।
```

---

## 3. Poka-Yoke XSS Sanitization

To prevent template injection or Cross-Site Scripting (XSS) when rendering alerts in web browsers:
1. Every input variable is escaped using `html.escape(str(val))` before substitution.
2. Unmatched or missing variables are safely extracted and flagged in preview responses without raising uncaught runtime exceptions.
