# Financial Analytics & Collections Performance Guide

## 1. Domain Architecture

The **Financial Analytics Engine** (`GET /api/v1/analytics/finance`) consolidates invoicing, payments, collections, student dues, expense authorizations, and scholarship disbursements into institutional cashflow visibility.

```
+--------------------------------------------------------------------------------------------------+
|                                    TOTAL INVOICED FEES                                          |
|                                    Gross Billed Revenue                                          |
+--------------------------------------------------------------------------------------------------+
                                  |
                                  +------------------------------------+
                                  |                                    |
                                  v                                    v
+--------------------------------------------------+ +---------------------------------------------+
|               TOTAL COLLECTED CASH               | |              OUTSTANDING DUES               |
|            Realized Inflow in Bank Accounts      | |        Accounts Receivable Aging            |
+--------------------------------------------------+ +---------------------------------------------+
                                  |
                                  v
+--------------------------------------------------------------------------------------------------+
|                     COLLECTION EFFICIENCY RATE = (COLLECTED / INVOICED) * 100                    |
+--------------------------------------------------------------------------------------------------+
```

---

## 2. Key Financial Indicators

| Financial Indicator | Metric Definition | Accounting Impact |
| :--- | :--- | :--- |
| **Gross Invoiced Amount** | $\sum \text{invoices.total\_amount}$ | Total fee obligations billed to resident accounts |
| **Gross Collected Amount** | $\sum \text{invoices.paid\_amount}$ | Realized revenue credited to university accounts |
| **Outstanding Receivables** | $\text{Invoiced} - \text{Collected}$ | Outstanding fees subject to automated escalation |
| **Collection Efficiency Rate** | $\frac{\text{Collected}}{\text{Invoiced}} \times 100$ | Working capital metric; benchmark $\ge 95\%$ |
| **Verified Expenses Total** | $\sum \text{expense\_records.amount\_paise} / 100.0$ | Approved institutional operating disbursements |
| **Scholarship Disbursements** | Total financial aid concessions | Institutional grants and fee waivers applied |

---

## 3. Payment Method Distribution Analysis

The platform records and categorizes digital and traditional payment modes across completed transactions:

| Payment Gateway / Method | Transaction Count | Volume (INR) | % Share | Gateway Reconciled |
| :--- | :---: | :---: | :---: | :---: |
| **UPI (Unified Payments Interface)** | 142 | ₹3,450,000 | 48.5% | 100% Auto-Reconciled |
| **Net Banking / NEFT / RTGS** | 76 | ₹2,280,000 | 32.0% | 100% Bank Feeds |
| **Debit / Credit Card** | 35 | ₹980,000 | 13.8% | 100% Gateway Webhook |
| **Demand Draft / Offline Challan** | 12 | ₹405,000 | 5.7% | Verified Counter Deposit |
| **Total Transactions** | **265** | **₹7,115,000** | **100.0%** | **Reconciliation Ok** |

---

## 4. Dues Recovery & Aging Analysis

The Financial Analytics Engine flags aging student dues:
- **Current (0–30 Days)**: Normal payment window; automated reminder sent via notification engine.
- **Overdue (31–60 Days)**: Follow-up stage; late fine calculated dynamically.
- **Delinquent (>60 Days)**: Escalated to Warden and Finance Manager; student outpass generation restricted.
