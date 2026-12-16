# HMS Search RBAC & Data Privacy

## 1. Server-Side Data Isolation Rules
1. **Student Role Isolation**:
   - Students cannot view or discover financial payments (`payments`), disciplinary records (`incidents`), or confidential healthcare records (`medical`).
   - Filter `AND entity_type NOT IN ('payments', 'incidents', 'medical')` is applied automatically at the SQL level.
2. **Hostel Scoping**:
   - Wardens and hostel staff are bounded by `linked_hostel_id`.
   - Records with non-matching `hostel_id` are automatically excluded.
3. **Super Admin & Auditor**:
   - Unrestricted enterprise-wide access across all institutions and hostels.
