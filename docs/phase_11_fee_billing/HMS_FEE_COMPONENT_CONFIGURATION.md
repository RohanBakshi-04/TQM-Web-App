# HMS Enterprise Edition — Fee Component Configuration Guide

## 1. Component Architecture
Each fee structure comprises one or more discrete line components stored in `fee_components`. This allows itemized invoice presentation, discrete accounting code reconciliation, and fine-grained refundability tracking.

## 2. Field Specifications
| Field | Type | Description |
| :--- | :--- | :--- |
| `name` | String | Component title (e.g. Room Rent, Maintenance Fee, Mess Dining) |
| `category_id` | Integer (FK) | Reference to `fee_categories(id)` |
| `amount_paise` | Integer | Exact decimal-safe amount in paise (e.g. 5000000 = 50,000 INR) |
| `currency` | String | Default `INR` |
| `billing_frequency` | Enum | One-Time, Monthly, Quarterly, Semester, Annual, Custom |
| `is_mandatory` | Boolean | Whether mandatory for enrolled students |
| `is_refundable` | Boolean | Refundable security deposit classification |
| `is_taxable` | Boolean | Tax applicability indicator |
| `tax_rate_percent` | Float | Configured GST / tax rate |
| `late_fee_applicable` | Boolean | Whether overdue penalty accrues |
| `installment_eligible`| Boolean | Whether component can be split into installments |

## 3. Standard Seeded Categories
1. `FC-ACAD-TUI`: Tuition Fee
2. `FC-ACAD-ADM`: Admission & Registration Fee
3. `FC-ACAD-EXAM`: Examination Fee
4. `FC-ACAD-LAB`: Laboratory & Computer Facility Fee
5. `FC-HOSTEL-ACCOM`: Hostel Accommodation Charges
6. `FC-HOSTEL-SEC`: Caution & Security Deposit
7. `FC-HOSTEL-MAINT`: Hostel Maintenance & Amenity Charges
8. `FC-MESS-MONTH`: Monthly Mess Dining Fee
9. `FC-MESS-SPEC`: Special Dining Charges
10. `FC-MISC-LATE`: Late Payment Penalty
11. `FC-MISC-ID`: Identity & Access Card Fee
12. `FC-MISC-DAMAGE`: Asset Damage & Repair Charges
