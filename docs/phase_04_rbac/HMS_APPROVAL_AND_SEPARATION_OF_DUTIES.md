# HMS Approval Workflows & Separation of Duties (SoD) Framework

**Document ID:** HMS-SEC-DOC-04G  
**Version:** 2.4.0-ENT  
**Phase:** 04 of 60 — Identity & Access Management  
**Classification:** Enterprise Internal Controls  
**Status:** Approved & Verified  

---

## 1. Executive Summary
The Separation of Duties (SoD) framework enforces operational integrity by preventing conflict of interest, maker-checker bypass, and financial fraud.

Total Active SoD Rules: **19**  
Enforcement Mode: **Strict (Hard Block with HTTP 400/403)**  

---

## 2. Active Separation of Duties Rules Catalog

| Rule Code | Rule Name | Module | Action A (Maker) | Action B (Checker) | Enforcement Level |
|---|---|---|---|---|---|
| `SOD_LEAVE_SELF_APPROVE` | **Leave Self-Approval Restriction** | `leave` | `leave:submit` | `leave:approve` | Strict |
| `SOD_FEE_CASHIER_ADJUST` | **Cashier Ledger Adjustment Restriction** | `finance` | `finance:collect` | `finance:waive` | Strict |
| `SOD_MAINT_SELF_VERIFY` | **Maintenance Technician Self-Verification Restriction** | `maintenance` | `maintenance:execute` | `maintenance:verify` | Strict |
| `SOD_AUDITOR_RECORD_MUTATION` | **Auditor Mutation Prohibition** | `audit` | `audit:inspect` | `operational:mutate` | Strict |
| `SOD_DEPT_APPROVAL_MAKER_CHECKER` | **Maker-Checker Department Approvals** | `department_operations` | `approval:request` | `approval:decide` | Strict |
| `SOD_ROLE_SELF_ELEVATION` | **Privilege Self-Elevation Prohibition** | `admin` | `user:identity` | `role:assign` | Strict |
| `SOD_POLICY_MAKER_CHECKER` | **Governance Policy Maker-Checker Rule** | `governance` | `policy:submit` | `policy:approve` | Strict |
| `SOD_ADMISSION_MAKER_CHECKER` | **Admission Maker-Checker Verification & Approval** | `admissions` | `admission:verify` | `admission:approve` | Strict |
| `SOD_ALLOCATION_APPROVAL` | **Room Allocation Maker-Checker Rule** | `rooms` | `allocation:create` | `allocation:approve` | Strict |
| `SOD_DISCIPLINE_HEARING_APPEAL` | **Disciplinary Sanction vs Appeal Decision Rule** | `discipline` | `discipline:action` | `discipline:appeal_decision` | Strict |
| `SOD_WARDEN_LEAVE_APPROVAL` | **Student Self-Approval and Warden Leave Check Rule** | `leave` | `leave:create` | `leave:approve` | Strict |
| `SOD_FEE_WAIVER_APPROVAL` | **Fee Waiver Maker-Checker Approval Rule** | `finance` | `finance:waive_request` | `finance:waive_approve` | Strict |
| `SOD_MESS_REBATE_APPROVAL` | **Mess Rebate Maker-Checker Approval Rule** | `mess` | `mess:rebate_request` | `mess:rebate_approve` | Strict |
| `SOD_PURCHASE_ORDER_APPROVAL` | **Purchase Order Maker-Checker Approval Rule** | `inventory` | `procure:po_create` | `procure:po_approve` | Strict |
| `SOD_SECURITY_INCIDENT_RESOLUTION` | **Security Incident Resolution Maker-Checker Rule** | `security` | `security:incident_report` | `security:incident_resolve` | Strict |
| `SOD_HOUSEKEEPING_SELF_INSPECTION` | **Housekeeping Cleaning Self-Inspection SoD Rule** | `housekeeping` | `housekeeping:clean` | `housekeeping:inspect` | Strict |
| `SOD_SPORTS_EQUIPMENT_RETURN_PENALTY` | **Sports Equipment Loss/Damage Fine SoD Rule** | `sports` | `sports:borrow` | `sports:assess_penalty` | Strict |
| `SOD_GRIEVANCE_INVESTIGATION_VERDICT` | **Grievance Redressal Committee SoD Rule** | `grievance` | `grievance:complain` | `grievance:verdict` | Strict |
| `SOD_NO_DUES_SELF_CLEARANCE` | **Multi-Department Clearance No-Dues SoD Rule** | `clearance` | `clearance:request` | `clearance:approve` | Strict |

---

## 3. Core Maker-Checker Constraints

1. **Departmental & Budget Requests (`SOD_DEPT_APPROVAL_MAKER_CHECKER`)**:
   - The creator of a budget requisition or procurement order cannot approve that same request (`requester_id != approver_id`).
2. **Leave Self-Approval Prevention (`SOD_LEAVE_SELF_APPROVE`)**:
   - Residential students or staff cannot approve their own outpass, gate pass, or leave applications.
3. **Fee Adjustment & Cashier Segregation (`SOD_FEE_CASHIER_ADJUST`)**:
   - Cashiers collecting payments are barred from waiving late fees, altering discount amounts, or modifying fee schedules.
4. **Role Self-Elevation Prevention (`SOD_ROLE_SELF_ELEVATION`)**:
   - Administrators cannot grant themselves higher privilege roles or assign the `super_admin` role to their own user record.
