# HMS Security Incident RBAC Matrix & Role-Based Permissions

## 1. Overview & Granular Permissions
Phase 34 introduces 20 granular permissions mapped across the standard institutional hierarchy:
- `1: Super Admin / System Admin`
- `2: Warden / Chief Warden`
- `3: Security Admin / Head of Security`
- `4: Security Guard / Gate Officer`
- `5: Facilities / Maintenance Manager`
- `11: Student / Resident`

---

## 2. Role-to-Permission Mapping Table

| Permission Code | Description | Super Admin (1) | Warden (2) | Security Admin (3) | Security Guard (4) | Facilities (5) | Student (11) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `incident:report` | Submit initial incident report | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `incident:view_permitted` | View general or assigned incidents | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ (Own) |
| `incident:view_confidential`| View sensitive/confidential cases | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `incident:triage` | Validate severity and priority | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `incident:assign` | Assign lead/secondary investigators | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `incident:update_status` | Advance lifecycle status | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `investigation:manage` | Manage notes, findings, and stages | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `investigation:approve` | Supervisory review of findings | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `evidence:upload` | Register and hash evidence | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| `evidence:view_restricted` | Access confidential/legal evidence | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `evidence:manage_custody` | Record custody transfers | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `witness:record_statement` | Interview and record depositions | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| `witness:view_protected` | View protected witness identities | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `cctv_correlation:link` | Link CCTV & access control telemetry | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `risk:manage_register` | Create/update institutional risk register | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `risk:assess` | Conduct risk scoring evaluations | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `capa:assign` | Issue corrective and preventive actions | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ |
| `capa:verify` | Perform independent CAPA verification | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `incident:escalate` | Trigger management escalation | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| `incident:close_approve` | Authorize formal closure sign-off | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |

---

## 3. Confidential Investigation Protections
- When `is_confidential = 1`, all queries filter out the case unless the authenticated user holds `incident:view_confidential` or is the verified original reporter or assigned lead investigator.
- Direct endpoint access by unauthorized stakeholders immediately returns `403 Forbidden` (`Access Denied: This investigation is marked Confidential and restricted to authorized personnel`).
