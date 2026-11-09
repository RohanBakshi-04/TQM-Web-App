"""Separation of Duties (SoD) & Maker-Checker Policy Engine.

Enforces:
1. SOD_LEAVE_SELF_APPROVE: Student cannot approve their own leave application or gatepass.
2. SOD_FEE_CASHIER_ADJUST: Cashier cannot authorize waivers, refunds, or ledger adjustments.
3. SOD_MAINT_SELF_VERIFY: Maintenance technician cannot verify/close their own high-risk repair.
4. SOD_AUDITOR_RECORD_MUTATION: Auditor cannot mutate operational attendance, billing, or student records.
5. SOD_DEPT_APPROVAL_MAKER_CHECKER: Department approver cannot be the same user as the requester.
6. SOD_ROLE_SELF_ELEVATION: Users cannot assign or elevate privileged roles or scopes to themselves.

Quality Standard: BBAT104 TQM - Poka-Yoke Zero-Defect Internal Control.
"""

import sqlite3
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from backend.app.database.connection import get_db_connection
from backend.app.services.rbac_data import normalize_role_name


class SeparationOfDutiesService:
    """Central policy engine for enforcing Separation of Duties and internal control constraints."""

    @classmethod
    def get_active_rules(cls, conn: Optional[sqlite3.Connection] = None) -> List[Dict[str, Any]]:
        """Fetch all active SoD enforcement rules."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level
                FROM separation_of_duties_rules
                WHERE is_active = 1
                ORDER BY id ASC;
            """)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            if should_close:
                conn.close()

    @classmethod
    def check_maker_checker(cls, requester_user_id: int, approver_user_id: int, entity_name: str = "request") -> None:
        """Poka-Yoke Defense: Enforce that the approver is distinct from the requester."""
        if requester_user_id and approver_user_id and int(requester_user_id) == int(approver_user_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Separation of Duties Violation (SOD_DEPT_APPROVAL_MAKER_CHECKER): Maker-Checker constraint forbids approving your own {entity_name}."
            )

    @classmethod
    def check_leave_self_approval(cls, student_user_id: int, approver_user_id: int) -> None:
        """Poka-Yoke Defense: Student cannot approve their own leave application or generate outpass."""
        if student_user_id and approver_user_id and int(student_user_id) == int(approver_user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Separation of Duties Violation (SOD_LEAVE_SELF_APPROVE): Students cannot approve their own leave applications."
            )

    @classmethod
    def check_fee_cashier_adjustment(cls, active_role: str, action: str) -> None:
        """Poka-Yoke Defense: Cashier role can collect fees but cannot authorize waivers or refunds."""
        norm_role = normalize_role_name(active_role)
        if norm_role == "cashier":
            disallowed = {"waive", "refund", "adjust", "discount", "write_off"}
            if any(d in action.lower() for d in disallowed):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Separation of Duties Violation (SOD_FEE_CASHIER_ADJUST): Cashiers are restricted from authorizing fee waivers, refunds, or ledger adjustments."
                )

    @classmethod
    def check_role_self_assignment(cls, actor_user_id: int, target_user_id: int, role_to_assign: str) -> None:
        """Poka-Yoke Defense: Users cannot assign or elevate privileged roles to themselves."""
        if int(actor_user_id) == int(target_user_id):
            norm = normalize_role_name(role_to_assign)
            privileged = {"super_admin", "hostel_admin", "institutional_admin", "it_admin", "warden", "auditor"}
            if norm in privileged:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Separation of Duties Violation (SOD_ROLE_SELF_ELEVATION): Self-assignment of privileged role '{role_to_assign}' is strictly prohibited."
                )

    @classmethod
    def check_maintenance_self_verification(cls, technician_user_id: int, verifier_user_id: int) -> None:
        """Poka-Yoke Defense: Technicians cannot verify and sign off on their own work orders."""
        if technician_user_id and verifier_user_id and int(technician_user_id) == int(verifier_user_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Separation of Duties Violation (SOD_MAINT_SELF_VERIFY): Maintenance technicians cannot independently verify their own work orders."
            )

    @classmethod
    def check_auditor_operational_mutation(cls, active_role: str, operation: str) -> None:
        """Poka-Yoke Defense: Auditors cannot mutate operational attendance, billing, or student records."""
        norm = normalize_role_name(active_role)
        if norm == "auditor":
            mutation_ops = {"create", "update", "delete", "post", "put", "patch"}
            if any(m in operation.lower() for m in mutation_ops):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Separation of Duties Violation (SOD_AUDITOR_RECORD_MUTATION): Auditor roles possess read/inspect permissions only and cannot mutate operational records."
                )
