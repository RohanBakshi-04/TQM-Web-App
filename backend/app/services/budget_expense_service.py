"""Module 3.8 / Phase 15: Institutional Budgeting, Expenses, Vendor Payments & Auditing Service.
Provides comprehensive financial planning, multi-level budget hierarchy, maker-checker approval controls,
expenditure tracking, 3-way matching, advance settlements, and seamless integration with Phase 14 General Ledger.
"""

import os
import csv
import io
import logging
import random
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, date, timezone
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.budget_expense_dto import (
    BudgetCategoryCreateDTO, BudgetCategoryUpdateDTO,
    CostCentreCreateDTO, CostCentreUpdateDTO,
    InstitutionalBudgetCreateDTO, InstitutionalBudgetUpdateDTO, BudgetApprovalDecisionDTO,
    BudgetReallocationCreateDTO, BudgetReallocationDecisionDTO,
    BudgetCommitmentCreateDTO,
    ExpenseRecordCreateDTO, ExpenseRecordUpdateDTO, ExpenseApprovalDecisionDTO,
    ReimbursementCreateDTO, ReimbursementDecisionDTO, ReimbursementPaymentDTO,
    AdvanceRequestCreateDTO, AdvanceApprovalDecisionDTO, AdvanceDisburseDTO,
    AdvanceSettlementCreateDTO,
    VendorInvoiceCreateDTO, VendorInvoiceUpdateDTO, ThreeWayMatchResultDTO,
    VendorPaymentRequestCreateDTO, VendorPaymentApprovalDTO, VendorPaymentSettleDTO
)
from backend.app.models.accounting_dto import (
    JournalEntryCreateDTO, JournalEntryLineItemDTO
)
from backend.app.services.accounting_service import AccountingService

logger = logging.getLogger("hms_budget_expense")


