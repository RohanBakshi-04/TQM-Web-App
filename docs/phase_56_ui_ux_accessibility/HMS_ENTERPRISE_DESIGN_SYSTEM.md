# HMS Enterprise Design System Specification
**Course**: BBAT104 Fundamentals of TQM | **Module**: 4.41 / Phase 56  
**Quality Goal**: Q05 - Sub-10ms UI/UX Response Time  
**Standards**: WCAG 2.2 Level AA Design Tokens, Semantic Palette, Typography & Component Scale

---

## 1. Design Principles & Foundation

The Hostel Management System Enterprise Design System is built upon four foundational pillars:

1. **Intelligibility**: Information must be immediately legible, hierarchical, and unambiguous across dense operational tables and high-level executive summaries.
2. **Predictability**: Buttons, navigation states, status badges, and input controls follow identical patterns across all 32 stakeholder roles.
3. **Accessibility by Default**: Every color contrast ratio satisfies or exceeds 4.5:1 for body copy and 3:1 for large typography and active interface controls.
4. **Sub-10ms Performance**: Zero external bulky component libraries; styles are compiled through lightweight Tailwind utilities and unified CSS custom properties.

---

## 2. Color Palette & Semantic Tokens

### 2.1 Brand & Neutral Scale
| Token | Hex Value (Light) | Hex Value (Dark) | Usage |
|---|---|---|---|
| `--hms-brand-50` | `#eff6ff` | `rgba(30,58,138,0.2)` | Active background tint, badge background |
| `--hms-brand-500` | `#3b82f6` | `#3b82f6` | Secondary brand accents, sparklines |
| `--hms-brand-600` | `#2563eb` | `#60a5fa` | Primary action buttons, active tab indicators |
| `--hms-brand-700` | `#1d4ed8` | `#1d4ed8` | Button hover state, primary text highlights |
| `--hms-brand-900` | `#1e3a8a` | `#172554` | Header brand mark, hero gradient |
| `--hms-bg` | `#f8fafc` | `#090d16` | Global page viewport background |
| `--hms-surface` | `#ffffff` | `#0f172a` | Card containers, modal backdrops, dropdowns |
| `--hms-surface-alt` | `#f1f5f9` | `#1e293b` | Table headers, secondary buttons, subtle dividers |
| `--hms-border` | `#e2e8f0` | `#334155` | Structural dividers, input borders |
| `--hms-border-focus` | `#2563eb` | `#60a5fa` | Focus ring indicator for keyboard navigation |

### 2.2 Semantic Feedback Palette
| State | Light Token / Bg / Border | Dark Token / Bg / Border | Semantic Purpose |
|---|---|---|---|
| **Success** | `#059669` / `#ecfdf5` / `#a7f3d0` | `#34d399` / `rgba(6,78,59,0.35)` / `#065f46` | Approved, Paid, Available, Resolved, Healthy |
| **Warning** | `#d97706` / `#fffbeb` / `#fde68a` | `#fbbf24` / `rgba(120,53,15,0.35)` / `#78350f` | Pending review, In-Progress, Approaching curfew |
| **Error** | `#dc2626` / `#fef2f2` / `#fecaca` | `#f87171` / `rgba(127,29,29,0.35)` / `#7f1d1d` | Rejected, Overdue invoice, Failed check, Critical SLA |
| **Info** | `#0284c7` / `#f0f9ff` / `#bae6fd` | `#38bdf8` / `rgba(12,74,110,0.35)` / `#0c4a6e` | Announcements, General notifications, System audits |
| **Neutral** | `#475569` / `#f1f5f9` / `#cbd5e1` | `#94a3b8` / `#1e293b` / `#334155` | Vacated, Transferred, Cancelled, Inactive |

---

## 3. Typography Scale

The typographic hierarchy uses the system font stack (`system-ui`, `-apple-system`, `Segoe UI`, `Roboto`) to achieve immediate native font rendering without webfont HTTP roundtrips:

