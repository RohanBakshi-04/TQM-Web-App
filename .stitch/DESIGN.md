# Design System: University Residential Ledger
**Stitch Project ID:** 3865357326723072554

## 1. Visual Theme & Atmosphere
An editorial, architectural administrative workspace built for university residential offices. Rather than futuristic dark-neon "command centers" or bubbly rounded SaaS cards, the interface takes cues from academic ledgers, architectural floor plans, and disciplined institutional software (Linear, Stripe Ledger, Oxford registrar desks). Surfaces remain calm, high-contrast, and tactile, prioritizing legibility and spatial hierarchy over decorative effects.
- **Density:** Daily Operations Balanced (6/10) — tighter vertical rhythm in data tables, generous whitespace on landing and onboarding views.
- **Variance:** Controlled Editorial Asymmetry (5/10) — split editorial mastheads and weighted 2-column content grids; uniform 3-column pastel feature grids are prohibited.
- **Motion:** Restrained Tactile CSS (4/10) — crisp opacity fades (`150ms`), subtle active button compression (`translateY(1px)`), zero decorative pulsing dots, zero bounce/float effects.

## 2. Color Palette & Roles
Strict single-accent system (saturation under 60%). Warm paper neutrals prevent sterile clinical glare while avoiding cyber-blue/purple AI clichés. Pure `#000000` is prohibited.
- **Warm Paper Canvas (`#F7F6F2`)** — Primary viewport background, providing quiet editorial warmth behind structured surfaces.
- **Crisp Ivory Surface (`#FFFFFF`)** — Cards, data tables, navigation rail, top bar, and modal sheets.
- **Subtle Stone Tint (`#EFEDE7`)** — Table header bands, grouped filter wells, subtle hovered rows.
- **Graphite Ink (`#18181B`)** — Primary headings, table cell figures, primary body copy.
- **Muted Slate Ink (`#52525B`)** — Secondary labels, metadata, helper text, subtitles.
- **Faint Caption Ink (`#71717A`)** — Timestamps, table column headers, inactive navigation labels.
- **Hairline Stone Border (`#E4E2DC`)** — 1px structural borders and horizontal dividers replacing drop shadows.
- **Architectural Cobalt (`#1E4068`)** — The sole primary brand accent, used exclusively for primary action buttons, active navigation indicator bars, focus rings, and key quantitative callouts.
- **Soft Cobalt Wash (`#EDF2F7`)** — Quiet fill behind active navigation items and selected tabs.
- **Sage Status (`#1E6B4B` on `#EEF6F1`)** — Restrained confirmation, paid ledger, and operational states.
- **Ochre Notice (`#9A5B13` on `#FDF6EC`)** — Pending approvals, maintenance alerts, due balances.
- **Brick Alert (`#A62626` on `#FCEFEF`)** — Destructive actions, overdue states, validation errors.
- **Dark Mode Surface Harmony** — Warm Charcoal Canvas (`#111214`), Elevated Graphite Surface (`#18191C`), Recessed Tint (`#202226`), Hairline Charcoal Border (`#27292E`), Crisp Off-White Ink (`#F4F4F5`), Soft Cobalt Accent (`#6E9CD2`).

## 3. Typography Rules
`Inter` and generic AI display copy are banned. Hierarchy relies on weight contrast, tabular figure alignment, and disciplined scale rather than oversized hero billboards.
- **Display & Headings (`Plus Jakarta Sans`)** — Semibold/Bold (`600`–`700`), tight tracking (`-0.02em`), controlled scale (`24px`–`30px` max page headings; `16px`–`18px` section headers).
- **Body & Controls (`DM Sans`)** — Regular/Medium (`400`–`500`), `14px` base size (`0.875rem`), relaxed `1.5` line height, max `65ch` measure for prose paragraphs.
- **Numeric & Code (`JetBrains Mono`)** — Enforced `font-variant-numeric: tabular-nums` across room numbers, bed capacities, fee totals (`INR`), audit timestamps, and latency readouts.

## 4. Component Stylings
- **Buttons:** Subtly rounded (`6px` / `0.375rem`), solid Architectural Cobalt (`#1E4068`) fill with `#FFFFFF` label for primary actions; hairline bordered ivory (`#FFFFFF` / `1px solid #E4E2DC`) for secondary actions; zero outer neon glows; `1px` downward press feedback on click.
- **Cards & Panels:** Clean `8px` (`0.5rem`) corner radius, crisp `1px solid #E4E2DC` border, minimal whisper shadow (`0 1px 2px rgba(24,24,27,0.04)`). Oversized `24px` (`rounded-3xl`) bubbles and dark `#0F172A` gradient hero boxes are prohibited. Section breaks use thin horizontal hairline rules rather than nested card boxes.
- **Navigation Rail & Header:** Flat crisp `#FFFFFF` surface anchored by `1px solid #E4E2DC` right/bottom hairlines. Active sidebar items use a `3px` left Architectural Cobalt indicator bar + Soft Cobalt Wash (`#EDF2F7`) instead of loud gradient pills.
- **Inputs & Forms:** Crisp `1px solid #D4D2CA` border, `6px` corners, top-aligned label (`12px` SemiBold `#52525B`), clean `2px` Architectural Cobalt focus outline, helper text and inline errors directly below the field.
- **Tables & Lists:** Hairline horizontal row separators (`#E4E2DC`), quiet `#EFEDE7` header strip with crisp `11px` sentence/uppercase tracking, aligned tabular numbers (`JetBrains Mono`), zero zebra clutter.
- **Modals & Overlays:** Crisp `12px` (`0.75rem`) corners, clean `#18181B` scrim at `45%` opacity (no heavy blur filters), anchored header/footer dividers.

## 5. Layout Principles
- CSS Grid architectural alignment inside a `1440px` centered max-width main column with `24px` (`1.5rem`) desktop gutters and `16px` (`1rem`) mobile gutters.
- Asymmetric editorial hero/masthead layouts (left typography + single primary action, right structured institutional summary ledger) instead of centered gradient banners or 3-column symmetric feature card rows.
- Strict responsive collapse to single column below `768px`, `100dvh` viewport safety (never `h-screen`), zero horizontal overflow, minimum `44px` interactive touch targets on mobile.

## 6. Motion & Interaction
- Micro-transitions limited to `150ms cubic-bezier(0.2, 0.8, 0.2, 1)` on color, border, opacity, and transform only.
- Skeletal shimmer bars for loading data; zero bouncing arrows or infinite pulsing decorative status beacons.

## 7. Anti-Patterns (Strictly Banned)
- **No `Inter` font** anywhere in headings or UI controls.
- **No oversized dark-slate (`#0F172A`) gradient hero boxes** with rounded-3xl edges and glowing badges.
- **No rainbow pastel icon boxes** or symmetric 3-column "AI feature cards".
- **No AI marketing clichés** ("Next-Gen", "Seamless", "Elevate", "Unleash", "Zero-Defect", "Smart Everything"). Use concrete operational language ("Room Allocations", "Fee Ledger", "Warden Desk", "Gate Log").
- **No `backdrop-blur` glassmorphism**, pure black `#000000`, outer neon shadows, or emojis inside operational UI.
- **No fabricated SLA/uptime telemetry filler** — display real database/API values only.
