# HMS SLA Calculation & Business Calendar Guide

## 1. Calendar Modes
The SLA Calculation engine supports two core temporal computation modes:
1. **Calendar Hours (`Calendar_Hours`)**: Continuous 24/7 wall-clock progression without exclusion for nights, weekends, or statutory holidays. Crucial for life-safety, gas leaks, security breaches, and emergency dispatches.
2. **Business Hours (`Business_Hours`)**: Restricts deadline calculation exclusively to working shift hours (e.g. 09:00 to 18:00, Monday through Saturday), excluding Sundays and official hostel institutional holidays.

---

## 2. Business Hours Calculation Formula
Let $[T_{\text{start}}, T_{\text{end}}]$ be the daily operating window and $M_{\text{day}}$ be total daily operating minutes. For a task submitted at $t_0$ with target $T_{\text{target}}$:

$$T_{\text{deadline}} = t_0 + \sum_{k=0}^N \Delta t_k$$
where $\Delta t_k$ represents available business minutes on working day $k$.
If a task is logged after $T_{\text{end}}$, the SLA clock automatically starts at $T_{\text{start}}$ on the next business day.

---

## 3. SLA Pause & Resume Logic
When an in-progress task cannot proceed due to external dependencies:
- **Pause Trigger**: Transitioning status to `On_Hold` or `Awaiting_Information` creates an open pause record in `sla_pause_history`.
- **Resume Trigger**: Transitioning back to `In_Progress` closes the pause record with `resumed_at = CURRENT_TIMESTAMP`.
- **Cumulative Pause Tracking**:
  $$\text{total\_paused\_seconds} = \sum (\text{resumed\_at} - \text{paused\_at})$$
  The effective resolution time subtracts `total_paused_seconds` so assignees are not penalized for vendor supply delays or resident unavailability.
