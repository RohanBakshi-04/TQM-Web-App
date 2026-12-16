# HMS Task Completion, Evidence & Separation of Duties (SoD) Verification

## 1. Distinction: Completed vs Verified Work
In high-integrity hostel operations, worker self-reporting is distinct from independent managerial or statutory verification:
- **Completed**: Worker submits that physical or administrative tasks are finished (`Awaiting_Verification`).
- **Verified**: Independent supervisor inspects the site, reviews uploaded evidence, and formally sanctions the quality of work.

---

## 2. Mandatory Completion Evidence
Categories configured with `requires_evidence = 1` (e.g. Maintenance, Fire Safety, Contractor Works) require mandatory evidence upload:
- Photos of replaced components or sanitized facilities.
- Inspection signoff sheets.
- Contractor delivery notes.
Attempting to complete a task without at least one record in `task_evidence_references` raises `HTTPException 400: Mandatory Completion Evidence Missing`.

---

## 3. Separation of Duties (SoD) Enforcement
To prevent conflict of interest, collusion, or superficial signoffs:
```python
if actor_id == task["creator_user_id"] or actor_id == task["assigned_user_id"]:
    is_super_admin = any(r in (1, "super_admin", "Super Admin") for r in roles)
    if not is_super_admin:
        raise HTTPException(
            status_code=403,
            detail="SoD Violation: Task creator or assignee cannot independently verify their own work."
        )
```
Verification must be performed by a designated supervisor, team lead, or independent quality inspector.

---

## 4. Verification Decisions & Reopening
The supervisor evaluates four possible outcomes:
1. `Verified_Approved`: Task transitions to `Verified` (and subsequently `Closed`), recording a 1-5 quality rating.
2. `Requires_Rework`: Work rejected due to defect or substandard quality; transitions to `Reopened` and routes back to the assignee.
3. `Request_Additional_Evidence`: Clarification requested; status transitions to `Awaiting_Information`.
4. `Verified_Rejected`: Formal task disqualification or cancellation.
