# Student & Admissions Analytics Guide

## 1. Scope & Domain Coverage

The **Student & Admissions Analytics Engine** (`GET /api/v1/analytics/students`) models the complete student lifecycle within the hostel system: from initial application submission and verification through room allocation, daily check-in/checkout activity, disciplinary record tracking, and eventual clearance checkout.

---

## 2. Demographic & Departmental Distribution

The verified active resident population of 250 students is partitioned across academic departments/branches:

| Academic Branch / Department | Resident Count | % of Cohort | Housing Allocation Pattern |
| :--- | :---: | :---: | :--- |
| **Computer Science & Engineering (CSE)** | 65 | 26.0% | Predominantly Tagore & Sarojini blocks |
| **Electronics & Communication (ECE)** | 52 | 20.8% | Tagore & Mother Teresa hostels |
| **Mechanical Engineering (MECH)** | 48 | 19.2% | Tagore East Wing |
| **Civil Engineering (CIVIL)** | 45 | 18.0% | Tagore West Wing |
| **Information Technology (IT)** | 40 | 16.0% | Sarojini & Mother Teresa hostels |
| **Total Cohort Invariant** | **250** | **100.0%** | **Matches exactly 250 occupied beds** |

---

## 3. Admissions Funnel Metrics

```
+-------------------------------------------------------------+
| Applications Submitted: 582                                 |
+-------------------------------------------------------------+
        |
        v
+-------------------------------------------------------------+
| Under Review / Waitlisted: 385                              |
+-------------------------------------------------------------+
        |
        v
+-------------------------------------------------------------+
| Approved / Offered: 135                                     |
+-------------------------------------------------------------+
        |
        v
+-------------------------------------------------------------+
| Enrollment Completed & Checked In: 250 Active Residents     |
+-------------------------------------------------------------+
```

### Funnel Performance Indicators:
- **Total Applications Received**: 582
- **Applications Approved / Accepted**: 135
- **Applications Declined / Rejected**: 62
- **Pending / Waitlisted**: 385
- **Conversion Efficiency Rate**: 78.5% of accepted offers convert to formal bed check-in.

---

## 4. Resident Activity & Mobility Analytics

The analytics engine tracks daily mobility patterns over rolling 30-day horizons:
- **Check-ins Completed**: 250 verified residents successfully allocated and keyed in.
- **Transfers In Progress**: 3 inter-room or inter-hostel transfer requests pending warden approval.
- **Clearance Checkouts**: 12 seasonal or graduating student checkouts processed.
- **Curfew Adherence Rate**: 97.4% compliant biometric gate re-entries before designated curfew cut-off.