class BudgetExpenseService:
    """Enterprise Budgeting, Expense Management, Vendor Payment & Financial Audit Service."""

    # -------------------------------------------------------------------------
    # REFERENCE & ACCOUNT HELPERS
    # -------------------------------------------------------------------------

    @classmethod
    def _generate_reference(cls, prefix: str, year_only: bool = False) -> str:
        now = datetime.now(timezone.utc)
        period = now.strftime("%Y") if year_only else now.strftime("%Y%m")
        suffix = f"{random.randint(100000, 999999)}"
        return f"{prefix}-{period}-{suffix}"

    @classmethod
    def _get_account_id(cls, code: str) -> int:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = ?", (code,)).fetchone()
            if row:
                return row["id"]
            return 1

    # -------------------------------------------------------------------------
    # 1. BUDGET CATEGORIES
    # -------------------------------------------------------------------------

    @classmethod
    def list_categories(cls, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM budget_categories WHERE 1=1"
            params = []
            if is_active is not None:
                query += " AND is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY code ASC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def create_category(cls, payload: BudgetCategoryCreateDTO) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM budget_categories WHERE code = ?", (payload.code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Category code '{payload.code}' already exists.")

            cursor.execute("""
                INSERT INTO budget_categories (code, name, group_type, description, gl_account_id, is_active)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (payload.code, payload.name, payload.group_type, payload.description, payload.gl_account_id, 1 if payload.is_active else 0))
            cat_id = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM budget_categories WHERE id = ?", (cat_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 2. COST CENTRES
    # -------------------------------------------------------------------------

    @classmethod
    def list_cost_centres(cls, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM cost_centres WHERE 1=1"
            params = []
            if is_active is not None:
                query += " AND is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY code ASC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def create_cost_centre(cls, payload: CostCentreCreateDTO) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM cost_centres WHERE code = ?", (payload.code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Cost centre code '{payload.code}' already exists.")

            cursor.execute("""
                INSERT INTO cost_centres (code, name, description, department_id, budget_owner_user_id, institution_id, campus_id, hostel_id, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (payload.code, payload.name, payload.description, payload.department_id, payload.budget_owner_user_id, payload.institution_id, payload.campus_id, payload.hostel_id, 1 if payload.is_active else 0))
            cc_id = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM cost_centres WHERE id = ?", (cc_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 3. INSTITUTIONAL BUDGETS & APPROVALS
    # -------------------------------------------------------------------------

    @classmethod
    def list_budgets(
        cls,
        financial_year_id: Optional[int] = None,
        budget_category_id: Optional[int] = None,
        cost_centre_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT b.*, c.name as category_name, cc.name as cost_centre_name
                FROM institutional_budgets b
                LEFT JOIN budget_categories c ON b.budget_category_id = c.id
                LEFT JOIN cost_centres cc ON b.cost_centre_id = cc.id
                WHERE 1=1
            """
            params = []
            if financial_year_id:
                query += " AND b.financial_year_id = ?"
                params.append(financial_year_id)
            if budget_category_id:
                query += " AND b.budget_category_id = ?"
                params.append(budget_category_id)
            if cost_centre_id:
                query += " AND b.cost_centre_id = ?"
                params.append(cost_centre_id)
            if status:
                query += " AND b.status = ?"
                params.append(status)

            query += " ORDER BY b.id DESC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def get_budget(cls, budget_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("""
                SELECT b.*, c.name as category_name, cc.name as cost_centre_name
                FROM institutional_budgets b
                LEFT JOIN budget_categories c ON b.budget_category_id = c.id
                LEFT JOIN cost_centres cc ON b.cost_centre_id = cc.id
                WHERE b.id = ?
            """, (budget_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Budget not found.")
            d = dict(row)
            d["remaining_paise"] = max(0, (d.get("revised_paise") or d.get("approved_paise") or d.get("allocated_paise")) - d.get("committed_paise", 0) - d.get("utilized_paise", 0))
            return d

    @classmethod
    def create_budget(cls, payload: InstitutionalBudgetCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ref = cls._generate_reference("HMS-BDG", year_only=True)

            cursor.execute("""
                INSERT INTO institutional_budgets (
                    budget_reference, budget_name, financial_year_id, period_type,
                    start_date, end_date, budget_category_id, cost_centre_id,
                    institution_id, campus_id, hostel_id, department_id,
                    allocated_paise, approved_paise, revised_paise, committed_paise,
                    utilized_paise, warning_threshold_pct, status,
                    budget_owner_user_id, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 0, 0, ?, 'Submitted', ?, ?)
            """, (
                ref, payload.budget_name, payload.financial_year_id, payload.period_type,
                payload.start_date, payload.end_date, payload.budget_category_id, payload.cost_centre_id,
                payload.institution_id, payload.campus_id, payload.hostel_id, payload.department_id,
                payload.allocated_paise, payload.allocated_paise, payload.warning_threshold_pct,
                current_user.get("id", 1), payload.notes
            ))
            bid = cursor.lastrowid
            conn.commit()
            return cls.get_budget(bid)

    @classmethod
    def decide_budget_approval(cls, budget_id: int, payload: BudgetApprovalDecisionDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            budget = cls.get_budget(budget_id)

            approver_id = current_user.get("id", 1)
            if budget.get("budget_owner_user_id") == approver_id and current_user.get("role") != "superadmin":
                raise HTTPException(status_code=403, detail="Segregation of Duties: Creator cannot approve their own budget.")

            action = payload.action.upper()
            now_iso = datetime.now(timezone.utc).isoformat()

            if action == "APPROVE":
                approved_amt = payload.approved_paise if payload.approved_paise is not None else budget["allocated_paise"]
                cursor.execute("""
                    UPDATE institutional_budgets
                    SET approved_paise = ?, revised_paise = ?,
                        status = 'Approved', approved_by_user_id = ?, approved_at = ?, notes = coalesce(notes || ' | Approved', 'Approved'), updated_at = ?
                    WHERE id = ?
                """, (approved_amt, approved_amt, approver_id, now_iso, now_iso, budget_id))
            elif action == "REJECT":
                cursor.execute("""
                    UPDATE institutional_budgets
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = ?, notes = ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, payload.notes or "Rejected by management", now_iso, budget_id))
            elif action == "RETURN":
                cursor.execute("""
                    UPDATE institutional_budgets
                    SET status = 'Draft', notes = ?, updated_at = ?
                    WHERE id = ?
                """, (payload.notes or "Returned for review", now_iso, budget_id))
            else:
                raise HTTPException(status_code=400, detail="Invalid action. Use APPROVE, REJECT, or RETURN.")

            conn.commit()
            return cls.get_budget(budget_id)

    # -------------------------------------------------------------------------
    # 4. BUDGET REALLOCATIONS
    # -------------------------------------------------------------------------

    @classmethod
    def request_reallocation(cls, payload: BudgetReallocationCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            from_b = cls.get_budget(payload.source_budget_id)
            to_b = cls.get_budget(payload.destination_budget_id)

            if from_b["remaining_paise"] < payload.amount_paise:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient remaining budget in source '{from_b['budget_name']}'. Available: {from_b['remaining_paise']} paise, Requested: {payload.amount_paise} paise."
                )

            ref = cls._generate_reference("HMS-REALLOC")
            cursor.execute("""
                INSERT INTO budget_reallocations (
                    reallocation_reference, source_budget_id, destination_budget_id,
                    amount_paise, reason, status, requested_by_user_id
                ) VALUES (?, ?, ?, ?, ?, 'Requested', ?)
            """, (ref, payload.source_budget_id, payload.destination_budget_id, payload.amount_paise, payload.reason, current_user.get("id", 1)))
            realloc_id = cursor.lastrowid
            conn.commit()

            row = cursor.execute("SELECT * FROM budget_reallocations WHERE id = ?", (realloc_id,)).fetchone()
            return dict(row)

    @classmethod
    def decide_reallocation(cls, realloc_id: int, payload: BudgetReallocationDecisionDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM budget_reallocations WHERE id = ?", (realloc_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Reallocation request not found.")
            realloc = dict(row)

            if realloc["status"] != "Requested":
                raise HTTPException(status_code=400, detail=f"Reallocation is already {realloc['status']}.")

            approver_id = current_user.get("id", 1)
            if realloc["requested_by_user_id"] == approver_id and current_user.get("role") != "superadmin":
                raise HTTPException(status_code=403, detail="Segregation of Duties: Cannot approve own reallocation request.")

            action = payload.action.upper()
            now_iso = datetime.now(timezone.utc).isoformat()

            if action == "APPROVE":
                from_b = cls.get_budget(realloc["source_budget_id"])
                if from_b["remaining_paise"] < realloc["amount_paise"]:
                    raise HTTPException(status_code=400, detail="Source budget has insufficient remaining funds to finalize reallocation.")

                cursor.execute("""
                    UPDATE institutional_budgets
                    SET revised_paise = revised_paise - ?, updated_at = ?
                    WHERE id = ?
                """, (realloc["amount_paise"], now_iso, realloc["source_budget_id"]))

                cursor.execute("""
                    UPDATE institutional_budgets
                    SET revised_paise = revised_paise + ?, updated_at = ?
                    WHERE id = ?
                """, (realloc["amount_paise"], now_iso, realloc["destination_budget_id"]))

                cursor.execute("""
                    UPDATE budget_reallocations
                    SET status = 'Approved', approved_by_user_id = ?, approved_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, realloc_id))
            else:
                cursor.execute("""
                    UPDATE budget_reallocations
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = ?, rejection_reason = ?
                    WHERE id = ?
                """, (approver_id, now_iso, payload.notes or "Rejected", realloc_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM budget_reallocations WHERE id = ?", (realloc_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 5. BUDGET COMMITMENTS
    # -------------------------------------------------------------------------

    @classmethod
    def create_commitment(cls, payload: BudgetCommitmentCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            budget = cls.get_budget(payload.budget_id)
            if budget["status"] not in ("Active", "Approved"):
                raise HTTPException(status_code=400, detail="Commitments can only be created against active approved budgets.")

            ref = cls._generate_reference("HMS-COMM")
            cursor.execute("""
                INSERT INTO budget_commitments (
                    commitment_reference, budget_id, cost_centre_id, amount_paise,
                    source_type, source_reference_id, description, status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?)
            """, (ref, payload.budget_id, payload.cost_centre_id, payload.amount_paise, payload.source_type, payload.source_reference_id, payload.description, current_user.get("id", 1)))
            comm_id = cursor.lastrowid

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE institutional_budgets
                SET committed_paise = committed_paise + ?, updated_at = ?
                WHERE id = ?
            """, (payload.amount_paise, now_iso, payload.budget_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM budget_commitments WHERE id = ?", (comm_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 6. EXPENSE MANAGEMENT & PHASE 14 GL INTEGRATION
    # -------------------------------------------------------------------------

    @classmethod
    def _map_expense_to_gl_account(cls, category_id: Optional[int]) -> str:
        mapping = {
            1: "5010",
            2: "5020",
            3: "5030",
            4: "5070",
            5: "5040"
        }
        return mapping.get(category_id, "5080")

    @classmethod
    def list_expenses(
        cls,
        budget_id: Optional[int] = None,
        cost_centre_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM expense_records WHERE 1=1"
            params = []
            if budget_id:
                query += " AND budget_id = ?"
                params.append(budget_id)
            if cost_centre_id:
                query += " AND cost_centre_id = ?"
                params.append(cost_centre_id)
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def get_expense(cls, expense_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM expense_records WHERE id = ?", (expense_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Expense record not found.")
            return dict(row)

    @classmethod
    def create_expense(cls, payload: ExpenseRecordCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            budget = cls.get_budget(payload.budget_id)

            total_paise = payload.amount_paise + payload.tax_amount_paise
            ref = cls._generate_reference("HMS-EXP")

            cursor.execute("""
                INSERT INTO expense_records (
                    expense_reference, expense_date, category_id, cost_centre_id, budget_id,
                    institution_id, campus_id, hostel_id, vendor_id, payee_name,
                    description, amount_paise, tax_amount_paise, payment_method,
                    purchase_order_id, invoice_number, invoice_date,
                    supporting_document_url, status, requested_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?)
            """, (
                ref, payload.expense_date, payload.category_id or budget["budget_category_id"],
                payload.cost_centre_id or budget["cost_centre_id"], payload.budget_id,
                payload.institution_id, payload.campus_id, payload.hostel_id,
                payload.vendor_id, payload.payee_name, payload.description,
                payload.amount_paise, payload.tax_amount_paise, payload.payment_method,
                payload.purchase_order_id, payload.invoice_number, payload.invoice_date,
                payload.supporting_document_url, current_user.get("id", 1)
            ))
            exp_id = cursor.lastrowid
            conn.commit()

            if payload.auto_post_gl and current_user.get("role") in ("superadmin", "admin", "accountant"):
                return cls.decide_expense(exp_id, ExpenseApprovalDecisionDTO(action="APPROVE"), current_user)

            return cls.get_expense(exp_id)

    @classmethod
    def decide_expense(cls, expense_id: int, payload: ExpenseApprovalDecisionDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            expense = cls.get_expense(expense_id)

            approver_id = current_user.get("id", 1)
            action = payload.action.upper()
            now_iso = datetime.now(timezone.utc).isoformat()

            if action == "APPROVE":
                expense_gl_code = cls._map_expense_to_gl_account(expense["category_id"])
                total_paise = expense["amount_paise"] + expense["tax_amount_paise"]

                if expense["vendor_id"] or expense.get("payee_name", "").lower().startswith("supplier"):
                    credit_account = "2110"  # Sundry Creditors
                elif expense["payment_method"].upper() == "CASH":
                    credit_account = "1010"  # Cash in Hand
                else:
                    credit_account = "1020"  # Primary Bank Account SBI

                dr_acc_id = cls._get_account_id(expense_gl_code)
                cr_acc_id = cls._get_account_id(credit_account)

                je_dto = JournalEntryCreateDTO(
                    voucher_type="Payment_Voucher",
                    entry_date=expense["expense_date"],
                    source_module="MANUAL",
                    source_reference_type="EXPENSE",
                    source_reference_id=expense["expense_reference"],
                    narration=f"Expense {expense['expense_reference']} for {expense['description']} - {expense['payee_name']}",
                    lines=[
                        JournalEntryLineItemDTO(
                            account_id=dr_acc_id,
                            entry_type="Debit",
                            amount_paise=total_paise,
                            narration=f"Expense: {expense['description']}"
                        ),
                        JournalEntryLineItemDTO(
                            account_id=cr_acc_id,
                            entry_type="Credit",
                            amount_paise=total_paise,
                            narration=f"Payable/Payment to {expense['payee_name']}"
                        )
                    ]
                )

                je = AccountingService.create_journal_entry(je_dto, current_user, auto_post=True)
                je_id = je.get("id")

                # Update budget utilized balance
                cursor.execute("""
                    UPDATE institutional_budgets
                    SET utilized_paise = utilized_paise + ?, updated_at = ?
                    WHERE id = ?
                """, (total_paise, now_iso, expense["budget_id"]))

                cursor.execute("""
                    UPDATE expense_records
                    SET status = 'Approved', approved_by_user_id = ?, approved_at = ?,
                        paid_at = ?, journal_entry_id = ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, now_iso, je_id, now_iso, expense_id))
            else:
                cursor.execute("""
                    UPDATE expense_records
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = ?,
                        description = description || ' | ' || ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, payload.notes or "Rejected", now_iso, expense_id))

            conn.commit()
            return cls.get_expense(expense_id)

    # -------------------------------------------------------------------------
    # 7. EMPLOYEE REIMBURSEMENTS
    # -------------------------------------------------------------------------

    @classmethod
    def list_reimbursements(cls, employee_user_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM reimbursement_requests WHERE 1=1"
            params = []
            if employee_user_id:
                query += " AND employee_user_id = ?"
                params.append(employee_user_id)
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def create_reimbursement(cls, payload: ReimbursementCreateDTO) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            budget = cls.get_budget(payload.budget_id)
            cat_id = payload.category_id or budget["budget_category_id"]
            cc_id = payload.cost_centre_id or budget.get("cost_centre_id") or 1

            ref = cls._generate_reference("HMS-REIMB")
            cursor.execute("""
                INSERT INTO reimbursement_requests (
                    reimbursement_reference, employee_user_id, expense_date, category_id,
                    cost_centre_id, budget_id, amount_paise, description, receipt_url, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
            """, (
                ref, payload.employee_user_id, payload.expense_date, cat_id,
                cc_id, payload.budget_id, payload.amount_paise,
                payload.description, payload.receipt_url
            ))
            rid = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM reimbursement_requests WHERE id = ?", (rid,)).fetchone())

    @classmethod
    def decide_reimbursement(cls, reimbursement_id: int, payload: ReimbursementDecisionDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM reimbursement_requests WHERE id = ?", (reimbursement_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Reimbursement request not found.")

            approver_id = current_user.get("id", 1)
            action = payload.action.upper()
            now_iso = datetime.now(timezone.utc).isoformat()

            if action == "APPROVE":
                cursor.execute("""
                    UPDATE reimbursement_requests
                    SET status = 'Approved', approved_by_user_id = ?, approved_at = ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, now_iso, reimbursement_id))
            else:
                cursor.execute("""
                    UPDATE reimbursement_requests
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = ?, rejection_reason = ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, payload.notes or "Rejected", now_iso, reimbursement_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM reimbursement_requests WHERE id = ?", (reimbursement_id,)).fetchone())

    @classmethod
    def pay_reimbursement(cls, reimbursement_id: int, payload: ReimbursementPaymentDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM reimbursement_requests WHERE id = ?", (reimbursement_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Reimbursement request not found.")
            reimb = dict(row)
            if reimb["status"] != "Approved":
                raise HTTPException(status_code=400, detail="Reimbursement must be Approved before payment.")

            dr_acc_id = cls._get_account_id("5080")
            cr_acc_id = cls._get_account_id("1020")

            je_dto = JournalEntryCreateDTO(
                voucher_type="Payment_Voucher",
                entry_date=payload.payment_date,
                source_module="MANUAL",
                source_reference_type="REIMBURSEMENT",
                source_reference_id=reimb["reimbursement_reference"],
                narration=f"Reimbursement payment {reimb['reimbursement_reference']} for {reimb['description']}",
                lines=[
                    JournalEntryLineItemDTO(
                        account_id=dr_acc_id,
                        entry_type="Debit",
                        amount_paise=reimb["amount_paise"],
                        narration=f"Employee reimbursement: {reimb['description']}"
                    ),
                    JournalEntryLineItemDTO(
                        account_id=cr_acc_id,
                        entry_type="Credit",
                        amount_paise=reimb["amount_paise"],
                        narration="Bank disbursement to employee"
                    )
                ]
            )
            je = AccountingService.create_journal_entry(je_dto, current_user, auto_post=True)
            je_id = je.get("id")

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE reimbursement_requests
                SET status = 'Paid', payment_reference = ?, journal_entry_id = ?, updated_at = ?
                WHERE id = ?
            """, (payload.payment_reference, je_id, now_iso, reimbursement_id))

            # Update budget
            cursor.execute("""
                UPDATE institutional_budgets
                SET utilized_paise = utilized_paise + ?, updated_at = ?
                WHERE id = ?
            """, (reimb["amount_paise"], now_iso, reimb["budget_id"]))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM reimbursement_requests WHERE id = ?", (reimbursement_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 8. EMPLOYEE & OPERATIONAL ADVANCES & SETTLEMENTS
    # -------------------------------------------------------------------------

    @classmethod
    def list_advances(cls, recipient_user_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM advance_requests WHERE 1=1"
            params = []
            if recipient_user_id:
                query += " AND recipient_user_id = ?"
                params.append(recipient_user_id)
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def create_advance(cls, payload: AdvanceRequestCreateDTO) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ref = cls._generate_reference("HMS-ADV")
            cursor.execute("""
                INSERT INTO advance_requests (
                    advance_reference, recipient_user_id, purpose, requested_paise,
                    approved_paise, disbursed_paise, settled_paise, settlement_deadline, status
                ) VALUES (?, ?, ?, ?, 0, 0, 0, ?, 'Requested')
            """, (
                ref, payload.recipient_user_id, payload.purpose, payload.requested_paise,
                payload.settlement_deadline
            ))
            aid = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM advance_requests WHERE id = ?", (aid,)).fetchone())

    @classmethod
    def decide_advance(cls, advance_id: int, payload: AdvanceApprovalDecisionDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM advance_requests WHERE id = ?", (advance_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Advance request not found.")
            adv = dict(row)

            approver_id = current_user.get("id", 1)
            action = payload.action.upper()
            now_iso = datetime.now(timezone.utc).isoformat()

            if action == "APPROVE":
                appr_amt = payload.approved_paise if payload.approved_paise is not None else adv["requested_paise"]
                cursor.execute("""
                    UPDATE advance_requests
                    SET status = 'Approved', approved_paise = ?, approved_by_user_id = ?, approved_at = ?, updated_at = ?
                    WHERE id = ?
                """, (appr_amt, approver_id, now_iso, now_iso, advance_id))
            else:
                cursor.execute("""
                    UPDATE advance_requests
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, now_iso, advance_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM advance_requests WHERE id = ?", (advance_id,)).fetchone())

    @classmethod
    def disburse_advance(cls, advance_id: int, payload: AdvanceDisburseDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM advance_requests WHERE id = ?", (advance_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Advance request not found.")
            adv = dict(row)
            if adv["status"] != "Approved":
                raise HTTPException(status_code=400, detail="Advance must be Approved prior to disbursement.")

            credit_acct = "1010" if payload.disbursement_method.upper() == "CASH" else "1020"
            disb_paise = adv["approved_paise"] or adv["requested_paise"]

            dr_acc_id = cls._get_account_id("1210")
            cr_acc_id = cls._get_account_id(credit_acct)

            je_dto = JournalEntryCreateDTO(
                voucher_type="Payment_Voucher",
                entry_date=payload.disbursement_date,
                source_module="MANUAL",
                source_reference_type="ADVANCE",
                source_reference_id=adv["advance_reference"],
                narration=f"Disbursement of advance {adv['advance_reference']} for {adv['purpose']}",
                lines=[
                    JournalEntryLineItemDTO(
                        account_id=dr_acc_id,
                        entry_type="Debit",
                        amount_paise=disb_paise,
                        narration=f"Advance disbursement: {adv['purpose']}"
                    ),
                    JournalEntryLineItemDTO(
                        account_id=cr_acc_id,
                        entry_type="Credit",
                        amount_paise=disb_paise,
                        narration=f"Disbursed via {payload.disbursement_method}"
                    )
                ]
            )
            je = AccountingService.create_journal_entry(je_dto, current_user, auto_post=True)
            je_id = je.get("id")

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE advance_requests
                SET status = 'Disbursed', disbursed_paise = ?, disbursed_at = ?, journal_entry_id = ?, updated_at = ?
                WHERE id = ?
            """, (disb_paise, now_iso, je_id, now_iso, advance_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM advance_requests WHERE id = ?", (advance_id,)).fetchone())

    @classmethod
    def settle_advance(cls, payload: AdvanceSettlementCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM advance_requests WHERE id = ?", (payload.advance_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Advance request not found.")
            adv = dict(row)
            if adv["status"] not in ("Disbursed", "Partially_Settled"):
                raise HTTPException(status_code=400, detail="Only Disbursed or Partially_Settled advances can be settled.")

            rem_bal = adv["disbursed_paise"] - adv["settled_paise"]
            total_settlement = payload.settlement_amount_paise + payload.return_cash_paise
            if total_settlement <= 0 or total_settlement > rem_bal:
                raise HTTPException(
                    status_code=400,
                    detail=f"Settlement amount ({total_settlement} paise) cannot exceed remaining balance ({rem_bal} paise)."
                )

            ref = cls._generate_reference("HMS-ADVSET")
            lines = []
            if payload.settlement_amount_paise > 0:
                lines.append(JournalEntryLineItemDTO(
                    account_id=cls._get_account_id("5080"),
                    entry_type="Debit",
                    amount_paise=payload.settlement_amount_paise,
                    narration=f"Settlement expense: {payload.notes or 'Advance settlement'}"
                ))
            if payload.return_cash_paise > 0:
                lines.append(JournalEntryLineItemDTO(
                    account_id=cls._get_account_id("1020"),
                    entry_type="Debit",
                    amount_paise=payload.return_cash_paise,
                    narration="Unutilized advance cash returned to bank"
                ))
            lines.append(JournalEntryLineItemDTO(
                account_id=cls._get_account_id("1210"),
                entry_type="Credit",
                amount_paise=total_settlement,
                narration=f"Advance settled against {adv['advance_reference']}"
            ))

            today_str = date.today().isoformat()
            je_dto = JournalEntryCreateDTO(
                voucher_type="General_Journal",
                entry_date=today_str,
                source_module="MANUAL",
                source_reference_type="ADVANCE_SETTLEMENT",
                source_reference_id=ref,
                narration=f"Advance Settlement {ref} for {adv['advance_reference']}",
                lines=lines
            )
            AccountingService.create_journal_entry(je_dto, current_user, auto_post=True)

            cursor.execute("""
                INSERT INTO advance_settlements (
                    settlement_reference, advance_id, settlement_amount_paise,
                    return_cash_paise, notes, approved_by_user_id, settled_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                ref, payload.advance_id, payload.settlement_amount_paise,
                payload.return_cash_paise, payload.notes, current_user.get("id", 1), datetime.now(timezone.utc).isoformat()
            ))
            set_id = cursor.lastrowid

            # Update advance request balances
            new_settled = adv["settled_paise"] + total_settlement
            new_status = "Settled" if new_settled >= adv["disbursed_paise"] else "Partially_Settled"
            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE advance_requests
                SET settled_paise = ?, status = ?, updated_at = ?
                WHERE id = ?
            """, (new_settled, new_status, now_iso, adv["id"]))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM advance_settlements WHERE id = ?", (set_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 9. VENDOR INVOICES & 3-WAY MATCHING
    # -------------------------------------------------------------------------

    @classmethod
    def list_vendor_invoices(cls, vendor_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM vendor_invoices WHERE 1=1"
            params = []
            if vendor_id:
                query += " AND vendor_id = ?"
                params.append(vendor_id)
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def get_vendor_invoice(cls, invoice_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM vendor_invoices WHERE id = ?", (invoice_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Vendor invoice not found.")
            d = dict(row)
            d["balance_paise"] = max(0, d["total_amount_paise"] - d.get("paid_amount_paise", 0))
            return d

    @classmethod
    def create_vendor_invoice(cls, payload: VendorInvoiceCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            total_paise = payload.subtotal_paise + payload.tax_paise
            ref = cls._generate_reference("HMS-VINV")

            cursor.execute("""
                INSERT INTO vendor_invoices (
                    invoice_reference, invoice_number, vendor_id, po_id,
                    invoice_date, due_date, subtotal_paise, tax_paise,
                    total_amount_paise, paid_amount_paise, match_status, status,
                    supporting_document_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'Pending', 'Draft', ?)
            """, (
                ref, payload.invoice_number, payload.vendor_id, payload.po_id,
                payload.invoice_date, payload.due_date, payload.subtotal_paise, payload.tax_paise,
                total_paise, payload.supporting_document_url
            ))
            inv_id = cursor.lastrowid
            conn.commit()
            return cls.get_vendor_invoice(inv_id)

    @classmethod
    def run_three_way_match(cls, invoice_id: int, current_user: Dict[str, Any]) -> ThreeWayMatchResultDTO:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            inv = cls.get_vendor_invoice(invoice_id)
            po_id = inv.get("po_id")

            if not po_id:
                result = ThreeWayMatchResultDTO(
                    invoice_id=invoice_id,
                    po_id=None,
                    po_matched=False,
                    grn_matched=False,
                    amount_matched=False,
                    status="Exempt",
                    po_amount_paise=None,
                    grn_received_quantity=None,
                    invoice_amount_paise=inv["total_amount_paise"],
                    discrepancy_details=["Direct invoice without linked Purchase Order. Match exempt."]
                )
                cursor.execute("""
                    UPDATE vendor_invoices
                    SET match_status = 'Exempt', mismatch_notes = ?, updated_at = ?
                    WHERE id = ?
                """, ("; ".join(result.discrepancy_details), datetime.now(timezone.utc).isoformat(), invoice_id))
                conn.commit()
                return result

            # Fetch PO
            po = cursor.execute("SELECT * FROM purchase_orders WHERE id = ?", (po_id,)).fetchone()
            if not po:
                result = ThreeWayMatchResultDTO(
                    invoice_id=invoice_id,
                    po_id=po_id,
                    po_matched=False,
                    grn_matched=False,
                    amount_matched=False,
                    status="Mismatch",
                    po_amount_paise=None,
                    grn_received_quantity=None,
                    invoice_amount_paise=inv["total_amount_paise"],
                    discrepancy_details=[f"Purchase order #{po_id} not found in database."]
                )
                cursor.execute("UPDATE vendor_invoices SET match_status = 'Mismatch' WHERE id = ?", (invoice_id,))
                conn.commit()
                return result

            po_dict = dict(po)
            po_amount = po_dict.get("total_amount_paise", 0)

            # Check Goods Receipt in goods_receipt_notes and inventory_transactions
            grn_notes = cursor.execute("SELECT * FROM goods_receipt_notes WHERE po_id = ?", (po_id,)).fetchall()
            grn_rows = cursor.execute(
                "SELECT * FROM inventory_transactions WHERE transaction_type IN ('PURCHASE', 'RECEIPT', 'STOCK_IN') AND (notes LIKE ? OR invoice_reference LIKE ?)",
                (f"%{po_dict.get('po_number', '')}%", f"%{po_dict.get('po_number', '')}%")
            ).fetchall()

            grn_qty = sum(float(r["total_received_items"]) for r in grn_notes) if grn_notes else (sum(float(r["quantity"]) for r in grn_rows) if grn_rows else 0.0)

            discrepancies = []
            po_matched = True
            amount_matched = True
            grn_matched = True

            variance = abs(po_amount - inv["total_amount_paise"])
            if po_amount > 0 and (variance / po_amount) > 0.02:
                amount_matched = False
                discrepancies.append(f"Invoice amount ({inv['total_amount_paise']}) exceeds PO amount ({po_amount}) by {variance} paise (>2% tolerance).")

            if not grn_rows and not grn_notes and po_dict.get("status") != "COMPLETED":
                grn_matched = False
                discrepancies.append("No goods receipt notes (GRN) or stock-in records found for this PO.")

            final_status = "Matched" if (amount_matched and (grn_matched or po_dict.get("status") == "COMPLETED")) else "Mismatch"

            result = ThreeWayMatchResultDTO(
                invoice_id=invoice_id,
                po_id=po_id,
                po_matched=po_matched,
                grn_matched=grn_matched,
                amount_matched=amount_matched,
                status=final_status,
                po_amount_paise=po_amount,
                grn_received_quantity=grn_qty,
                invoice_amount_paise=inv["total_amount_paise"],
                discrepancy_details=discrepancies
            )

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE vendor_invoices
                SET match_status = ?, mismatch_notes = ?, verified_by_user_id = ?, updated_at = ?
                WHERE id = ?
            """, (final_status, "; ".join(discrepancies) if discrepancies else "Matched successfully", current_user.get("id", 1), now_iso, invoice_id))
            conn.commit()
            return result

    @classmethod
    def approve_vendor_invoice(cls, invoice_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            inv = cls.get_vendor_invoice(invoice_id)

            total_paise = inv["total_amount_paise"]
            dr_acc_id = cls._get_account_id("5010")
            cr_acc_id = cls._get_account_id("2110")

            je_dto = JournalEntryCreateDTO(
                voucher_type="General_Journal",
                entry_date=inv["invoice_date"],
                source_module="MANUAL",
                source_reference_type="VENDOR_INVOICE",
                source_reference_id=inv["invoice_reference"],
                narration=f"Vendor invoice {inv['invoice_reference']} for PO #{inv.get('po_id') or 'Direct'} (Inv #{inv['invoice_number']})",
                lines=[
                    JournalEntryLineItemDTO(
                        account_id=dr_acc_id,
                        entry_type="Debit",
                        amount_paise=total_paise,
                        narration=f"Vendor invoice purchase: Inv #{inv['invoice_number']}"
                    ),
                    JournalEntryLineItemDTO(
                        account_id=cr_acc_id,
                        entry_type="Credit",
                        amount_paise=total_paise,
                        narration=f"Liability to vendor #{inv['vendor_id']}"
                    )
                ]
            )
            je = AccountingService.create_journal_entry(je_dto, current_user, auto_post=True)
            je_id = je.get("id")

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE vendor_invoices
                SET status = 'Approved', approved_by_user_id = ?, approved_at = ?, journal_entry_id = ?, updated_at = ?
                WHERE id = ?
            """, (current_user.get("id", 1), now_iso, je_id, now_iso, invoice_id))
            conn.commit()
            return cls.get_vendor_invoice(invoice_id)

    # -------------------------------------------------------------------------
    # 10. VENDOR PAYMENT REQUESTS & SETTLEMENTS
    # -------------------------------------------------------------------------

    @classmethod
    def list_payment_requests(cls, vendor_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM vendor_payment_requests WHERE 1=1"
            params = []
            if vendor_id:
                query += " AND vendor_id = ?"
                params.append(vendor_id)
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def create_payment_request(cls, payload: VendorPaymentRequestCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            inv = cls.get_vendor_invoice(payload.invoice_id)

            if payload.requested_amount_paise > inv["balance_paise"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Payment request amount ({payload.requested_amount_paise} paise) exceeds outstanding invoice balance ({inv['balance_paise']} paise)."
                )

            ref = cls._generate_reference("HMS-VPMT")
            cursor.execute("""
                INSERT INTO vendor_payment_requests (
                    payment_reference, vendor_id, invoice_id, requested_amount_paise,
                    payment_method, bank_account_id, beneficiary_details_json,
                    status, requested_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Draft', ?)
            """, (
                ref, payload.vendor_id, payload.invoice_id, payload.requested_amount_paise,
                payload.payment_method, payload.bank_account_id, payload.beneficiary_details_json,
                current_user.get("id", 1)
            ))
            pmt_id = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM vendor_payment_requests WHERE id = ?", (pmt_id,)).fetchone())

    @classmethod
    def decide_payment_request(cls, payment_id: int, payload: VendorPaymentApprovalDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM vendor_payment_requests WHERE id = ?", (payment_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Vendor payment request not found.")
            pmt = dict(row)

            approver_id = current_user.get("id", 1)
            if pmt["requested_by_user_id"] == approver_id and current_user.get("role") != "superadmin":
                raise HTTPException(status_code=403, detail="Segregation of Duties: Creator cannot approve their own payment request.")

            action = payload.action.upper()
            now_iso = datetime.now(timezone.utc).isoformat()

            if action == "APPROVE":
                cursor.execute("""
                    UPDATE vendor_payment_requests
                    SET status = 'Approved', approved_by_user_id = ?, approved_at = ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, now_iso, payment_id))
            else:
                cursor.execute("""
                    UPDATE vendor_payment_requests
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = ?, failure_reason = ?, updated_at = ?
                    WHERE id = ?
                """, (approver_id, now_iso, payload.notes or "Rejected", now_iso, payment_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM vendor_payment_requests WHERE id = ?", (payment_id,)).fetchone())

    @classmethod
    def settle_vendor_payment(cls, payment_id: int, payload: VendorPaymentSettleDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM vendor_payment_requests WHERE id = ?", (payment_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Payment request not found.")
            pmt = dict(row)
            if pmt["status"] not in ("Approved", "Processing"):
                raise HTTPException(status_code=400, detail="Only Approved payment requests can be settled.")

            inv = cls.get_vendor_invoice(pmt["invoice_id"])

            dr_acc_id = cls._get_account_id("2110")
            cr_acc_id = cls._get_account_id("1020")

            settle_date = payload.settled_at[:10] if payload.settled_at else date.today().isoformat()
            je_dto = JournalEntryCreateDTO(
                voucher_type="Payment_Voucher",
                entry_date=settle_date,
                source_module="MANUAL",
                source_reference_type="VENDOR_PAYMENT",
                source_reference_id=pmt["payment_reference"],
                narration=f"Vendor payment {pmt['payment_reference']} to vendor #{pmt['vendor_id']} for invoice #{inv['invoice_number']} (Ref: {payload.transaction_reference})",
                lines=[
                    JournalEntryLineItemDTO(
                        account_id=dr_acc_id,
                        entry_type="Debit",
                        amount_paise=pmt["requested_amount_paise"],
                        narration=f"Liquidation of vendor liability: Inv #{inv['invoice_number']}"
                    ),
                    JournalEntryLineItemDTO(
                        account_id=cr_acc_id,
                        entry_type="Credit",
                        amount_paise=pmt["requested_amount_paise"],
                        narration=f"Settlement via {payload.transaction_reference}"
                    )
                ]
            )
            je = AccountingService.create_journal_entry(je_dto, current_user, auto_post=True)
            je_id = je.get("id")

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE vendor_payment_requests
                SET status = 'Settled', transaction_reference = ?, settled_at = ?, journal_entry_id = ?, updated_at = ?
                WHERE id = ?
            """, (payload.transaction_reference, payload.settled_at, je_id, now_iso, payment_id))

            new_paid = inv["paid_amount_paise"] + pmt["requested_amount_paise"]
            inv_status = "Paid" if new_paid >= inv["total_amount_paise"] else "Partially_Paid"

            cursor.execute("""
                UPDATE vendor_invoices
                SET paid_amount_paise = ?, status = ?, updated_at = ?
                WHERE id = ?
            """, (new_paid, inv_status, now_iso, inv["id"]))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM vendor_payment_requests WHERE id = ?", (payment_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 11. FINANCIAL CONTROL, AUDITING, DASHBOARD & CSV EXPORTS
    # -------------------------------------------------------------------------

    @classmethod
    def get_budget_vs_actual(cls, financial_year_id: Optional[int] = None) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            fy_query = "SELECT * FROM financial_years WHERE is_current = 1 LIMIT 1"
            fy_row = cursor.execute(fy_query).fetchone()
            fy_name = fy_row["name"] if fy_row else "Current FY"
            actual_fy_id = financial_year_id or (fy_row["id"] if fy_row else 1)

            budgets = cursor.execute("""
                SELECT b.*, c.name as category_name, cc.name as cost_centre_name
                FROM institutional_budgets b
                LEFT JOIN budget_categories c ON b.budget_category_id = c.id
                LEFT JOIN cost_centres cc ON b.cost_centre_id = cc.id
                WHERE b.financial_year_id = ?
            """, (actual_fy_id,)).fetchall()

            items = []
            tot_alloc = 0
            tot_appr = 0
            tot_comm = 0
            tot_util = 0
            tot_rem = 0

            for b in budgets:
                bd = dict(b)
                appr = bd["approved_paise"] or bd["allocated_paise"]
                util = bd["utilized_paise"]
                comm = bd["committed_paise"]
                rev = bd["revised_paise"] or appr
                rem = max(0, rev - comm - util)

                pct = round((util / appr * 100), 2) if appr > 0 else 0.0
                if pct >= 100.0:
                    alert = "Overspent"
                elif pct >= bd.get("warning_threshold_pct", 80.0):
                    alert = "Warning"
                else:
                    alert = "Normal"

                tot_alloc += bd["allocated_paise"]
                tot_appr += appr
                tot_comm += comm
                tot_util += util
                tot_rem += rem

                items.append({
                    "budget_id": bd["id"],
                    "budget_reference": bd["budget_reference"],
                    "budget_name": bd["budget_name"],
                    "category_name": bd["category_name"] or "General",
                    "cost_centre_name": bd["cost_centre_name"],
                    "allocated_paise": bd["allocated_paise"],
                    "approved_paise": appr,
                    "revised_paise": rev,
                    "committed_paise": comm,
                    "utilized_paise": util,
                    "remaining_paise": rem,
                    "utilization_percentage": pct,
                    "status_alert": alert
                })

            overall_pct = round((tot_util / tot_appr * 100), 2) if tot_appr > 0 else 0.0

            return {
                "financial_year": fy_name,
                "total_allocated_paise": tot_alloc,
                "total_approved_paise": tot_appr,
                "total_committed_paise": tot_comm,
                "total_utilized_paise": tot_util,
                "total_remaining_paise": tot_rem,
                "overall_utilization_percentage": overall_pct,
                "items": items
            }

    @classmethod
    def get_vendor_ageing(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            invoices = cursor.execute("""
                SELECT vi.vendor_id, s.name as vendor_name, (vi.total_amount_paise - vi.paid_amount_paise) as balance_paise, vi.due_date
                FROM vendor_invoices vi
                LEFT JOIN suppliers s ON vi.vendor_id = s.id
                WHERE (vi.total_amount_paise - vi.paid_amount_paise) > 0 AND vi.status NOT IN ('Paid', 'Cancelled')
            """).fetchall()

            vendor_buckets: Dict[int, Dict[str, Any]] = {}
            today = date.today()

            for row in invoices:
                vid = row["vendor_id"]
                vname = row["vendor_name"] or f"Vendor #{vid}"
                bal = row["balance_paise"]
                due_date_str = row["due_date"]

                try:
                    due_d = datetime.strptime(due_date_str, "%Y-%m-%d").date()
                    days_overdue = (today - due_d).days
                except Exception:
                    days_overdue = 0

                if vid not in vendor_buckets:
                    vendor_buckets[vid] = {
                        "vendor_id": vid,
                        "vendor_name": vname,
                        "current_paise": 0,
                        "days_31_60_paise": 0,
                        "days_61_90_paise": 0,
                        "over_90_days_paise": 0,
                        "total_outstanding_paise": 0
                    }

                b = vendor_buckets[vid]
                b["total_outstanding_paise"] += bal
                if days_overdue <= 30:
                    b["current_paise"] += bal
                elif days_overdue <= 60:
                    b["days_31_60_paise"] += bal
                elif days_overdue <= 90:
                    b["days_61_90_paise"] += bal
                else:
                    b["over_90_days_paise"] += bal

            return list(vendor_buckets.values())

    @classmethod
    def get_dashboard_overview(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            b_row = cursor.execute("""
                SELECT count(*) as cnt,
                       coalesce(sum(approved_paise), 0) as total_approved,
                       coalesce(sum(utilized_paise), 0) as total_utilized,
                       coalesce(sum(committed_paise), 0) as total_committed
                FROM institutional_budgets
                WHERE status IN ('Active', 'Approved')
            """).fetchone()

            cnt = b_row["cnt"]
            appr = b_row["total_approved"]
            util = b_row["total_utilized"]
            comm = b_row["total_committed"]
            rate = round((util / appr * 100), 2) if appr > 0 else 0.0

            pend_exp = cursor.execute("SELECT coalesce(sum(amount_paise + tax_amount_paise), 0) FROM expense_records WHERE status = 'Submitted'").fetchone()[0]
            pend_vinv = cursor.execute("SELECT coalesce(sum(total_amount_paise - paid_amount_paise), 0) FROM vendor_invoices WHERE status IN ('Draft', 'Verified')").fetchone()[0]
            pend_reimb = cursor.execute("SELECT coalesce(sum(amount_paise), 0) FROM reimbursement_requests WHERE status = 'Submitted'").fetchone()[0]
            unsettled_adv = cursor.execute("SELECT coalesce(sum(disbursed_paise - settled_paise), 0) FROM advance_requests WHERE status IN ('Disbursed', 'Partially_Settled')").fetchone()[0]
            overdue_adv_cnt = 0

            recent_exp = cursor.execute("SELECT * FROM expense_records ORDER BY id DESC LIMIT 5").fetchall()

            return {
                "active_budgets_count": cnt,
                "total_budget_approved_paise": appr,
                "total_budget_utilized_paise": util,
                "total_budget_committed_paise": comm,
                "budget_utilization_rate": rate,
                "pending_approvals_count": 0,
                "pending_expenses_paise": pend_exp,
                "pending_vendor_invoices_paise": pend_vinv,
                "pending_reimbursements_paise": pend_reimb,
                "unsettled_advances_paise": unsettled_adv,
                "overdue_advances_count": overdue_adv_cnt,
                "recent_expenses": [dict(r) for r in recent_exp]
            }

    @classmethod
    def export_budget_vs_actual_csv(cls, financial_year_id: Optional[int] = None) -> str:
        data = cls.get_budget_vs_actual(financial_year_id)
        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow(["Financial Year", data["financial_year"]])
        writer.writerow([])
        writer.writerow([
            "Budget Reference", "Budget Name", "Category", "Cost Centre",
            "Allocated (INR)", "Approved (INR)", "Committed (INR)", "Utilized (INR)",
            "Remaining (INR)", "Utilization %", "Status Alert"
        ])

        for it in data["items"]:
            writer.writerow([
                it["budget_reference"],
                it["budget_name"],
                it["category_name"],
                it["cost_centre_name"] or "N/A",
                f"{it['allocated_paise']/100:.2f}",
                f"{it['approved_paise']/100:.2f}",
                f"{it['committed_paise']/100:.2f}",
                f"{it['utilized_paise']/100:.2f}",
                f"{it['remaining_paise']/100:.2f}",
                f"{it['utilization_percentage']:.2f}%",
                it["status_alert"]
            ])

        writer.writerow([])
        writer.writerow([
            "TOTAL", "", "", "",
            f"{data['total_allocated_paise']/100:.2f}",
            f"{data['total_approved_paise']/100:.2f}",
            f"{data['total_committed_paise']/100:.2f}",
            f"{data['total_utilized_paise']/100:.2f}",
            f"{data['total_remaining_paise']/100:.2f}",
            f"{data['overall_utilization_percentage']:.2f}%",
            ""
        ])

        return output.getvalue()
