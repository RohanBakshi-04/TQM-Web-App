# HMS Enterprise Edition v2.4.0 — Employment Contract & Tenure Management Guide

## Contract Lifecycle, Renewal Automation, Term Governance & Expiry Monitoring

---

### 1. Contract Architecture & Statutory Standards

Employment contracts in HMS Enterprise Edition (`employment_contracts`) govern the legal, financial, and operational relationship between the institution and workforce members.

#### Core Contract Entity Fields:
- `contract_reference`: Unique serial format `HMS-CNT-YYYYMM-XXXXXX`.
- `employee_id`: Foreign key reference to `employee_profiles(id)`.
- `contract_type`: Standard classification:
  - `Permanent`: Regular tenured academic or operational appointment.
  - `Fixed_Term`: Defined duration (e.g., 12, 24, or 36 months).
  - `Probationary`: Initial evaluation period (typically 6 months).
  - `Consultancy`: Specialized advisory or project engagements.
  - `Apprenticeship`: Student internships or technical traineeships.
- `start_date` & `end_date`: ISO 8601 calendar validity range.
- `base_salary_paise`: Base remuneration strictly stored in integer paise (1 INR = 100 paise).
- `status`: Contract status (`Active`, `Renewed`, `Expired`, `Terminated`, `Under_Review`).
- `contract_document_url`: URI link to signed digital copy.

---

### 2. Proactive Expiry Monitoring & Early Warning Engine

To prevent unintentional lapse of essential staff contracts (such as wardens, security supervisors, and medical officers), HMS provides automated contract expiry queries:

```sql
SELECT ec.contract_reference, ep.employee_code,
       (ep.first_name || ' ' || ep.last_name) AS employee_name,
       ec.start_date, ec.end_date, ec.base_salary_paise
FROM employment_contracts ec
JOIN employee_profiles ep ON ec.employee_id = ep.id
WHERE ec.status = 'Active'
  AND ec.end_date IS NOT NULL
  AND ec.end_date <= date('now', '+60 days')
ORDER BY ec.end_date ASC;
```

#### Expiry Alert Tiers:
1. **60 Days Prior**: Green notice sent to Department Head and HR for renewal review.
2. **30 Days Prior**: Amber alert requiring formal decision (Renew, Extend, or Transition to Exit).
3. **14 Days Prior**: Red escalation requiring signed addendum or initiating separation clearance.

---

### 3. Contract Renewal Workflow

Contracts are renewed via `POST /api/v1/hr/contracts/{id}/renew`:
1. Validates existing active contract.
2. Updates `end_date` to new termination target.
3. Optionally updates `base_salary_paise` if annual revision or merit increment is granted.
4. Marks status as `Active` and appends renewal notes.
5. Emits an audit event recording renewing actor and revision details.
