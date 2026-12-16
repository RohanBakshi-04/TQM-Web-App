"""Module 3.7 / Phase 14: Complete Accounting, General Ledger, Chart of Accounts & Financial Statements Service.
Enforces double-entry bookkeeping (Debits = Credits), immutable posted ledgers, maker-checker controls,
operational integrations, bank reconciliation, and dynamic financial statements (Trial Balance, P&L, Balance Sheet, Cash Flow).
"""

import os
import csv
import io
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, date, timezone
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.accounting_dto import (
    ChartOfAccountCreateDTO, ChartOfAccountUpdateDTO,
    FinancialYearCreateDTO, AccountingPeriodStatusUpdateDTO,
    JournalEntryCreateDTO, JournalEntryLineItemDTO,
    JournalEntryDecisionDTO, JournalEntryReverseDTO,
    BankAccountCreateDTO, BankStatementImportDTO, BankReconciliationCreateDTO
)

logger = logging.getLogger("hms_accounting")


class AccountingService:
    """Enterprise Double-Entry Accounting and General Ledger Service."""

    # -------------------------------------------------------------------------
    # 1. FINANCIAL YEARS & ACCOUNTING PERIODS
    # -------------------------------------------------------------------------

    @classmethod
    def create_financial_year(cls, payload: FinancialYearCreateDTO) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM financial_years WHERE name = ?", (payload.name,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Financial year '{payload.name}' already exists.")

            if payload.is_current:
                cursor.execute("UPDATE financial_years SET is_current = 0 WHERE is_current = 1")

            cursor.execute("""
                INSERT INTO financial_years (name, start_date, end_date, status, is_current)
                VALUES (?, ?, ?, 'Active', ?)
            """, (payload.name, payload.start_date, payload.end_date, 1 if payload.is_current else 0))
            fy_id = cursor.lastrowid

            # Automatically generate 12 monthly periods
            try:
                start_dt = datetime.strptime(payload.start_date, "%Y-%m-%d")
                for i in range(12):
                    p_num = i + 1
                    # Approximate month arithmetic
                    m = (start_dt.month - 1 + i) % 12 + 1
                    y = start_dt.year + ((start_dt.month - 1 + i) // 12)
                    p_name = f"{y}-{m:02d}"
                    p_start = f"{y}-{m:02d}-01"
                    # End of month
                    if m == 12:
                        p_end = f"{y}-12-31"
                    elif m in [4, 6, 9, 11]:
                        p_end = f"{y}-{m:02d}-30"
                    elif m == 2:
                        p_end = f"{y}-02-28"
                    else:
                        p_end = f"{y}-{m:02d}-31"

                    cursor.execute("""
                        INSERT INTO accounting_periods (financial_year_id, period_name, period_number, start_date, end_date, status)
                        VALUES (?, ?, ?, ?, ?, 'Open')
                    """, (fy_id, p_name, p_num, p_start, p_end))
            except Exception as e:
                logger.warning(f"Could not auto-generate periods: {e}")

            conn.commit()
            return dict(cursor.execute("SELECT * FROM financial_years WHERE id = ?", (fy_id,)).fetchone())

    @classmethod
    def list_financial_years(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            rows = cursor.execute("SELECT * FROM financial_years ORDER BY start_date DESC").fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def list_accounting_periods(cls, financial_year_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM accounting_periods WHERE 1=1"
            params = []
            if financial_year_id:
                query += " AND financial_year_id = ?"
                params.append(financial_year_id)
            query += " ORDER BY start_date ASC"
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def update_period_status(cls, period_id: int, payload: AccountingPeriodStatusUpdateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            p = cursor.execute("SELECT * FROM accounting_periods WHERE id = ?", (period_id,)).fetchone()
            if not p:
                raise HTTPException(status_code=404, detail="Accounting period not found.")
            p = dict(p)

            target_status = "Open"
            if payload.action in ["Close", "Lock"]:
                target_status = "Closed" if payload.action == "Close" else "Locked"
            elif payload.action in ["Open", "Reopen"]:
                target_status = "Open"

            user_id = current_user.get("user_id") or current_user.get("id")
            cursor.execute("""
                UPDATE accounting_periods
                SET status = ?, closed_by_user_id = ?, closed_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (target_status, user_id, period_id))
            conn.commit()
            return dict(cursor.execute("SELECT * FROM accounting_periods WHERE id = ?", (period_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 2. CHART OF ACCOUNTS (COA)
    # -------------------------------------------------------------------------

    @classmethod
    def create_account(cls, payload: ChartOfAccountCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Check duplicate account code in institution
            existing = cursor.execute(
                "SELECT id FROM chart_of_accounts WHERE account_code = ? AND institution_id = ?",
                (payload.account_code, payload.institution_id or 1)
            ).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Account code '{payload.account_code}' already exists in this institution.")

            # Validate parent account if provided
            if payload.parent_account_id:
                parent = cursor.execute("SELECT id FROM chart_of_accounts WHERE id = ?", (payload.parent_account_id,)).fetchone()
                if not parent:
                    raise HTTPException(status_code=400, detail="Parent account not found.")

            cursor.execute("""
                INSERT INTO chart_of_accounts (
                    account_code, account_name, account_type, subcategory, parent_account_id,
                    normal_balance, description, institution_id, campus_id, opening_balance_paise,
                    current_balance_paise, is_active, is_reconcilable, is_system_account
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 0)
            """, (
                payload.account_code, payload.account_name, payload.account_type, payload.subcategory,
                payload.parent_account_id, payload.normal_balance, payload.description,
                payload.institution_id or 1, payload.campus_id or 1, payload.opening_balance_paise,
                payload.opening_balance_paise, 1 if payload.is_reconcilable else 0
            ))
            acc_id = cursor.lastrowid

            # Preserve double-entry equation for opening balance
            if payload.opening_balance_paise > 0 and payload.account_code != "3010":
                fb = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '3010'").fetchone()
                if fb:
                    delta = payload.opening_balance_paise if payload.normal_balance == "Debit" else -payload.opening_balance_paise
                    cursor.execute("""
                        UPDATE chart_of_accounts
                        SET opening_balance_paise = opening_balance_paise + ?,
                            current_balance_paise = current_balance_paise + ?,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (delta, delta, fb[0]))

            conn.commit()
            return cls.get_account(acc_id)

    @classmethod
    def get_account(cls, account_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM chart_of_accounts WHERE id = ?", (account_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Chart of accounts record not found.")
            res = dict(row)
            res["opening_balance_inr"] = round(res["opening_balance_paise"] / 100.0, 2)
            res["current_balance_inr"] = round(res["current_balance_paise"] / 100.0, 2)
            return res

    @classmethod
    def list_accounts(cls, account_type: Optional[str] = None, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM chart_of_accounts WHERE 1=1"
            params = []
            if account_type:
                query += " AND account_type = ?"
                params.append(account_type)
            if is_active is not None:
                query += " AND is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY account_code ASC"
            rows = cursor.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["opening_balance_inr"] = round(d["opening_balance_paise"] / 100.0, 2)
                d["current_balance_inr"] = round(d["current_balance_paise"] / 100.0, 2)
                result.append(d)
            return result

    @classmethod
    def update_account(cls, account_id: int, payload: ChartOfAccountUpdateDTO) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            acc = cls.get_account(account_id)
            updates = []
            params = []
            if payload.account_name is not None:
                updates.append("account_name = ?")
                params.append(payload.account_name)
            if payload.subcategory is not None:
                updates.append("subcategory = ?")
                params.append(payload.subcategory)
            if payload.description is not None:
                updates.append("description = ?")
                params.append(payload.description)
            if payload.is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if payload.is_active else 0)
            if payload.is_reconcilable is not None:
                updates.append("is_reconcilable = ?")
                params.append(1 if payload.is_reconcilable else 0)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(account_id)
                cursor.execute(f"UPDATE chart_of_accounts SET {', '.join(updates)} WHERE id = ?", params)
                conn.commit()
            return cls.get_account(account_id)

    @classmethod
    def delete_account(cls, account_id: int):
        with get_db_connection() as conn:
            cursor = conn.cursor()
            acc = cls.get_account(account_id)
            if acc["is_system_account"]:
                raise HTTPException(status_code=400, detail="Protected system account cannot be deleted.")

            # Check if transactions exist
            tx_count = cursor.execute("SELECT count(*) FROM journal_entry_lines WHERE account_id = ?", (account_id,)).fetchone()[0]
            if tx_count > 0:
                raise HTTPException(status_code=400, detail="Cannot delete account with posted transaction history. Mark inactive instead.")

            cursor.execute("DELETE FROM chart_of_accounts WHERE id = ?", (account_id,))
            conn.commit()
            return {"message": "Account successfully deleted."}

    # -------------------------------------------------------------------------
    # 3. JOURNAL ENTRIES & DOUBLE-ENTRY POSTING ENGINE
    # -------------------------------------------------------------------------

    @classmethod
    def _get_or_create_voucher_number(cls, cursor, voucher_type: str, entry_date: str) -> str:
        ym = entry_date[:7].replace("-", "")
        prefix_map = {
            "General_Journal": "JV",
            "Payment_Voucher": "PV",
            "Receipt_Voucher": "RV",
            "Contra_Voucher": "CV",
            "Adjustment_Voucher": "ADJ",
            "Credit_Note": "CN",
            "Debit_Note": "DN",
            "Reversal_Voucher": "REV",
            "Opening_Balance_Voucher": "OBV",
            "Depreciation_Voucher": "DEP"
        }
        prefix = prefix_map.get(voucher_type, "JV")
        row = cursor.execute(
            "SELECT next_number, padding FROM voucher_sequences WHERE voucher_type = ? AND fiscal_year = ?",
            (voucher_type, ym)
        ).fetchone()

        if row:
            num = row[0]
            pad = row[1]
            cursor.execute(
                "UPDATE voucher_sequences SET next_number = next_number + 1, updated_at = CURRENT_TIMESTAMP WHERE voucher_type = ? AND fiscal_year = ?",
                (voucher_type, ym)
            )
        else:
            num = 1
            pad = 6
            cursor.execute(
                "INSERT INTO voucher_sequences (voucher_type, prefix, fiscal_year, next_number, padding) VALUES (?, ?, ?, 2, ?)",
                (voucher_type, prefix, ym, pad)
            )

        return f"HMS-{prefix}-{ym}-{str(num).zfill(pad)}"

    @classmethod
    def create_journal_entry(
        cls,
        payload: JournalEntryCreateDTO,
        current_user: Dict[str, Any],
        auto_post: bool = False
    ) -> Dict[str, Any]:
        """Core Double-Entry Validation and Journal Creation."""
        # 1. Double-Entry Invariant: Debits == Credits > 0
        total_debit = sum(line.amount_paise for line in payload.lines if line.entry_type == "Debit")
        total_credit = sum(line.amount_paise for line in payload.lines if line.entry_type == "Credit")

        if total_debit != total_credit or total_debit <= 0:
            raise HTTPException(
                status_code=400,
                detail=f"Double-entry bookkeeping error: Total Debits ({total_debit} paise) must exactly equal Total Credits ({total_credit} paise) and be greater than 0."
            )

        with get_db_connection() as conn:
            cursor = conn.cursor()

            # 2. Check for duplicate operational source posting (Idempotency)
            if payload.source_module != "MANUAL" and payload.source_reference_id:
                dup = cursor.execute(
                    "SELECT id, entry_number FROM journal_entries WHERE source_module = ? AND source_reference_id = ?",
                    (payload.source_module, payload.source_reference_id)
                ).fetchone()
                if dup:
                    return cls.get_journal_entry(dup[0])

            # 3. Locate open accounting period for transaction date
            period = cursor.execute(
                "SELECT id, financial_year_id, status FROM accounting_periods WHERE start_date <= ? AND end_date >= ?",
                (payload.entry_date, payload.entry_date)
            ).fetchone()
            if not period:
                raise HTTPException(status_code=400, detail=f"No accounting period found covering transaction date '{payload.entry_date}'.")

            period_id, fy_id, p_status = period[0], period[1], period[2]
            if p_status in ["Closed", "Locked"]:
                raise HTTPException(status_code=400, detail=f"Cannot post transaction into {p_status} accounting period.")

            # 4. Generate unique voucher number
            entry_number = cls._get_or_create_voucher_number(cursor, payload.voucher_type, payload.entry_date)
            user_id = current_user.get("user_id") or current_user.get("id") or 1
            initial_status = "Posted" if auto_post else "Draft"

            cursor.execute("""
                INSERT INTO journal_entries (
                    entry_number, voucher_type, entry_date, financial_year_id, accounting_period_id,
                    narration, source_module, source_reference_id, source_reference_type,
                    total_debit_paise, total_credit_paise, status, created_by_user_id,
                    posted_by_user_id, posted_at, supporting_document_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                entry_number, payload.voucher_type, payload.entry_date, fy_id, period_id,
                payload.narration, payload.source_module, payload.source_reference_id,
                payload.source_reference_type, total_debit, total_credit, initial_status,
                user_id, user_id if auto_post else None,
                datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if auto_post else None,
                payload.supporting_document_url
            ))
            je_id = cursor.lastrowid

            # 5. Insert journal entry lines & update account balances if posted
            for idx, line in enumerate(payload.lines):
                # Verify account
                acc = cursor.execute("SELECT id, account_type, normal_balance, is_active FROM chart_of_accounts WHERE id = ?", (line.account_id,)).fetchone()
                if not acc:
                    raise HTTPException(status_code=400, detail=f"Chart of accounts ID {line.account_id} does not exist.")
                if not acc[3]:
                    raise HTTPException(status_code=400, detail=f"Account ID {line.account_id} is inactive.")

                cursor.execute("""
                    INSERT INTO journal_entry_lines (
                        journal_entry_id, line_number, account_id, entry_type, amount_paise, narration
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (je_id, idx + 1, line.account_id, line.entry_type, line.amount_paise, line.narration or payload.narration))

                if auto_post:
                    # Update running balance
                    acc_type = acc[1]
                    # Debit increases Assets & Expenses; decreases Liabilities, Equity, Revenue
                    # Credit increases Liabilities, Equity, Revenue; decreases Assets & Expenses
                    if acc_type in ["Asset", "Expense"]:
                        delta = line.amount_paise if line.entry_type == "Debit" else -line.amount_paise
                    else:
                        delta = line.amount_paise if line.entry_type == "Credit" else -line.amount_paise

                    cursor.execute("UPDATE chart_of_accounts SET current_balance_paise = current_balance_paise + ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (delta, line.account_id))

            conn.commit()
            return cls.get_journal_entry(je_id)

    @classmethod
    def get_journal_entry(cls, entry_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            je = cursor.execute("""
                SELECT je.*, ap.period_name
                FROM journal_entries je
                JOIN accounting_periods ap ON ap.id = je.accounting_period_id
                WHERE je.id = ?
            """, (entry_id,)).fetchone()
            if not je:
                raise HTTPException(status_code=404, detail="Journal entry not found.")
            res = dict(je)
            res["total_amount_inr"] = round(res["total_debit_paise"] / 100.0, 2)

            # Lines
            lines = cursor.execute("""
                SELECT jel.*, coa.account_code, coa.account_name, coa.account_type
                FROM journal_entry_lines jel
                JOIN chart_of_accounts coa ON coa.id = jel.account_id
                WHERE jel.journal_entry_id = ?
                ORDER BY jel.line_number ASC
            """, (entry_id,)).fetchall()
            res["lines"] = []
            for l in lines:
                ld = dict(l)
                ld["amount_inr"] = round(ld["amount_paise"] / 100.0, 2)
                res["lines"].append(ld)

            return res

    @classmethod
    def list_journal_entries(
        cls,
        period_id: Optional[int] = None,
        voucher_type: Optional[str] = None,
        status: Optional[str] = None,
        source_module: Optional[str] = None,
        page: int = 1,
        limit: int = 50
    ) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT je.*, ap.period_name
                FROM journal_entries je
                JOIN accounting_periods ap ON ap.id = je.accounting_period_id
                WHERE 1=1
            """
            params = []
            if period_id:
                query += " AND je.accounting_period_id = ?"
                params.append(period_id)
            if voucher_type:
                query += " AND je.voucher_type = ?"
                params.append(voucher_type)
            if status:
                query += " AND je.status = ?"
                params.append(status)
            if source_module:
                query += " AND je.source_module = ?"
                params.append(source_module)

            query += " ORDER BY je.entry_date DESC, je.id DESC LIMIT ? OFFSET ?"
            params.extend([limit, (page - 1) * limit])

            rows = cursor.execute(query, params).fetchall()
            entries = []
            for r in rows:
                d = dict(r)
                d["total_amount_inr"] = round(d["total_debit_paise"] / 100.0, 2)
                entries.append(d)

            total = cursor.execute("SELECT count(*) FROM journal_entries").fetchone()[0]
            return {"items": entries, "total": total, "page": page, "limit": limit}

    @classmethod
    def submit_journal_entry(cls, entry_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            je = cls.get_journal_entry(entry_id)
            if je["status"] != "Draft":
                raise HTTPException(status_code=400, detail=f"Cannot submit voucher with status '{je['status']}'. Must be 'Draft'.")

            cursor.execute("UPDATE journal_entries SET status = 'Under_Review', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (entry_id,))
            conn.commit()
            return cls.get_journal_entry(entry_id)

    @classmethod
    def decide_journal_entry(cls, entry_id: int, payload: JournalEntryDecisionDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Maker-Checker Approval / Rejection of Manual Journal Vouchers."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            je = cls.get_journal_entry(entry_id)
            if je["status"] not in ["Draft", "Submitted", "Under_Review"]:
                raise HTTPException(status_code=400, detail=f"Cannot decide voucher with status '{je['status']}'.")

            user_id = current_user.get("user_id") or current_user.get("id")

            # Maker-Checker Invariant: Maker cannot approve own voucher
            if payload.action == "Approve" and je["created_by_user_id"] == user_id:
                raise HTTPException(status_code=403, detail="Maker-Checker violation: Creator cannot approve their own manual voucher.")

            if payload.action == "Reject":
                cursor.execute("""
                    UPDATE journal_entries
                    SET status = 'Rejected', reviewed_by_user_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (user_id, entry_id))
            else:
                # Approve & Post
                cursor.execute("""
                    UPDATE journal_entries
                    SET status = 'Posted', approved_by_user_id = ?, posted_by_user_id = ?,
                        posted_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (user_id, user_id, entry_id))

                # Update running account balances
                for line in je["lines"]:
                    acc_type = line["account_type"]
                    if acc_type in ["Asset", "Expense"]:
                        delta = line["amount_paise"] if line["entry_type"] == "Debit" else -line["amount_paise"]
                    else:
                        delta = line["amount_paise"] if line["entry_type"] == "Credit" else -line["amount_paise"]

                    cursor.execute(
                        "UPDATE chart_of_accounts SET current_balance_paise = current_balance_paise + ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                        (delta, line["account_id"])
                    )

            conn.commit()
            return cls.get_journal_entry(entry_id)

    @classmethod
    def reverse_journal_entry(cls, entry_id: int, payload: JournalEntryReverseDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Reverses a posted journal entry with a balanced reversal voucher, preserving complete audit trails."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            je = cls.get_journal_entry(entry_id)
            if je["status"] != "Posted":
                raise HTTPException(status_code=400, detail="Only 'Posted' journal entries can be reversed.")
            if je["is_reversal"]:
                raise HTTPException(status_code=400, detail="Cannot reverse an existing reversal voucher.")

            today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user_id = current_user.get("user_id") or current_user.get("id")

            # Swapped lines for reversal: Debits become Credits, Credits become Debits
            reversal_lines = []
            for l in je["lines"]:
                rev_type = "Credit" if l["entry_type"] == "Debit" else "Debit"
                reversal_lines.append({
                    "account_id": l["account_id"],
                    "entry_type": rev_type,
                    "amount_paise": l["amount_paise"],
                    "narration": f"Reversal of {je['entry_number']}: {payload.reason}"
                })

            # Find active open period
            period = cursor.execute(
                "SELECT id, financial_year_id FROM accounting_periods WHERE start_date <= ? AND end_date >= ? AND status = 'Open'",
                (today_str, today_str)
            ).fetchone()
            if not period:
                raise HTTPException(status_code=400, detail="No open accounting period found for current date to post reversal.")

            rev_num = cls._get_or_create_voucher_number(cursor, "Reversal_Voucher", today_str)
            cursor.execute("""
                INSERT INTO journal_entries (
                    entry_number, voucher_type, entry_date, financial_year_id, accounting_period_id,
                    narration, source_module, source_reference_id, source_reference_type,
                    total_debit_paise, total_credit_paise, status, created_by_user_id,
                    approved_by_user_id, posted_by_user_id, posted_at, is_reversal, reversal_of_entry_id
                ) VALUES (?, 'Reversal_Voucher', ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Posted', ?, ?, ?, CURRENT_TIMESTAMP, 1, ?)
            """, (
                rev_num, today_str, period[1], period[0],
                f"Reversal Voucher for {je['entry_number']}. Reason: {payload.reason}",
                je["source_module"], str(entry_id), "REVERSAL",
                je["total_debit_paise"], je["total_credit_paise"],
                user_id, user_id, user_id, entry_id
            ))
            rev_id = cursor.lastrowid

            # Insert reversal lines and adjust balances
            for idx, l in enumerate(reversal_lines):
                cursor.execute("""
                    INSERT INTO journal_entry_lines (
                        journal_entry_id, line_number, account_id, entry_type, amount_paise, narration
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (rev_id, idx + 1, l["account_id"], l["entry_type"], l["amount_paise"], l["narration"]))

                # Adjust account balances
                acc = cursor.execute("SELECT account_type FROM chart_of_accounts WHERE id = ?", (l["account_id"],)).fetchone()
                acc_type = acc[0]
                if acc_type in ["Asset", "Expense"]:
                    delta = l["amount_paise"] if l["entry_type"] == "Debit" else -l["amount_paise"]
                else:
                    delta = l["amount_paise"] if l["entry_type"] == "Credit" else -l["amount_paise"]

                cursor.execute(
                    "UPDATE chart_of_accounts SET current_balance_paise = current_balance_paise + ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (delta, l["account_id"])
                )

            # Mark original as reversed
            cursor.execute("UPDATE journal_entries SET status = 'Reversed', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (entry_id,))
            conn.commit()
            return cls.get_journal_entry(rev_id)

    # -------------------------------------------------------------------------
    # 4. GENERAL LEDGER & TRIAL BALANCE
    # -------------------------------------------------------------------------

    @classmethod
    def get_general_ledger(
        cls,
        account_id: int,
        period_id: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            acc = cls.get_account(account_id)

            query = """
                SELECT jel.*, je.entry_number, je.entry_date, je.voucher_type, je.source_module, je.source_reference_id
                FROM journal_entry_lines jel
                JOIN journal_entries je ON je.id = jel.journal_entry_id
                WHERE jel.account_id = ? AND je.status IN ('Posted', 'Reversed')
            """
            params = [account_id]
            if period_id:
                query += " AND je.accounting_period_id = ?"
                params.append(period_id)
            if start_date:
                query += " AND je.entry_date >= ?"
                params.append(start_date)
            if end_date:
                query += " AND je.entry_date <= ?"
                params.append(end_date)

            query += " ORDER BY je.entry_date ASC, je.id ASC"
            rows = cursor.execute(query, params).fetchall()

            # Running balance calculation
            acc_type = acc["account_type"]
            running_paise = acc["opening_balance_paise"]
            total_debit_paise = 0
            total_credit_paise = 0
            lines = []

            for r in rows:
                d = dict(r)
                amt = d["amount_paise"]
                if d["entry_type"] == "Debit":
                    total_debit_paise += amt
                    if acc_type in ["Asset", "Expense"]:
                        running_paise += amt
                    else:
                        running_paise -= amt
                else:
                    total_credit_paise += amt
                    if acc_type in ["Asset", "Expense"]:
                        running_paise -= amt
                    else:
                        running_paise += amt

                d["running_balance_paise"] = running_paise
                d["running_balance_inr"] = round(running_paise / 100.0, 2)
                d["amount_inr"] = round(amt / 100.0, 2)
                lines.append(d)

            return {
                "account": acc,
                "opening_balance_paise": acc["opening_balance_paise"],
                "opening_balance_inr": acc["opening_balance_inr"],
                "total_debit_paise": total_debit_paise,
                "total_debit_inr": round(total_debit_paise / 100.0, 2),
                "total_credit_paise": total_credit_paise,
                "total_credit_inr": round(total_credit_paise / 100.0, 2),
                "closing_balance_paise": running_paise,
                "closing_balance_inr": round(running_paise / 100.0, 2),
                "transactions": lines
            }

    @classmethod
    def get_trial_balance(
        cls,
        financial_year_id: Optional[int] = None,
        period_id: Optional[int] = None,
        as_of_date: Optional[str] = None
    ) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            date_filter = as_of_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

            accounts = cursor.execute("SELECT * FROM chart_of_accounts WHERE is_active = 1 ORDER BY account_code ASC").fetchall()
            tb_items = []
            total_dr_paise = 0
            total_cr_paise = 0

            for a in accounts:
                acc_id = a["id"]
                acc_type = a["account_type"]
                norm_bal = a["normal_balance"]
                open_paise = a["opening_balance_paise"]

                # Sum period activity for this account up to date_filter
                period_stats = cursor.execute("""
                    SELECT
                        COALESCE(SUM(CASE WHEN jel.entry_type = 'Debit' THEN jel.amount_paise ELSE 0 END), 0) as dr_sum,
                        COALESCE(SUM(CASE WHEN jel.entry_type = 'Credit' THEN jel.amount_paise ELSE 0 END), 0) as cr_sum
                    FROM journal_entry_lines jel
                    JOIN journal_entries je ON je.id = jel.journal_entry_id
                    WHERE jel.account_id = ? AND je.status IN ('Posted', 'Reversed') AND je.entry_date <= ?
                """, (acc_id, date_filter)).fetchone()

                p_dr = period_stats[0]
                p_cr = period_stats[1]

                # Closing balance calculation
                if acc_type in ["Asset", "Expense"]:
                    closing_paise = open_paise + p_dr - p_cr
                    close_dr = closing_paise if closing_paise > 0 else 0
                    close_cr = abs(closing_paise) if closing_paise < 0 else 0
                else:
                    closing_paise = open_paise + p_cr - p_dr
                    close_cr = closing_paise if closing_paise > 0 else 0
                    close_dr = abs(closing_paise) if closing_paise < 0 else 0

                total_dr_paise += close_dr
                total_cr_paise += close_cr

                tb_items.append({
                    "account_id": acc_id,
                    "account_code": a["account_code"],
                    "account_name": a["account_name"],
                    "account_type": acc_type,
                    "subcategory": a["subcategory"],
                    "normal_balance": norm_bal,
                    "opening_debit_paise": open_paise if norm_bal == "Debit" else 0,
                    "opening_credit_paise": open_paise if norm_bal == "Credit" else 0,
                    "period_debit_paise": p_dr,
                    "period_credit_paise": p_cr,
                    "closing_debit_paise": close_dr,
                    "closing_credit_paise": close_cr,
                    "closing_balance_inr": round((close_dr - close_cr) / 100.0 if norm_bal == "Debit" else (close_cr - close_dr) / 100.0, 2)
                })

            return {
                "financial_year": "2026-2027",
                "as_of_date": date_filter,
                "total_debit_paise": total_dr_paise,
                "total_credit_paise": total_cr_paise,
                "total_debit_inr": round(total_dr_paise / 100.0, 2),
                "total_credit_inr": round(total_cr_paise / 100.0, 2),
                "is_balanced": total_dr_paise == total_cr_paise,
                "accounts": tb_items
            }

    # -------------------------------------------------------------------------
    # 5. FINANCIAL STATEMENTS: PROFIT & LOSS, BALANCE SHEET & CASH FLOW
    # -------------------------------------------------------------------------

    @classmethod
    def get_profit_and_loss(
        cls,
        financial_year_id: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generates institutional Statement of Surplus/Deficit (P&L)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            st_date = start_date or "2026-04-01"
            ed_date = end_date or "2027-03-31"

            rows = cursor.execute("""
                SELECT coa.account_type, coa.subcategory, coa.account_code, coa.account_name,
                       COALESCE(SUM(CASE WHEN jel.entry_type = 'Credit' THEN jel.amount_paise ELSE -jel.amount_paise END), 0) as net_credit
                FROM chart_of_accounts coa
                LEFT JOIN journal_entry_lines jel ON jel.account_id = coa.id
                LEFT JOIN journal_entries je ON je.id = jel.journal_entry_id AND je.status IN ('Posted', 'Reversed') AND je.entry_date BETWEEN ? AND ?
                WHERE coa.account_type IN ('Revenue', 'Expense') AND coa.is_active = 1
                GROUP BY coa.id
                ORDER BY coa.account_code ASC
            """, (st_date, ed_date)).fetchall()

            op_revenue_paise = 0
            other_income_paise = 0
            direct_expenses_paise = 0
            op_expenses_paise = 0
            admin_expenses_paise = 0
            depr_paise = 0
            breakdown = {}

            for r in rows:
                acc_type = r[0]
                subcat = r[1]
                code = r[2]
                name = r[3]
                net = r[4] or 0

                if acc_type == "Revenue":
                    rev = max(0, net)
                    if subcat == "Fee Revenue":
                        op_revenue_paise += rev
                    else:
                        other_income_paise += rev
                    breakdown[f"{code} - {name}"] = round(rev / 100.0, 2)
                elif acc_type == "Expense":
                    exp = max(0, -net)
                    if subcat == "Direct Operating Expenses":
                        direct_expenses_paise += exp
                    elif subcat == "Utilities":
                        op_expenses_paise += exp
                    elif subcat == "Depreciation":
                        depr_paise += exp
                    else:
                        admin_expenses_paise += exp
                    breakdown[f"{code} - {name}"] = round(exp / 100.0, 2)

            total_rev = op_revenue_paise + other_income_paise
            total_exp = direct_expenses_paise + op_expenses_paise + admin_expenses_paise + depr_paise
            net_surplus = total_rev - total_exp

            return {
                "financial_year": "2026-2027",
                "period_range": f"{st_date} to {ed_date}",
                "operating_revenue_paise": op_revenue_paise,
                "operating_revenue_inr": round(op_revenue_paise / 100.0, 2),
                "other_income_paise": other_income_paise,
                "other_income_inr": round(other_income_paise / 100.0, 2),
                "total_revenue_paise": total_rev,
                "total_revenue_inr": round(total_rev / 100.0, 2),
                "direct_expenses_paise": direct_expenses_paise,
                "direct_expenses_inr": round(direct_expenses_paise / 100.0, 2),
                "operating_expenses_paise": op_expenses_paise,
                "operating_expenses_inr": round(op_expenses_paise / 100.0, 2),
                "administrative_expenses_paise": admin_expenses_paise,
                "administrative_expenses_inr": round(admin_expenses_paise / 100.0, 2),
                "depreciation_paise": depr_paise,
                "depreciation_inr": round(depr_paise / 100.0, 2),
                "total_expenses_paise": total_exp,
                "total_expenses_inr": round(total_exp / 100.0, 2),
                "net_surplus_deficit_paise": net_surplus,
                "net_surplus_deficit_inr": round(net_surplus / 100.0, 2),
                "breakdown_by_category": breakdown
            }

    @classmethod
    def get_balance_sheet(cls, as_of_date: Optional[str] = None) -> Dict[str, Any]:
        """Generates Balance Sheet satisfying Assets = Liabilities + Equity."""
        tb = cls.get_trial_balance(as_of_date=as_of_date)

        curr_assets = 0
        non_curr_assets = 0
        curr_liab = 0
        non_curr_liab = 0
        fund_balance = 0
        total_rev = 0
        total_exp = 0

        for a in tb["accounts"]:
            amt = a["closing_debit_paise"] - a["closing_credit_paise"]
            l_amt = a["closing_credit_paise"] - a["closing_debit_paise"]

            if a["account_type"] == "Asset":
                if a["subcategory"] in ["Cash and Cash Equivalents", "Bank Accounts", "Receivables", "Prepaid Expenses"]:
                    curr_assets += amt
                else:
                    non_curr_assets += amt
            elif a["account_type"] == "Liability":
                if a["subcategory"] in ["Student Deposits", "Refund Payables", "Vendor Payables", "Accrued Liabilities"]:
                    curr_liab += l_amt
                else:
                    non_curr_liab += l_amt
            elif a["account_type"] == "Equity":
                fund_balance += l_amt
            elif a["account_type"] == "Revenue":
                total_rev += l_amt
            elif a["account_type"] == "Expense":
                total_exp += amt

        total_assets = curr_assets + non_curr_assets
        total_liab = curr_liab + non_curr_liab
        surplus_deficit = total_rev - total_exp
        total_equity = fund_balance + surplus_deficit
        total_liab_equity = total_liab + total_equity
        diff = total_assets - total_liab_equity

        return {
            "as_of_date": as_of_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "current_assets_paise": curr_assets,
            "current_assets_inr": round(curr_assets / 100.0, 2),
            "non_current_assets_paise": non_curr_assets,
            "non_current_assets_inr": round(non_curr_assets / 100.0, 2),
            "total_assets_paise": total_assets,
            "total_assets_inr": round(total_assets / 100.0, 2),
            "current_liabilities_paise": curr_liab,
            "current_liabilities_inr": round(curr_liab / 100.0, 2),
            "non_current_liabilities_paise": non_curr_liab,
            "non_current_liabilities_inr": round(non_curr_liab / 100.0, 2),
            "total_liabilities_paise": total_liab,
            "total_liabilities_inr": round(total_liab / 100.0, 2),
            "fund_balance_equity_paise": fund_balance,
            "fund_balance_equity_inr": round(fund_balance / 100.0, 2),
            "period_surplus_deficit_paise": surplus_deficit,
            "period_surplus_deficit_inr": round(surplus_deficit / 100.0, 2),
            "total_equity_paise": total_equity,
            "total_equity_inr": round(total_equity / 100.0, 2),
            "total_liabilities_and_equity_paise": total_liab_equity,
            "total_liabilities_and_equity_inr": round(total_liab_equity / 100.0, 2),
            "is_balanced": diff == 0,
            "discrepancy_paise": diff
        }

    @classmethod
    def get_cash_flow(cls, financial_year_id: Optional[int] = None, period_id: Optional[int] = None) -> Dict[str, Any]:
        """Calculates Cash Flow Statement across Operating, Investing, and Financing activities."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Cash & Bank accounts: 1010, 1020, 1030
            cash_gl_ids = [r[0] for r in cursor.execute("SELECT id FROM chart_of_accounts WHERE subcategory IN ('Cash and Cash Equivalents', 'Bank Accounts')").fetchall()]

            if not cash_gl_ids:
                cash_gl_ids = [1, 2, 3]

            id_placeholders = ",".join("?" * len(cash_gl_ids))
            query = f"""
                SELECT jel.entry_type, jel.amount_paise, je.voucher_type, je.source_module
                FROM journal_entry_lines jel
                JOIN journal_entries je ON je.id = jel.journal_entry_id
                WHERE jel.account_id IN ({id_placeholders}) AND je.status IN ('Posted', 'Reversed')
            """
            rows = cursor.execute(query, cash_gl_ids).fetchall()

            cf_op = 0
            cf_inv = 0
            cf_fin = 0

            for r in rows:
                entry_type = r[0]
                amt = r[1]
                mod = r[3]
                flow = amt if entry_type == "Debit" else -amt

                if mod in ["FEE_BILLING", "PAYMENT_GATEWAY", "SCHOLARSHIPS", "CONCESSIONS", "REFUNDS"]:
                    cf_op += flow
                elif mod == "FIXED_ASSETS":
                    cf_inv += flow
                else:
                    cf_op += flow

            net_movement = cf_op + cf_inv + cf_fin
            open_cash = cursor.execute(f"SELECT COALESCE(SUM(opening_balance_paise), 0) FROM chart_of_accounts WHERE id IN ({id_placeholders})", cash_gl_ids).fetchone()[0]
            close_cash = open_cash + net_movement

            return {
                "as_of_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "cash_from_operating_activities_paise": cf_op,
                "cash_from_operating_activities_inr": round(cf_op / 100.0, 2),
                "cash_from_investing_activities_paise": cf_inv,
                "cash_from_investing_activities_inr": round(cf_inv / 100.0, 2),
                "cash_from_financing_activities_paise": cf_fin,
                "cash_from_financing_activities_inr": round(cf_fin / 100.0, 2),
                "net_cash_movement_paise": net_movement,
                "net_cash_movement_inr": round(net_movement / 100.0, 2),
                "opening_cash_balance_paise": open_cash,
                "opening_cash_balance_inr": round(open_cash / 100.0, 2),
                "closing_cash_balance_paise": close_cash,
                "closing_cash_balance_inr": round(close_cash / 100.0, 2)
            }

    # -------------------------------------------------------------------------
    # 6. BANK ACCOUNT & RECONCILIATION WORKSPACE
    # -------------------------------------------------------------------------

    @classmethod
    def create_bank_account(cls, payload: BankAccountCreateDTO) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM bank_accounts WHERE account_code = ?", (payload.account_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Bank account with code '{payload.account_code}' already exists.")

            # Verify gl account
            gl = cursor.execute("SELECT id FROM chart_of_accounts WHERE id = ?", (payload.gl_account_id,)).fetchone()
            if not gl:
                raise HTTPException(status_code=400, detail="Underlying GL account ID not found.")

            cursor.execute("""
                INSERT INTO bank_accounts (
                    account_code, account_name, gl_account_id, bank_name, branch_name,
                    account_number_masked, ifsc_code, account_type, currency,
                    opening_balance_paise, current_balance_paise, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
            """, (
                payload.account_code, payload.account_name, payload.gl_account_id, payload.bank_name,
                payload.branch_name, payload.account_number_masked, payload.ifsc_code,
                payload.account_type, payload.currency, payload.opening_balance_paise,
                payload.opening_balance_paise
            ))
            ba_id = cursor.lastrowid
            conn.commit()
            return cls.get_bank_account(ba_id)

    @classmethod
    def get_bank_account(cls, bank_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("""
                SELECT ba.*, coa.account_code as gl_account_code, coa.account_name as gl_account_name
                FROM bank_accounts ba
                JOIN chart_of_accounts coa ON coa.id = ba.gl_account_id
                WHERE ba.id = ?
            """, (bank_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Bank account not found.")
            d = dict(row)
            d["opening_balance_inr"] = round(d["opening_balance_paise"] / 100.0, 2)
            d["current_balance_inr"] = round(d["current_balance_paise"] / 100.0, 2)
            return d

    @classmethod
    def list_bank_accounts(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            rows = cursor.execute("""
                SELECT ba.*, coa.account_code as gl_account_code, coa.account_name as gl_account_name
                FROM bank_accounts ba
                JOIN chart_of_accounts coa ON coa.id = ba.gl_account_id
                ORDER BY ba.account_code ASC
            """).fetchall()
            res = []
            for r in rows:
                d = dict(r)
                d["opening_balance_inr"] = round(d["opening_balance_paise"] / 100.0, 2)
                d["current_balance_inr"] = round(d["current_balance_paise"] / 100.0, 2)
                res.append(d)
            return res

    @classmethod
    def import_bank_statement(cls, bank_account_id: int, payload: BankStatementImportDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Parses CSV statement transactions and stores statement records."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id, total_transactions FROM bank_statements WHERE statement_reference = ?", (payload.statement_reference,)).fetchone()
            if existing:
                return {
                    "statement_id": existing[0],
                    "statement_reference": payload.statement_reference,
                    "total_imported": existing[1],
                    "status": "Success"
                }

            ba = cls.get_bank_account(bank_account_id)
            user_id = current_user.get("user_id") or current_user.get("id")

            cursor.execute("""
                INSERT INTO bank_statements (
                    bank_account_id, statement_reference, start_date, end_date,
                    opening_balance_paise, closing_balance_paise, total_transactions, imported_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, 0, ?)
            """, (
                bank_account_id, payload.statement_reference, payload.start_date, payload.end_date,
                payload.opening_balance_paise, payload.closing_balance_paise, user_id
            ))
            stmt_id = cursor.lastrowid

            # Parse CSV
            reader = csv.reader(io.StringIO(payload.transactions_csv.strip()))
            tx_count = 0
            for row in reader:
                if not row or len(row) < 5:
                    continue
                t_date, ref, desc, t_type, amt_paise = row[0].strip(), row[1].strip(), row[2].strip(), row[3].strip(), int(row[4].strip())
                cursor.execute("""
                    INSERT INTO bank_statement_transactions (
                        bank_statement_id, bank_account_id, transaction_date, reference_number,
                        description, transaction_type, amount_paise, match_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Unmatched')
                """, (stmt_id, bank_account_id, t_date, ref, desc, t_type, amt_paise))
                tx_count += 1

            cursor.execute("UPDATE bank_statements SET total_transactions = ? WHERE id = ?", (tx_count, stmt_id))
            conn.commit()

            return {
                "statement_id": stmt_id,
                "statement_reference": payload.statement_reference,
                "total_imported": tx_count,
                "status": "Success"
            }

    @classmethod
    def create_bank_reconciliation(cls, payload: BankReconciliationCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Builds a reconciliation draft, computing book balance, outstanding checks, and discrepancies."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ba = cls.get_bank_account(payload.bank_account_id)
            user_id = current_user.get("user_id") or current_user.get("id")
            ym = payload.reconciliation_date[:7].replace("-", "")
            recon_ref = f"HMS-REC-{ba['account_code']}-{ym}"

            # Book balance from GL account
            gl = cls.get_account(ba["gl_account_id"])
            book_balance = gl["current_balance_paise"]

            # Calculate outstanding reconciling items
            out_deposits = cursor.execute("""
                SELECT COALESCE(SUM(amount_paise), 0)
                FROM journal_entry_lines jel
                JOIN journal_entries je ON je.id = jel.journal_entry_id
                WHERE jel.account_id = ? AND jel.entry_type = 'Debit' AND jel.reconciliation_status = 'Unreconciled' AND je.status = 'Posted'
            """, (ba["gl_account_id"],)).fetchone()[0]

            unpresented = cursor.execute("""
                SELECT COALESCE(SUM(amount_paise), 0)
                FROM journal_entry_lines jel
                JOIN journal_entries je ON je.id = jel.journal_entry_id
                WHERE jel.account_id = ? AND jel.entry_type = 'Credit' AND jel.reconciliation_status = 'Unreconciled' AND je.status = 'Posted'
            """, (ba["gl_account_id"],)).fetchone()[0]

            reconciled_bal = payload.statement_balance_paise + out_deposits - unpresented
            discrepancy = book_balance - reconciled_bal

            existing = cursor.execute("SELECT id FROM bank_reconciliations WHERE reconciliation_reference = ?", (recon_ref,)).fetchone()
            if existing:
                cursor.execute("""
                    UPDATE bank_reconciliations
                    SET statement_balance_paise = ?, book_balance_paise = ?, outstanding_deposits_paise = ?,
                        unpresented_checks_paise = ?, reconciled_balance_paise = ?, discrepancy_paise = ?,
                        statement_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payload.statement_balance_paise, book_balance, out_deposits, unpresented, reconciled_bal, discrepancy, payload.statement_id, existing[0]))
                conn.commit()
                return cls.get_bank_reconciliation(existing[0])

            cursor.execute("""
                INSERT INTO bank_reconciliations (
                    reconciliation_reference, bank_account_id, statement_id, reconciliation_date,
                    period_id, statement_balance_paise, book_balance_paise, outstanding_deposits_paise,
                    unpresented_checks_paise, reconciled_balance_paise, discrepancy_paise, status,
                    prepared_by_user_id, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Draft', ?, ?)
            """, (
                recon_ref, payload.bank_account_id, payload.statement_id, payload.reconciliation_date,
                payload.period_id, payload.statement_balance_paise, book_balance, out_deposits,
                unpresented, reconciled_bal, discrepancy, user_id, payload.notes
            ))
            rec_id = cursor.lastrowid
            conn.commit()
            return cls.get_bank_reconciliation(rec_id)
            rec_id = cursor.lastrowid
            conn.commit()
            return cls.get_bank_reconciliation(rec_id)

    @classmethod
    def get_bank_reconciliation(cls, recon_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("""
                SELECT br.*, ba.account_name as bank_account_name
                FROM bank_reconciliations br
                JOIN bank_accounts ba ON ba.id = br.bank_account_id
                WHERE br.id = ?
            """, (recon_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Bank reconciliation record not found.")
            d = dict(row)
            d["statement_balance_inr"] = round(d["statement_balance_paise"] / 100.0, 2)
            d["book_balance_inr"] = round(d["book_balance_paise"] / 100.0, 2)
            d["outstanding_deposits_inr"] = round(d["outstanding_deposits_paise"] / 100.0, 2)
            d["unpresented_checks_inr"] = round(d["unpresented_checks_paise"] / 100.0, 2)
            d["reconciled_balance_inr"] = round(d["reconciled_balance_paise"] / 100.0, 2)
            d["discrepancy_inr"] = round(d["discrepancy_paise"] / 100.0, 2)
            return d

    @classmethod
    def auto_match_reconciliation(cls, recon_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Automatically matches statement transactions with open GL lines by reference/amount."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            recon = cls.get_bank_reconciliation(recon_id)
            ba = cls.get_bank_account(recon["bank_account_id"])
            user_id = current_user.get("user_id") or current_user.get("id")

            # Statement txs
            stmt_txs = cursor.execute(
                "SELECT * FROM bank_statement_transactions WHERE bank_account_id = ? AND match_status = 'Unmatched'",
                (recon["bank_account_id"],)
            ).fetchall()

            matched_count = 0
            for tx in stmt_txs:
                ref = tx["reference_number"]
                amt = tx["amount_paise"]
                # Match against open journal lines
                line = cursor.execute("""
                    SELECT jel.id FROM journal_entry_lines jel
                    JOIN journal_entries je ON je.id = jel.journal_entry_id
                    WHERE jel.account_id = ? AND jel.amount_paise = ? AND jel.reconciliation_status = 'Unreconciled'
                    AND (je.source_reference_id = ? OR jel.narration LIKE ? OR je.narration LIKE ?)
                    LIMIT 1
                """, (ba["gl_account_id"], amt, ref, f"%{ref}%", f"%{ref}%")).fetchone()

                if line:
                    line_id = line[0]
                    cursor.execute("""
                        UPDATE bank_statement_transactions
                        SET match_status = 'Matched', matched_journal_line_id = ?, matched_at = CURRENT_TIMESTAMP, matched_by_user_id = ?
                        WHERE id = ?
                    """, (line_id, user_id, tx["id"]))
                    cursor.execute("""
                        UPDATE journal_entry_lines
                        SET reconciliation_status = 'Reconciled', reconciled_at = CURRENT_TIMESTAMP, bank_statement_tx_id = ?
                        WHERE id = ?
                    """, (tx["id"], line_id))
                    matched_count += 1

            conn.commit()
            return {"matched_count": matched_count, "reconciliation": cls.get_bank_reconciliation(recon_id)}

    @classmethod
    def approve_bank_reconciliation(cls, recon_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            recon = cls.get_bank_reconciliation(recon_id)
            user_id = current_user.get("user_id") or current_user.get("id")

            cursor.execute("""
                UPDATE bank_reconciliations
                SET status = 'Approved', approved_by_user_id = ?, approved_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (user_id, recon_id))
            conn.commit()
            return cls.get_bank_reconciliation(recon_id)

    # -------------------------------------------------------------------------
    # 7. AUTOMATIC OPERATIONAL INTEGRATION HOOKS
    # -------------------------------------------------------------------------

    @classmethod
    def post_invoice_journal(cls, invoice_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Integrates Prompt 11: Fee Invoice Generation -> Dr. Student Receivables (1110), Cr. Hostel Fee Revenue (4010)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            inv = cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
            if not inv:
                raise HTTPException(status_code=404, detail="Invoice not found.")
            inv = dict(inv)

            # Amount in paise
            amt_paise = inv.get("total_amount_paise") or int(round(inv.get("total_amount", 0) * 100))
            if amt_paise <= 0:
                return {"message": "Zero amount invoice; no journal required."}

            # Account IDs
            dr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1110'").fetchone()[0]
            cr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '4010'").fetchone()[0]

            today_str = inv.get("issue_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user = current_user or {"user_id": 1}

            payload = JournalEntryCreateDTO(
                voucher_type="General_Journal",
                entry_date=today_str,
                narration=f"Student Residential Fee Invoice {inv['invoice_number']} for Student ID {inv['student_id']}",
                source_module="FEE_BILLING",
                source_reference_id=str(invoice_id),
                source_reference_type="INVOICE",
                lines=[
                    JournalEntryLineItemDTO(account_id=dr_acc, entry_type="Debit", amount_paise=amt_paise, narration=f"Fee Receivable {inv['invoice_number']}"),
                    JournalEntryLineItemDTO(account_id=cr_acc, entry_type="Credit", amount_paise=amt_paise, narration=f"Residential Revenue {inv['invoice_number']}")
                ]
            )
            return cls.create_journal_entry(payload, user, auto_post=True)

    @classmethod
    def post_payment_journal(cls, payment_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Integrates Prompt 12: Fee Collection -> Dr. Bank Account (1020), Cr. Student Receivables (1110)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            pmt = cursor.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()
            if not pmt:
                raise HTTPException(status_code=404, detail="Payment not found.")
            pmt = dict(pmt)

            amt_paise = pmt.get("amount_paise") or int(round(pmt.get("amount", 0) * 100))
            if amt_paise <= 0:
                return {"message": "Zero amount payment; no journal required."}

            dr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1020'").fetchone()[0]
            cr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1110'").fetchone()[0]

            today_str = pmt.get("payment_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user = current_user or {"user_id": 1}

            payload = JournalEntryCreateDTO(
                voucher_type="Receipt_Voucher",
                entry_date=today_str,
                narration=f"Fee Collection Payment {pmt['payment_reference']} (Tx: {pmt.get('transaction_id')})",
                source_module="PAYMENT_GATEWAY",
                source_reference_id=str(payment_id),
                source_reference_type="PAYMENT",
                lines=[
                    JournalEntryLineItemDTO(account_id=dr_acc, entry_type="Debit", amount_paise=amt_paise, narration=f"Deposit {pmt['payment_reference']}"),
                    JournalEntryLineItemDTO(account_id=cr_acc, entry_type="Credit", amount_paise=amt_paise, narration=f"Clearance of Fee Liability")
                ]
            )
            return cls.create_journal_entry(payload, user, auto_post=True)

    @classmethod
    def post_scholarship_adjustment_journal(cls, disbursement_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Integrates Prompt 13 Method A: Scholarship Fee Adjustment -> Dr. Scholarship Expense (5040), Cr. Student Receivables (1110)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            disb = cursor.execute("SELECT * FROM scholarship_disbursements WHERE id = ?", (disbursal_id := disbursement_id,)).fetchone()
            if not disb:
                raise HTTPException(status_code=404, detail="Disbursement record not found.")
            disb = dict(disb)

            amt_paise = disb["amount_paise"]
            dr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '5040'").fetchone()[0]
            cr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1110'").fetchone()[0]

            today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user = current_user or {"user_id": 1}

            payload = JournalEntryCreateDTO(
                voucher_type="Adjustment_Voucher",
                entry_date=today_str,
                narration=f"Scholarship Fee Adjustment {disb['disbursement_reference']} against Invoice ID {disb.get('invoice_id')}",
                source_module="SCHOLARSHIPS",
                source_reference_id=str(disbursement_id),
                source_reference_type="SCHOLARSHIP_ADJUSTMENT",
                lines=[
                    JournalEntryLineItemDTO(account_id=dr_acc, entry_type="Debit", amount_paise=amt_paise, narration="Scholarship Institutional Grant"),
                    JournalEntryLineItemDTO(account_id=cr_acc, entry_type="Credit", amount_paise=amt_paise, narration="Credit applied to student invoice")
                ]
            )
            return cls.create_journal_entry(payload, user, auto_post=True)

    @classmethod
    def post_scholarship_payout_journal(cls, disbursement_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Integrates Prompt 13 Method B: Scholarship Bank Payout -> Dr. Scholarship Expense (5040), Cr. Bank Account (1020)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            disb = cursor.execute("SELECT * FROM scholarship_disbursements WHERE id = ?", (disbursement_id,)).fetchone()
            if not disb:
                raise HTTPException(status_code=404, detail="Disbursement not found.")
            disb = dict(disb)

            amt_paise = disb["amount_paise"]
            dr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '5040'").fetchone()[0]
            cr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1020'").fetchone()[0]

            today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user = current_user or {"user_id": 1}

            payload = JournalEntryCreateDTO(
                voucher_type="Payment_Voucher",
                entry_date=today_str,
                narration=f"Scholarship Bank Payout {disb['disbursement_reference']} (UTR: {disb.get('bank_transaction_utr')})",
                source_module="SCHOLARSHIPS",
                source_reference_id=str(disbursement_id),
                source_reference_type="SCHOLARSHIP_PAYOUT",
                lines=[
                    JournalEntryLineItemDTO(account_id=dr_acc, entry_type="Debit", amount_paise=amt_paise, narration="Scholarship Aid Payout"),
                    JournalEntryLineItemDTO(account_id=cr_acc, entry_type="Credit", amount_paise=amt_paise, narration="Direct bank payout to student")
                ]
            )
            return cls.create_journal_entry(payload, user, auto_post=True)

    @classmethod
    def post_concession_journal(cls, concession_request_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Integrates Prompt 13 Concessions: Dr. Fee Concessions & Waivers (5050), Cr. Student Receivables (1110)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            req = cursor.execute("SELECT * FROM concession_requests WHERE id = ?", (concession_request_id,)).fetchone()
            if not req:
                raise HTTPException(status_code=404, detail="Concession request not found.")
            req = dict(req)

            amt_paise = req["approved_paise"]
            dr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '5050'").fetchone()[0]
            cr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1110'").fetchone()[0]

            today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user = current_user or {"user_id": 1}

            payload = JournalEntryCreateDTO(
                voucher_type="Credit_Note",
                entry_date=today_str,
                narration=f"Fee Concession Waiver {req['concession_reference']} for Invoice ID {req['invoice_id']}",
                source_module="CONCESSIONS",
                source_reference_id=str(concession_request_id),
                source_reference_type="CONCESSION",
                lines=[
                    JournalEntryLineItemDTO(account_id=dr_acc, entry_type="Debit", amount_paise=amt_paise, narration="Institutional Fee Waiver"),
                    JournalEntryLineItemDTO(account_id=cr_acc, entry_type="Credit", amount_paise=amt_paise, narration="Invoice balance discount credit")
                ]
            )
            return cls.create_journal_entry(payload, user, auto_post=True)

    @classmethod
    def post_refund_journal(cls, refund_request_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Integrates Prompt 13 / Prompt 12 Refunds: Dr. Fee Refund Payables (2020), Cr. Bank Account (1020)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            req = cursor.execute("SELECT * FROM refund_requests WHERE id = ?", (refund_request_id,)).fetchone()
            if not req:
                raise HTTPException(status_code=404, detail="Refund request not found.")
            req = dict(req)

            amt_paise = req["approved_paise"]
            dr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '2020'").fetchone()[0]
            cr_acc = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1020'").fetchone()[0]

            today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user = current_user or {"user_id": 1}

            payload = JournalEntryCreateDTO(
                voucher_type="Payment_Voucher",
                entry_date=today_str,
                narration=f"Refund Settlement {req['refund_reference']} (Reason: {req['refund_reason']})",
                source_module="REFUNDS",
                source_reference_id=str(refund_request_id),
                source_reference_type="REFUND",
                lines=[
                    JournalEntryLineItemDTO(account_id=dr_acc, entry_type="Debit", amount_paise=amt_paise, narration="Clearing of Student Refund Liability"),
                    JournalEntryLineItemDTO(account_id=cr_acc, entry_type="Credit", amount_paise=amt_paise, narration="Bank payout settlement")
                ]
            )
            return cls.create_journal_entry(payload, user, auto_post=True)

    # -------------------------------------------------------------------------
    # 8. RECEIVABLES & PAYABLES AGEING ANALYTICS
    # -------------------------------------------------------------------------

    @classmethod
    def get_receivables_ageing(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            invoices = cursor.execute("""
                SELECT id, invoice_number, student_id, due_date, total_amount_paise, paid_amount_paise, discount_amount_paise
                FROM invoices
                WHERE status IN ('Issued', 'Unpaid', 'Partially_Paid', 'Overdue')
            """).fetchall()

            today = date.today()
            age_buckets = {"0_30_days": 0, "31_60_days": 0, "61_90_days": 0, "over_90_days": 0}
            total_ar = 0

            for inv in invoices:
                due = datetime.strptime(inv["due_date"], "%Y-%m-%d").date()
                days_overdue = (today - due).days
                tot = inv["total_amount_paise"] or 0
                paid = inv["paid_amount_paise"] or 0
                disc = inv["discount_amount_paise"] or 0
                outstanding = max(0, tot - paid - disc)
                total_ar += outstanding

                if days_overdue <= 30:
                    age_buckets["0_30_days"] += outstanding
                elif days_overdue <= 60:
                    age_buckets["31_60_days"] += outstanding
                elif days_overdue <= 90:
                    age_buckets["61_90_days"] += outstanding
                else:
                    age_buckets["over_90_days"] += outstanding

            return {
                "total_receivables_paise": total_ar,
                "total_receivables_inr": round(total_ar / 100.0, 2),
                "buckets_inr": {k: round(v / 100.0, 2) for k, v in age_buckets.items()}
            }

    @classmethod
    def get_payables_ageing(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            refunds = cursor.execute("""
                SELECT approved_paise, created_at
                FROM refund_requests
                WHERE status = 'Approved'
            """).fetchall()

            total_ap = sum(r["approved_paise"] for r in refunds)
            return {
                "total_payables_paise": total_ap,
                "total_payables_inr": round(total_ap / 100.0, 2),
                "pending_refunds_count": len(refunds)
            }

    # -------------------------------------------------------------------------
    # 9. DASHBOARD METRICS & CSV EXPORTS
    # -------------------------------------------------------------------------

    @classmethod
    def get_dashboard_metrics(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            bank_paise = cursor.execute("SELECT COALESCE(SUM(current_balance_paise), 0) FROM bank_accounts WHERE account_type != 'Cash_In_Hand'").fetchone()[0]
            cash_paise = cursor.execute("SELECT COALESCE(SUM(current_balance_paise), 0) FROM bank_accounts WHERE account_type = 'Cash_In_Hand'").fetchone()[0]

            gl_ar = cursor.execute("SELECT current_balance_paise FROM chart_of_accounts WHERE account_code = '1110'").fetchone()
            ar_paise = gl_ar[0] if gl_ar else 0

            gl_ap = cursor.execute("SELECT current_balance_paise FROM chart_of_accounts WHERE account_code = '2110'").fetchone()
            ap_paise = gl_ap[0] if gl_ap else 0

            pending_vouchers = cursor.execute("SELECT count(*) FROM journal_entries WHERE status IN ('Draft', 'Submitted', 'Under_Review')").fetchone()[0]
            unreconciled_tx = cursor.execute("SELECT count(*) FROM bank_statement_transactions WHERE match_status = 'Unmatched'").fetchone()[0]
            active_periods = cursor.execute("SELECT count(*) FROM accounting_periods WHERE status = 'Open'").fetchone()[0]

            recent = cursor.execute("""
                SELECT entry_number, voucher_type, entry_date, narration, total_debit_paise, status
                FROM journal_entries
                ORDER BY id DESC LIMIT 5
            """).fetchall()

            pnl = cls.get_profit_and_loss()

            return {
                "total_bank_balance_inr": round(bank_paise / 100.0, 2),
                "total_cash_in_hand_inr": round(cash_paise / 100.0, 2),
                "total_fee_receivables_inr": round(ar_paise / 100.0, 2),
                "total_vendor_payables_inr": round(ap_paise / 100.0, 2),
                "current_surplus_deficit_inr": pnl["net_surplus_deficit_inr"],
                "pending_vouchers_count": pending_vouchers,
                "unreconciled_transactions_count": unreconciled_tx,
                "active_periods_count": active_periods,
                "recent_vouchers": [
                    {
                        "entry_number": r[0],
                        "voucher_type": r[1],
                        "entry_date": r[2],
                        "narration": r[3],
                        "amount_inr": round(r[4] / 100.0, 2),
                        "status": r[5]
                    }
                    for r in recent
                ]
            }

    @classmethod
    def export_report_csv(cls, report_type: str, account_id: Optional[int] = None) -> str:
        output = io.StringIO()
        writer = csv.writer(output)

        if report_type == "trial_balance":
            tb = cls.get_trial_balance()
            writer.writerow(["Account Code", "Account Name", "Category", "Subcategory", "Closing Debit (INR)", "Closing Credit (INR)", "Closing Balance (INR)"])
            for a in tb["accounts"]:
                writer.writerow([
                    a["account_code"], a["account_name"], a["account_type"], a["subcategory"],
                    round(a["closing_debit_paise"] / 100.0, 2),
                    round(a["closing_credit_paise"] / 100.0, 2),
                    a["closing_balance_inr"]
                ])
        elif report_type == "general_ledger" and account_id:
            gl = cls.get_general_ledger(account_id)
            writer.writerow(["Date", "Voucher Number", "Type", "Narration", "Debit (INR)", "Credit (INR)", "Running Balance (INR)"])
            for t in gl["transactions"]:
                dr = t["amount_inr"] if t["entry_type"] == "Debit" else 0.0
                cr = t["amount_inr"] if t["entry_type"] == "Credit" else 0.0
                writer.writerow([t["entry_date"], t["entry_number"], t["voucher_type"], t["narration"], dr, cr, t["running_balance_inr"]])
        elif report_type == "journals":
            jes = cls.list_journal_entries(limit=500)["items"]
            writer.writerow(["Voucher Number", "Voucher Type", "Date", "Period", "Narration", "Amount (INR)", "Status", "Module"])
            for j in jes:
                writer.writerow([j["entry_number"], j["voucher_type"], j["entry_date"], j["period_name"], j["narration"], j["total_amount_inr"], j["status"], j["source_module"]])
        else:
            writer.writerow(["Unsupported report type"])

        return output.getvalue()