| Class | Font Size | Line Height | Font Weight | Semantic Context |
|---|---|---|---|---|
| `.hms-h1` | `1.75rem` (28px) | `2.25rem` (36px) | 800 (Extrabold) | Section primary hero titles, major portal views |
| `.hms-h2` | `1.375rem` (22px) | `1.875rem` (30px) | 700 (Bold) | Dashboard group headers, modal titles |
| `.hms-h3` | `1.125rem` (18px) | `1.625rem` (26px) | 700 (Bold) | Card titles, subsection headings |
| `.hms-h4` | `0.9375rem` (15px) | `1.375rem` (22px) | 600 (Semibold) | Table section titles, filter toolbar headings |
| `.hms-body` | `0.875rem` (14px) | `1.375rem` (22px) | 400 (Regular) | Primary descriptive prose, form inputs |
| `.hms-label` | `0.8125rem` (13px) | `1.125rem` (18px) | 600 (Semibold) | Form field labels, table headers |
| `.hms-caption`| `0.75rem` (12px) | `1.0rem` (16px) | 500 (Medium) | Meta timestamps, helper text, footnote disclaimers |

---

## 4. Spacing, Elevation & Layout Grid

### 4.1 Spacing Scale
- `xs` (4px / 0.25rem): Gap between badge dot and text, icon offsets.
- `sm` (8px / 0.5rem): Compact button padding, input internal padding.
- `md` (16px / 1.0rem): Card internal padding, form row spacing.
- `lg` (24px / 1.5rem): Dashboard grid gaps, modal dialog padding.
- `xl` (32px / 2.0rem): Workspace section margins, hero card margins.

### 4.2 Elevation Model
- `hms-shadow-sm`: Flat cards, tables, inputs (subtle 1px border + soft ambient drop).
- `hms-shadow-md`: Hovered cards, dropdown flyouts, action buttons.
- `hms-shadow-lg`: Mobile drawer navigation, sticky top headers.
- `hms-shadow-xl`: Modal dialogs, toast container overlays.

---

## 5. Standard Component Specifications

### 5.1 Buttons (`.hms-btn`)
- **Primary**: Background `#2563eb`, Text `#ffffff`, Radius `0.75rem`, Hover `#1d4ed8`.
- **Secondary**: Background `#f1f5f9` (Dark `#1e293b`), Border `#e2e8f0` (Dark `#334155`), Text `#0f172a`.
- **Danger**: Background `#dc2626`, Text `#ffffff`, Hover `#b91c1c`.
- **Outline**: Background `transparent`, Border `#3b82f6`, Text `#2563eb`.
- **Ghost**: Background `transparent`, Hover `#f1f5f9`, Text `#475569`.
- **Disabled**: Opacity `0.55`, Pointer events `none`, Cursor `not-allowed`.

### 5.2 Form Inputs (`.hms-input`, `.hms-select`, `.hms-textarea`)
- Border `1px solid var(--hms-border)`, Radius `0.75rem`, Padding `0.5rem 0.75rem`.
- Focus State: Outline `none`, Border `var(--hms-border-focus)`, Box Shadow `0 0 0 3px rgba(37,99,235,0.15)`.
- Invalid State (`aria-invalid="true"`): Border `#dc2626`, Box Shadow `0 0 0 2px rgba(220,38,38,0.15)`.

### 5.3 Data Tables (`.hms-table`, `.hms-th`, `.hms-td`)
- Container: Rounded `1rem`, Border `1px solid var(--hms-border)`, Background `var(--hms-surface)`.
- Headers: Background `var(--hms-surface-alt)`, Uppercase `0.6875rem`, Text `var(--hms-text-muted)`.
- Rows: Padding `0.75rem 1rem`, Border bottom `1px solid var(--hms-border)`, Hover `var(--hms-surface-alt)`.

---

## 6. Maintenance & Governance

The design system is maintained centrally in `frontend/css/styles.css` and `frontend/js/components.js`. Any future UI component added to the HMS platform must strictly inherit from these CSS custom properties and helper functions, preserving design integrity and Sub-10ms performance.
