# HMS Approval Authority Matrix (Financial Limits & Delegated Powers)

## 1. Principles of Authority Limits
Financial governance requires that monetary commitments, fee concessions, vendor payments, and expense write-offs are approved only by officers with appropriate financial delegations.

---

## 2. Seeded Authority Thresholds
Configured in `approval_authority_matrix`:

| Role Name | Transaction Category | Max Amount (Paise) | Max Amount (INR) | Scope |
|:---|:---|:---|:---|:---|
| `warden` | `Fee_Concession` | 5,000,000 | ₹50,000 | Hostel Level |
| `accountant` | `Fee_Refund` | 2,500,000 | ₹25,000 | Campus Level |
| `maintenance_manager`| `Maintenance_CapEx` | 5,000,000 | ₹50,000 | Facilities |
| `procurement_manager`| `Procurement_PO` | 20,000,000 | ₹200,000 | Central Store |
| `super_admin` | `All` | 999,999,999 | ₹9,999,999.99 | Enterprise |

---

## 3. Limit Validation Algorithm
When an approver submits an `Approve` decision on any workflow instance carrying an `amount_paise` attribute in its `context_data`:
1. The engine checks the user's maximum authorization limit in `approval_authority_matrix` matching the transaction category:
   ```sql
   SELECT MAX(max_amount_paise) as max_limit
   FROM approval_authority_matrix aam
   JOIN roles r ON (LOWER(r.name) = LOWER(aam.role_name) OR LOWER(REPLACE(r.name, '_', ' ')) = LOWER(REPLACE(aam.role_name, '_', ' ')))
   JOIN user_roles ur ON ur.role_id = r.id
   WHERE ur.user_id = ? AND aam.is_active = 1
     AND (aam.transaction_category = ? OR aam.transaction_category = 'All');
   ```
2. If a rule exists and $\text{max\_amount\_paise} < \text{amount\_paise}$, approval is rejected with `HTTP 403: Approval Authority Limit Exceeded`.
3. If no category cap is configured for that role, non-financial review proceeds unhindered.
