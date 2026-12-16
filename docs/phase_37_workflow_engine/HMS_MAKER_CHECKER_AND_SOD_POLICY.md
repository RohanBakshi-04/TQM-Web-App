# HMS Maker-Checker & Separation of Duties (SoD) Governance

## 1. Governance Framework
Separation of Duties (SoD) prevents fraud, collusion, and operational errors by ensuring that no single individual possesses end-to-end control over any sensitive administrative, financial, or disciplinary transaction.

---

## 2. Active Maker-Checker Policies
Seeded in `maker_checker_policies`:
1. `SOD_NO_SELF_APPROVAL` (Mandatory): Requesters are strictly prohibited from approving or rejecting their own requests, regardless of their role or administrative privileges.
2. `SOD_CREATOR_CANNOT_AUTHORIZE`: Financial disbursements cannot be authorized by the officer who keyed in the journal voucher or requisition.
3. `SOD_TWO_PERSON_INTEGRITY`: High-risk statutory actions require independent authorization by two distinct officers.
4. `SOD_ADMISSION_ROOM_SEPARATION`: Admission verification and bed allocation cannot be executed by the same individual.
5. `SOD_FEE_REFUND_MAKER_CHECKER`: Refund initiation requires distinct verification by Accounts and final sanction by the Warden.

---

## 3. Enforcement Architecture
In `submit_approval_decision`, prior to validating assignees or financial limits:
```python
# 1. Maker-Checker SoD: No self-approval
cursor.execute("SELECT * FROM maker_checker_policies WHERE policy_code = 'SOD_NO_SELF_APPROVAL' AND is_active = 1;")
if cursor.fetchone() and actor_id == requester_id and payload.decision in ("Approve", "Reject"):
    raise HTTPException(
        status_code=403,
        detail="SoD Violation (SOD_NO_SELF_APPROVAL): Requesters cannot approve or reject their own requests."
    )
```
Any violation halts execution immediately with an immutable entry written to `workflow_audit_log` detailing the attempted self-approval.
