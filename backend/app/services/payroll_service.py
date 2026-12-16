"""
Payroll & Salary Management Service for Phase 18: Module 4.3
Payroll, Salary Processing, Allowance, Statutory Deductions, Payslips, Accounting & Budget Integration.
"""

import hashlib
import json
import logging
import random
from datetime import datetime, date, timezone
from typing import Optional, List, Dict, Any, Tuple
import sqlite3

from backend.app.database.connection import get_db_connection
from backend.app.models.payroll_dto import (
    SalaryStructureCreate, SalaryStructureUpdate,
    PayrollProfileCreate, PayrollProfileUpdate,
    PayrollPeriodCreate,
    PayrollRunExecuteRequest, PayrollApprovalRequest,
    SalaryRevisionCreate, PayrollArrearsCreate,
    PayrollRecoveryInstructionCreate,
    PaymentBatchCreate, PaymentSettleRequest,
    PayrollJournalPostRequest
)
from backend.app.services.accounting_service import AccountingService
from backend.app.models.accounting_dto import JournalEntryCreateDTO, JournalEntryLineItemDTO

logger = logging.getLogger("hms_payroll")


def number_to_words_inr(paise: int) -> str:
    """Converts integer paise to Indian Rupee prose string."""
    rupees = paise // 100
    if rupees == 0:
        return "Zero Rupees Only"

    def _two_digits(n):
        units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
        teens = ["Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
        tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
        if n < 10:
            return units[n]
        elif 10 <= n < 20:
            return teens[n - 10]
        else:
            return tens[n // 10] + (" " + units[n % 10] if (n % 10 != 0) else "")

    def _three_digits(n):
        h = n // 100
        r = n % 100
        res = ""
        if h > 0:
            res += _two_digits(h) + " Hundred"
            if r > 0:
                res += " and "
        if r > 0:
            res += _two_digits(r)
        return res

    parts = []
    crore = rupees // 10000000
    rupees %= 10000000
    lakh = rupees // 100000
    rupees %= 100000
    thousand = rupees // 1000
    rupees %= 1000
    remainder = rupees

    if crore > 0:
        parts.append(_two_digits(crore) + " Crore")
    if lakh > 0:
        parts.append(_two_digits(lakh) + " Lakh")
    if thousand > 0:
        parts.append(_two_digits(thousand) + " Thousand")
    if remainder > 0:
        parts.append(_three_digits(remainder))

    return "Rupees " + " ".join(parts) + " Only"


class PayrollService:

    @staticmethod
    def _gen_ref(prefix: str, conn: sqlite3.Connection, table: str, col: str) -> str:
        now = datetime.now()
        period = now.strftime("%Y%m")
        for _ in range(10):
            rand_suffix = f"{random.randint(100000, 999999)}"
            ref = f"HMS-{prefix}-{period}-{rand_suffix}"
            exists = conn.execute(f"SELECT 1 FROM {table} WHERE {col} = ?", (ref,)).fetchone()
            if not exists:
                return ref
        return f"HMS-{prefix}-{period}-{random.randint(100000, 999999)}"

    # =====================================================================
    # 1. Salary Structure Management
    # =====================================================================
    @classmethod
    def create_salary_structure(cls, data: SalaryStructureCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO salary_structures (
                    structure_code, structure_name, pay_grade, applicable_category, effective_from,
                    basic_salary_paise, da_pct, hra_pct, conveyance_allowance_paise, medical_allowance_paise,
                    special_allowance_paise, overtime_rate_multiplier, pf_rate_employee_pct, pf_rate_employer_pct,
                    esi_rate_employee_pct, esi_rate_employer_pct, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.structure_code, data.structure_name, data.pay_grade, data.applicable_category,
                data.effective_from, data.basic_salary_paise, data.da_pct, data.hra_pct,
                data.conveyance_allowance_paise, data.medical_allowance_paise, data.special_allowance_paise,
                data.overtime_rate_multiplier, data.pf_rate_employee_pct, data.pf_rate_employer_pct,
                data.esi_rate_employee_pct, data.esi_rate_employer_pct, 1 if data.is_active else 0
            ))
            s_id = cursor.lastrowid
            conn.commit()
            return cls.get_salary_structure(s_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_salary_structure(cls, structure_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM salary_structures WHERE id = ?", (structure_id,)).fetchone()
            if not row:
                return None
            res = dict(row)
            res["is_active"] = bool(res.get("is_active", 1))
            return res
        finally:
            if should_close:
                conn.close()

    @classmethod
    def list_salary_structures(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            q = "SELECT * FROM salary_structures"
            if active_only:
                q += " WHERE is_active = 1"
            q += " ORDER BY id ASC"
            rows = conn.execute(q).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =====================================================================
    # 2. Employee Payroll Profiles
    # =====================================================================
    @classmethod
    def create_payroll_profile(cls, data: PayrollProfileCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            code = data.payroll_code or f"PAY-EMP-{data.employee_id:04d}"
            existing = conn.execute("SELECT id FROM employee_payroll_profiles WHERE employee_id = ?", (data.employee_id,)).fetchone()
            if existing:
                cursor.execute("""
                    UPDATE employee_payroll_profiles SET
                        pay_grade = ?, salary_payment_mode = ?, bank_name = ?, bank_branch = ?,
                        bank_account_number = ?, bank_ifsc_code = ?, pan_number = ?, pf_uan_number = ?,
                        esi_number = ?, pf_eligible = ?, esi_eligible = ?, pt_eligible = ?,
                        tds_regime = ?, tax_slab_pct = ?, base_salary_paise = ?,
                        salary_structure_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE employee_id = ?
                """, (
                    data.pay_grade, data.salary_payment_mode, data.bank_name,
                    data.bank_branch, data.bank_account_number, data.bank_ifsc_code, data.pan_number,
                    data.pf_uan_number, data.esi_number, 1 if data.pf_eligible else 0,
                    1 if data.esi_eligible else 0, 1 if data.pt_eligible else 0,
                    data.tds_regime, data.tax_slab_pct, data.base_salary_paise, data.salary_structure_id,
                    data.employee_id
                ))
            else:
                cursor.execute("""
                    INSERT INTO employee_payroll_profiles (
                        employee_id, payroll_code, pay_grade, salary_payment_mode, bank_name,
                        bank_branch, bank_account_number, bank_ifsc_code, pan_number, pf_uan_number,
                        esi_number, pf_eligible, esi_eligible, pt_eligible, tds_regime, tax_slab_pct,
                        base_salary_paise, salary_structure_id, is_payroll_active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """, (
                    data.employee_id, code, data.pay_grade, data.salary_payment_mode, data.bank_name,
                    data.bank_branch, data.bank_account_number, data.bank_ifsc_code, data.pan_number,
                    data.pf_uan_number, data.esi_number, 1 if data.pf_eligible else 0,
                    1 if data.esi_eligible else 0, 1 if data.pt_eligible else 0,
                    data.tds_regime, data.tax_slab_pct, data.base_salary_paise, data.salary_structure_id
                ))
            prof_id = cursor.lastrowid
            conn.commit()
            return cls.get_payroll_profile(data.employee_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_payroll_profile(cls, employee_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT pp.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       d.name AS department_name, des.name AS designation_name,
                       ss.structure_code, ss.structure_name
                FROM employee_payroll_profiles pp
                JOIN employee_profiles ep ON pp.employee_id = ep.id
                LEFT JOIN departments d ON ep.department_id = d.id
                LEFT JOIN designations des ON ep.designation_id = des.id
                LEFT JOIN salary_structures ss ON pp.salary_structure_id = ss.id
                WHERE pp.employee_id = ?
            """, (employee_id,)).fetchone()
            if not row:
                return None
            res = dict(row)
            res["pf_eligible"] = bool(res.get("pf_eligible", 1))
            res["esi_eligible"] = bool(res.get("esi_eligible", 1))
            res["pt_eligible"] = bool(res.get("pt_eligible", 1))
            res["is_payroll_active"] = bool(res.get("is_payroll_active", 1))
            return res
        finally:
            if should_close:
                conn.close()

    @classmethod
    def list_payroll_profiles(cls, department_id: Optional[int] = None, pay_grade: Optional[str] = None,
                             active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT pp.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       d.name AS department_name, des.name AS designation_name,
                       ss.structure_code, ss.structure_name
                FROM employee_payroll_profiles pp
                JOIN employee_profiles ep ON pp.employee_id = ep.id
                LEFT JOIN departments d ON ep.department_id = d.id
                LEFT JOIN designations des ON ep.designation_id = des.id
                LEFT JOIN salary_structures ss ON pp.salary_structure_id = ss.id
                WHERE 1=1
            """
            params = []
            if active_only:
                query += " AND pp.is_payroll_active = 1"
            if department_id:
                query += " AND ep.department_id = ?"
                params.append(department_id)
            if pay_grade:
                query += " AND pp.pay_grade = ?"
                params.append(pay_grade)
            query += " ORDER BY ep.id ASC"

            rows = conn.execute(query, params).fetchall()
            result = []
            for r in rows:
                d_row = dict(r)
                d_row["pf_eligible"] = bool(d_row.get("pf_eligible", 1))
                d_row["esi_eligible"] = bool(d_row.get("esi_eligible", 1))
                d_row["pt_eligible"] = bool(d_row.get("pt_eligible", 1))
                d_row["is_payroll_active"] = bool(d_row.get("is_payroll_active", 1))
                result.append(d_row)
            return result
        finally:
            conn.close()

    # =====================================================================
    # 3. Payroll Period Management
    # =====================================================================
    @classmethod
    def create_payroll_period(cls, data: PayrollPeriodCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO payroll_periods (
                    period_code, period_name, financial_year_id, start_date, end_date,
                    cutoff_date, disbursement_date, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Draft')
            """, (
                data.period_code, data.period_name, data.financial_year_id,
                data.start_date, data.end_date, data.cutoff_date, data.disbursement_date
            ))
            p_id = cursor.lastrowid
            conn.commit()
            return cls.get_payroll_period(p_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_payroll_period(cls, period_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM payroll_periods WHERE id = ?", (period_id,)).fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    @classmethod
    def list_payroll_periods(cls, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = "SELECT * FROM payroll_periods WHERE 1=1"
            params = []
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY start_date DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =====================================================================
    # 4. Payroll Calculation Engine
    # =====================================================================
    @classmethod
    def execute_payroll_calculation(cls, payroll_period_id: int, run_type: str = "Standard",
                                   executed_by_user_id: int = 1) -> Dict[str, Any]:
        """
        Executes decimal-safe integer paise payroll calculations:
        - Retrieves attendance payable days and overtime hours from Phase 17
        - Applies grade-based salary structures & allowances
        - Calculates statutory deductions (PF, ESI, Professional Tax, TDS)
        - Computes net pay and total employer liabilities
        """
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            period = cls.get_payroll_period(payroll_period_id, conn=conn)
            if not period:
                raise ValueError("Payroll period not found.")
            if period["status"] in ("Paid", "Closed"):
                raise ValueError(f"Cannot run calculations for a {period['status']} payroll period.")

            # Create payroll run entry
            run_ref = cls._gen_ref("RUN", conn, "payroll_runs", "run_reference")
            cursor.execute("""
                INSERT INTO payroll_runs (
                    run_reference, payroll_period_id, run_type, status, executed_by_user_id
                ) VALUES (?, ?, ?, 'Initiated', ?)
            """, (run_ref, payroll_period_id, run_type, executed_by_user_id))
            run_id = cursor.lastrowid

            # Fetch active profiles with salary structure details
            profiles = conn.execute("""
                SELECT 
                    pp.*,
                    ep.employee_code, ep.first_name, ep.last_name, ep.department_id,
                    ss.basic_salary_paise AS struct_basic, ss.da_pct, ss.hra_pct,
                    ss.conveyance_allowance_paise, ss.medical_allowance_paise, ss.special_allowance_paise,
                    ss.overtime_rate_multiplier, ss.pf_rate_employee_pct, ss.pf_rate_employer_pct,
                    ss.esi_rate_employee_pct, ss.esi_rate_employer_pct
                FROM employee_payroll_profiles pp
                JOIN employee_profiles ep ON pp.employee_id = ep.id
                JOIN salary_structures ss ON pp.salary_structure_id = ss.id
                WHERE pp.is_payroll_active = 1 AND ep.employment_status = 'Active'
            """).fetchall()

            d_s = date.fromisoformat(period["start_date"])
            d_e = date.fromisoformat(period["end_date"])
            total_calendar_days = (d_e - d_s).days + 1

            total_gross = 0
            total_ded = 0
            total_net = 0
            total_er_cost = 0

            # Delete previous payment transactions, batches, payslips, and run records for period if re-running
            cursor.execute("""
                DELETE FROM payroll_payment_transactions WHERE batch_id IN (
                    SELECT id FROM payroll_payment_batches WHERE payroll_period_id = ?
                )
            """, (payroll_period_id,))
            cursor.execute("DELETE FROM payroll_payment_batches WHERE payroll_period_id = ?", (payroll_period_id,))
            cursor.execute("DELETE FROM employee_payslips WHERE payroll_period_id = ?", (payroll_period_id,))
            cursor.execute("""
                DELETE FROM payroll_run_employees WHERE run_id IN (
                    SELECT id FROM payroll_runs WHERE payroll_period_id = ? AND id != ?
                )
            """, (payroll_period_id, run_id))
            cursor.execute("DELETE FROM payroll_runs WHERE payroll_period_id = ? AND id != ?", (payroll_period_id, run_id))

            for prof in profiles:
                emp_id = prof["employee_id"]

                # Fetch attendance summary from Phase 17
                att = conn.execute("""
                    SELECT * FROM workforce_payroll_summaries
                    WHERE employee_id = ? AND payroll_period = ?
                """, (emp_id, period["period_code"].replace("PR-", ""))).fetchone()

                payable_days = float(att["payable_days"]) if att else float(total_calendar_days)
                unpaid_leave_days = float(att["unpaid_leave_days"]) if att else 0.0
                ot_hours = float(att["approved_overtime_hours"]) if att else 0.0

                base_salary = prof["base_salary_paise"] or prof["struct_basic"]

                # Prorated basic pay
                if total_calendar_days > 0:
                    basic_pay = int(round(base_salary * (payable_days / total_calendar_days)))
                else:
                    basic_pay = base_salary

                # Allowances
                da_paise = int(round(basic_pay * (prof["da_pct"] / 100.0)))
                hra_paise = int(round(basic_pay * (prof["hra_pct"] / 100.0)))
                conv_paise = int(round(prof["conveyance_allowance_paise"] * (payable_days / total_calendar_days)))
                med_paise = int(round(prof["medical_allowance_paise"] * (payable_days / total_calendar_days)))
                spec_paise = int(round(prof["special_allowance_paise"] * (payable_days / total_calendar_days)))

                # Overtime pay
                hourly_rate = (base_salary / (30 * 8)) * prof["overtime_rate_multiplier"]
                ot_pay = int(round(ot_hours * hourly_rate))

                # Arrears
                arr_row = conn.execute("""
                    SELECT coalesce(SUM(calculated_arrears_paise), 0)
                    FROM payroll_arrears
                    WHERE employee_id = ? AND status = 'Pending'
                """, (emp_id,)).fetchone()
                arrears_paise = arr_row[0] if arr_row else 0

                gross_earnings = basic_pay + da_paise + hra_paise + conv_paise + med_paise + spec_paise + ot_pay + arrears_paise

                # Deductions
                pf_ee = int(round(basic_pay * (prof["pf_rate_employee_pct"] / 100.0))) if prof["pf_eligible"] else 0
                esi_ee = int(round(gross_earnings * (prof["esi_rate_employee_pct"] / 100.0))) if (prof["esi_eligible"] and gross_earnings <= 2100000) else 0

                # Professional Tax slab: 200 INR (20,000 paise) if gross > 15,000 INR
                pt_paise = 20000 if (prof["pt_eligible"] and gross_earnings > 1500000) else 0

                # TDS Tax
                tds_paise = int(round(gross_earnings * (prof["tax_slab_pct"] / 100.0)))

                # Advance Recovery from Phase 15
                rec_row = conn.execute("""
                    SELECT id, monthly_installment_paise, total_recoverable_paise, recovered_paise
                    FROM payroll_recovery_instructions
                    WHERE employee_id = ? AND status = 'Active'
                """, (emp_id,)).fetchone()
                adv_rec_paise = 0
                if rec_row:
                    remaining = rec_row["total_recoverable_paise"] - rec_row["recovered_paise"]
                    target_rec = min(rec_row["monthly_installment_paise"], remaining)
                    statutory_ded = pf_ee + esi_ee + pt_paise + tds_paise
                    avail_for_rec = max(0, gross_earnings - statutory_ded)
                    adv_rec_paise = min(target_rec, avail_for_rec)

                total_deductions = pf_ee + esi_ee + pt_paise + tds_paise + adv_rec_paise
                if total_deductions > gross_earnings:
                    total_deductions = gross_earnings
                net_salary = max(0, gross_earnings - total_deductions)

                # Employer Contributions
                pf_er = int(round(basic_pay * (prof["pf_rate_employer_pct"] / 100.0))) if prof["pf_eligible"] else 0
                esi_er = int(round(gross_earnings * (prof["esi_rate_employer_pct"] / 100.0))) if (prof["esi_eligible"] and gross_earnings <= 2100000) else 0
                total_er = pf_er + esi_er

                calc_json = json.dumps({
                    "payable_days": payable_days,
                    "ot_hours": ot_hours,
                    "basic_pay": basic_pay,
                    "da": da_paise,
                    "hra": hra_paise,
                    "conveyance": conv_paise,
                    "medical": med_paise,
                    "special": spec_paise,
                    "overtime": ot_pay,
                    "arrears": arrears_paise,
                    "pf_ee": pf_ee,
                    "esi_ee": esi_ee,
                    "pt": pt_paise,
                    "tds": tds_paise,
                    "adv_rec": adv_rec_paise,
                    "pf_er": pf_er,
                    "esi_er": esi_er
                })

                cursor.execute("""
                    INSERT INTO payroll_run_employees (
                        run_id, employee_id, payroll_profile_id, structure_id, total_calendar_days,
                        payable_days, unpaid_leave_days, overtime_hours, basic_pay_paise, da_paise,
                        hra_paise, conveyance_paise, medical_paise, special_allowance_paise,
                        overtime_pay_paise, bonus_incentive_paise, arrears_pay_paise, gross_earnings_paise,
                        pf_employee_paise, esi_employee_paise, professional_tax_paise, tds_tax_paise,
                        advance_recovery_paise, total_deductions_paise, net_salary_paise,
                        pf_employer_paise, esi_employer_paise, total_employer_cost_paise,
                        calculation_details_json, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Calculated')
                """, (
                    run_id, emp_id, prof["id"], prof["salary_structure_id"], total_calendar_days,
                    payable_days, unpaid_leave_days, ot_hours, basic_pay, da_paise,
                    hra_paise, conv_paise, med_paise, spec_paise,
                    ot_pay, 0, arrears_paise, gross_earnings,
                    pf_ee, esi_ee, pt_paise, tds_paise,
                    adv_rec_paise, total_deductions, net_salary,
                    pf_er, esi_er, gross_earnings + total_er,
                    calc_json
                ))

                total_gross += gross_earnings
                total_ded += total_deductions
                total_net += net_salary
                total_er_cost += total_er

            # Update run summary
            cursor.execute("""
                UPDATE payroll_runs
                SET status = 'Completed', total_employees = ?, gross_pay_paise = ?,
                    deductions_paise = ?, net_pay_paise = ?, employer_cost_paise = ?
                WHERE id = ?
            """, (len(profiles), total_gross, total_ded, total_net, total_er_cost, run_id))

            # Update period totals and status
            cursor.execute("""
                UPDATE payroll_periods
                SET status = 'Under_Review', total_employees_count = ?, gross_earnings_paise = ?,
                    total_deductions_paise = ?, net_salaries_paise = ?,
                    employer_contributions_paise = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (len(profiles), total_gross, total_ded, total_net, total_er_cost, payroll_period_id))

            # Record audit
            cursor.execute("""
                INSERT INTO payroll_approval_records (
                    payroll_period_id, action_type, action_by_user_id, remarks
                ) VALUES (?, 'Calculated', ?, 'Automated payroll calculation executed successfully')
            """, (payroll_period_id, executed_by_user_id))

            conn.commit()
            return {
                "run_id": run_id,
                "run_reference": run_ref,
                "payroll_period_id": payroll_period_id,
                "total_employees": len(profiles),
                "gross_pay_paise": total_gross,
                "total_deductions_paise": total_ded,
                "net_salaries_paise": total_net,
                "employer_cost_paise": total_er_cost,
                "status": "Under_Review"
            }
        finally:
            conn.close()

    # =====================================================================
    # 5. Payroll Review & Approval Workflow (Maker-Checker)
    # =====================================================================
    @classmethod
    def review_payroll(cls, payroll_period_id: int, action: PayrollApprovalRequest) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            period = cls.get_payroll_period(payroll_period_id, conn=conn)
            if not period:
                raise ValueError("Payroll period not found.")

            now_iso = datetime.now().isoformat()
            if action.action_type == "Approved":
                cursor.execute("""
                    UPDATE payroll_periods
                    SET status = 'Approved', approved_by_user_id = ?, approved_at = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (action.action_by_user_id, now_iso, payroll_period_id))

                cursor.execute("""
                    UPDATE payroll_run_employees
                    SET status = 'Approved'
                    WHERE run_id IN (SELECT id FROM payroll_runs WHERE payroll_period_id = ?)
                """, (payroll_period_id,))
            else:
                cursor.execute("""
                    UPDATE payroll_periods
                    SET status = 'Draft', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payroll_period_id,))

            # Record approval trail
            cursor.execute("""
                INSERT INTO payroll_approval_records (
                    payroll_period_id, action_type, action_by_user_id, remarks
                ) VALUES (?, ?, ?, ?)
            """, (payroll_period_id, action.action_type, action.action_by_user_id, action.remarks))

            conn.commit()
            return cls.get_payroll_period(payroll_period_id, conn=conn)
        finally:
            conn.close()

    # =====================================================================
    # 6. Payslip Generation & Employee Self-Service (ESS)
    # =====================================================================
    @classmethod
    def generate_and_publish_payslips(cls, payroll_period_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            period = cls.get_payroll_period(payroll_period_id, conn=conn)
            if not period:
                raise ValueError("Payroll period not found.")
            if period["status"] not in ("Approved", "Processed", "Paid"):
                raise ValueError(f"Cannot generate payslips for period in {period['status']} status. Approval required.")

            run_emps = conn.execute("""
                SELECT re.*, ep.employee_code, ep.first_name, ep.last_name
                FROM payroll_run_employees re
                JOIN employee_profiles ep ON re.employee_id = ep.id
                WHERE re.run_id = (
                    SELECT id FROM payroll_runs WHERE payroll_period_id = ? ORDER BY id DESC LIMIT 1
                )
            """, (payroll_period_id,)).fetchall()

            issue_dt = date.today().isoformat()
            published_count = 0

            for re in run_emps:
                emp_id = re["employee_id"]
                words = number_to_words_inr(re["net_salary_paise"])
                psl_num = f"HMS-PSL-{period['period_code'].replace('PR-', '')}-{emp_id:04d}"

                cursor.execute("""
                    INSERT OR REPLACE INTO employee_payslips (
                        payslip_number, payroll_run_employee_id, payroll_period_id, employee_id,
                        issue_date, gross_earnings_paise, total_deductions_paise, net_salary_paise,
                        net_salary_words, payment_status, is_published
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', 1)
                """, (
                    psl_num, re["id"], payroll_period_id, emp_id,
                    issue_dt, re["gross_earnings_paise"], re["total_deductions_paise"],
                    re["net_salary_paise"], words
                ))
                published_count += 1

            cursor.execute("""
                UPDATE payroll_periods SET status = 'Processed', updated_at = CURRENT_TIMESTAMP WHERE id = ?
            """, (payroll_period_id,))

            conn.commit()
            return {
                "payroll_period_id": payroll_period_id,
                "payslips_published": published_count,
                "status": "Processed"
            }
        finally:
            conn.close()

    @classmethod
    def get_employee_payslip(cls, employee_id: int, payroll_period_id: int,
                             current_user_id: int = 1) -> Optional[Dict[str, Any]]:
        """
        Retrieves payslip with breakdown, enforcing access boundaries.
        """
        conn = get_db_connection()
        try:
            # Enforce strict confidentiality
            if current_user_id != 1:
                u_row = conn.execute("SELECT id, user_id FROM employee_profiles WHERE id = ?", (employee_id,)).fetchone()
                user_matches = u_row and (u_row["user_id"] == current_user_id)
                if not user_matches:
                    roles = [r[0].lower() for r in conn.execute(
                        "SELECT r.name FROM user_roles ur JOIN roles r ON ur.role_id = r.id WHERE ur.user_id = ?",
                        (current_user_id,)
                    ).fetchall()]
                    if not any(rl in ("super_admin", "admin", "warden") for rl in roles):
                        raise PermissionError(f"Access denied: User {current_user_id} is unauthorized to view payslip of employee {employee_id}.")

            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT 
                    ps.*,
                    pp.period_code, pp.period_name,
                    ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                    d.name AS department_name, des.name AS designation_name,
                    prof.bank_account_number,
                    re.basic_pay_paise, re.da_paise, re.hra_paise, re.conveyance_paise,
                    re.medical_paise, re.special_allowance_paise, re.overtime_pay_paise, re.arrears_pay_paise,
                    re.pf_employee_paise, re.esi_employee_paise, re.professional_tax_paise, re.tds_tax_paise,
                    re.advance_recovery_paise
                FROM employee_payslips ps
                JOIN payroll_periods pp ON ps.payroll_period_id = pp.id
                JOIN employee_profiles ep ON ps.employee_id = ep.id
                LEFT JOIN departments d ON ep.department_id = d.id
                LEFT JOIN designations des ON ep.designation_id = des.id
                LEFT JOIN employee_payroll_profiles prof ON ep.id = prof.employee_id
                JOIN payroll_run_employees re ON ps.payroll_run_employee_id = re.id
                WHERE ps.employee_id = ? AND ps.payroll_period_id = ?
            """, (employee_id, payroll_period_id)).fetchone()

            if not row:
                return None

            d = dict(row)
            # Mask bank account for privacy
            acc = d.get("bank_account_number") or ""
            d["bank_account_masked"] = f"XXXX-XXXX-{acc[-4:]}" if len(acc) >= 4 else "XXXX-XXXX"
            d["is_published"] = bool(d.get("is_published", 0))

            d["earnings_breakdown"] = {
                "Basic": d["basic_pay_paise"],
                "Dearness_Allowance": d["da_paise"],
                "HRA": d["hra_paise"],
                "Conveyance": d["conveyance_paise"],
                "Medical": d["medical_paise"],
                "Special_Allowance": d["special_allowance_paise"],
                "Overtime": d["overtime_pay_paise"],
                "Arrears": d["arrears_pay_paise"]
            }
            d["deductions_breakdown"] = {
                "Provident_Fund": d["pf_employee_paise"],
                "ESI": d["esi_employee_paise"],
                "Professional_Tax": d["professional_tax_paise"],
                "TDS": d["tds_tax_paise"],
                "Advance_Recovery": d["advance_recovery_paise"]
            }
            return d
        finally:
            conn.close()

    # =====================================================================
    # 7. Salary Revisions & Arrears
    # =====================================================================
    @classmethod
    def create_salary_revision(cls, data: SalaryRevisionCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cur_prof = conn.execute("SELECT * FROM employee_payroll_profiles WHERE employee_id = ?", (data.employee_id,)).fetchone()
            if not cur_prof:
                raise ValueError("Employee payroll profile not found.")

            prev_base = cur_prof["base_salary_paise"]
            prev_struct = cur_prof["salary_structure_id"]

            rev_ref = cls._gen_ref("REV", conn, "salary_revisions", "revision_reference")
            cursor.execute("""
                INSERT INTO salary_revisions (
                    revision_reference, employee_id, previous_structure_id, new_structure_id,
                    previous_base_paise, new_base_paise, effective_date, reason,
                    approved_by_user_id, approved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                rev_ref, data.employee_id, prev_struct, data.new_structure_id,
                prev_base, data.new_base_paise, data.effective_date, data.reason,
                data.approved_by_user_id
            ))
            rev_id = cursor.lastrowid

            # Update active profile
            cursor.execute("""
                UPDATE employee_payroll_profiles
                SET base_salary_paise = ?, salary_structure_id = ?, updated_at = CURRENT_TIMESTAMP
                WHERE employee_id = ?
            """, (data.new_base_paise, data.new_structure_id, data.employee_id))

            conn.commit()
            row = conn.execute("SELECT * FROM salary_revisions WHERE id = ?", (rev_id,)).fetchone()
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def record_arrears(cls, data: PayrollArrearsCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            arr_ref = cls._gen_ref("ARR", conn, "payroll_arrears", "arrears_reference")
            cursor.execute("""
                INSERT INTO payroll_arrears (
                    arrears_reference, employee_id, from_period, to_period,
                    calculated_arrears_paise, payout_period_id, status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
            """, (
                arr_ref, data.employee_id, data.from_period, data.to_period,
                data.calculated_arrears_paise, data.payout_period_id, data.notes
            ))
            arr_id = cursor.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM payroll_arrears WHERE id = ?", (arr_id,)).fetchone()
            return dict(row)
        finally:
            conn.close()

    # =====================================================================
    # 8. Advance Recovery Instructions
    # =====================================================================
    @classmethod
    def create_recovery_instruction(cls, data: PayrollRecoveryInstructionCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            inst_ref = cls._gen_ref("REC", conn, "payroll_recovery_instructions", "instruction_reference")
            cursor.execute("""
                INSERT INTO payroll_recovery_instructions (
                    instruction_reference, employee_id, advance_request_id,
                    total_recoverable_paise, monthly_installment_paise, status
                ) VALUES (?, ?, ?, ?, ?, 'Active')
            """, (
                inst_ref, data.employee_id, data.advance_request_id,
                data.total_recoverable_paise, data.monthly_installment_paise
            ))
            inst_id = cursor.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM payroll_recovery_instructions WHERE id = ?", (inst_id,)).fetchone()
            return dict(row)
        finally:
            conn.close()

    # =====================================================================
    # 9. Payment Batches & Disbursement
    # =====================================================================
    @classmethod
    def create_payment_batch(cls, data: PaymentBatchCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            period = cls.get_payroll_period(data.payroll_period_id, conn=conn)
            if not period:
                raise ValueError("Payroll period not found.")

            payslips = conn.execute("""
                SELECT ps.*, pp.bank_account_number, pp.bank_ifsc_code
                FROM employee_payslips ps
                JOIN employee_payroll_profiles pp ON ps.employee_id = pp.employee_id
                WHERE ps.payroll_period_id = ? AND ps.payment_status = 'Pending'
            """, (data.payroll_period_id,)).fetchall()

            if not payslips:
                raise ValueError("No pending payslips found for disbursement.")

            batch_ref = cls._gen_ref("BAT", conn, "payroll_payment_batches", "batch_reference")
            cursor.execute("""
                INSERT INTO payroll_payment_batches (
                    batch_reference, payroll_period_id, payment_method, bank_account_id,
                    total_transactions, total_disbursed_paise, status, processed_by_user_id
                ) VALUES (?, ?, ?, ?, 0, 0, 'Initiated', ?)
            """, (batch_ref, data.payroll_period_id, data.payment_method, data.bank_account_id, data.processed_by_user_id))
            batch_id = cursor.lastrowid

            total_paise = 0
            for ps in payslips:
                amount = ps["net_salary_paise"]
                cursor.execute("""
                    INSERT INTO payroll_payment_transactions (
                        batch_id, payslip_id, employee_id, amount_paise, payment_mode,
                        destination_account_number, destination_ifsc, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending')
                """, (
                    batch_id, ps["id"], ps["employee_id"], amount, data.payment_method,
                    ps["bank_account_number"], ps["bank_ifsc_code"]
                ))
                total_paise += amount

            cursor.execute("""
                UPDATE payroll_payment_batches
                SET total_transactions = ?, total_disbursed_paise = ?, status = 'Processing'
                WHERE id = ?
            """, (len(payslips), total_paise, batch_id))

            conn.commit()
            row = conn.execute("SELECT * FROM payroll_payment_batches WHERE id = ?", (batch_id,)).fetchone()
            res = dict(row)
            res["batch_number"] = res.get("batch_reference")
            res["total_amount_paise"] = res.get("total_disbursed_paise", 0)
            res["total_employees"] = res.get("total_transactions", 0)
            return res
        finally:
            conn.close()

    @classmethod
    def settle_payment_batch(cls, data: PaymentSettleRequest) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            batch = conn.execute("SELECT * FROM payroll_payment_batches WHERE id = ?", (data.batch_id,)).fetchone()
            if not batch:
                raise ValueError("Payment batch not found.")

            now_iso = datetime.now().isoformat()
            cursor.execute("""
                UPDATE payroll_payment_transactions
                SET status = 'Settled', utr_reference = ?, settled_at = ?
                WHERE batch_id = ?
            """, (data.utr_reference, now_iso, data.batch_id))

            cursor.execute("""
                UPDATE employee_payslips
                SET payment_status = 'Paid', payment_reference = ?
                WHERE id IN (SELECT payslip_id FROM payroll_payment_transactions WHERE batch_id = ?)
            """, (data.utr_reference, data.batch_id))

            cursor.execute("""
                UPDATE payroll_payment_batches
                SET status = 'Completed', processed_at = ?
                WHERE id = ?
            """, (now_iso, data.batch_id))

            # Update period status to Paid
            cursor.execute("""
                UPDATE payroll_periods
                SET status = 'Paid', disbursement_date = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (date.today().isoformat(), batch["payroll_period_id"]))

            conn.commit()
            row = conn.execute("SELECT * FROM payroll_payment_batches WHERE id = ?", (data.batch_id,)).fetchone()
            res = dict(row)
            res["batch_status"] = "Settled"
            res["payroll_period_status"] = "Paid"
            return res
        finally:
            conn.close()

    # =====================================================================
    # 10. Accounting Integration (Prompt 14 General Ledger)
    # =====================================================================
    @classmethod
    def post_payroll_journal_entry(cls, payroll_period_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """
        Posts balanced double-entry voucher into Prompt 14 General Ledger.
        Debits:
          - 5110: Basic Salaries & Wages Expense
          - 5120: Staff Allowances Expense (DA + HRA + Conveyance + Medical + Special)
          - 5130: Overtime & Duty Incentive Expense
          - 5140: Employer Statutory Contributions Expense (PF & ESI)
        Credits:
          - 2120: Net Salaries Payable
          - 2121: Provident Fund (PF) Payable (Employee + Employer)
          - 2122: Employee State Insurance (ESI) Payable (Employee + Employer)
          - 2123: Professional Tax Payable
          - 2124: TDS Payable
          - 2125: Salary Advance Recovery Clearing
        Invariant: Total Debits == Total Credits > 0.
        """
        conn = get_db_connection()
        try:
            period = cls.get_payroll_period(payroll_period_id, conn=conn)
            if not period:
                raise ValueError("Payroll period not found.")
            if period["journal_entry_id"]:
                return {"status": "Already_Posted", "message": "Journal entry already posted", "journal_entry_id": period["journal_entry_id"]}

            totals = conn.execute("""
                SELECT 
                    coalesce(SUM(basic_pay_paise), 0) AS basic_tot,
                    coalesce(SUM(da_paise + hra_paise + conveyance_paise + medical_paise + special_allowance_paise), 0) AS allow_tot,
                    coalesce(SUM(overtime_pay_paise + arrears_pay_paise), 0) AS ot_tot,
                    coalesce(SUM(pf_employer_paise + esi_employer_paise), 0) AS er_tot,
                    coalesce(SUM(net_salary_paise), 0) AS net_tot,
                    coalesce(SUM(pf_employee_paise + pf_employer_paise), 0) AS pf_tot,
                    coalesce(SUM(esi_employee_paise + esi_employer_paise), 0) AS esi_tot,
                    coalesce(SUM(professional_tax_paise), 0) AS pt_tot,
                    coalesce(SUM(tds_tax_paise), 0) AS tds_tot,
                    coalesce(SUM(advance_recovery_paise), 0) AS adv_tot
                FROM payroll_run_employees
                WHERE run_id = (SELECT id FROM payroll_runs WHERE payroll_period_id = ? ORDER BY id DESC LIMIT 1)
            """, (payroll_period_id,)).fetchone()

            basic_tot = totals["basic_tot"]
            allow_tot = totals["allow_tot"]
            ot_tot = totals["ot_tot"]
            er_tot = totals["er_tot"]
            net_tot = totals["net_tot"]
            pf_tot = totals["pf_tot"]
            esi_tot = totals["esi_tot"]
            pt_tot = totals["pt_tot"]
            tds_tot = totals["tds_tot"]
            adv_tot = totals["adv_tot"]

            total_debits = basic_tot + allow_tot + ot_tot + er_tot
            total_credits = net_tot + pf_tot + esi_tot + pt_tot + tds_tot + adv_tot

            if total_debits <= 0 or total_credits <= 0:
                raise ValueError("Cannot post journal entry for zero payroll amounts.")

            # Resolve GL Account IDs from Chart of Accounts
            def _get_acc_id(code: str) -> int:
                r = conn.execute("SELECT id FROM chart_of_accounts WHERE account_code = ?", (code,)).fetchone()
                return r[0] if r else 1

            lines = []
            if basic_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("5110"), entry_type="Debit", amount_paise=basic_tot, narration=f"{period['period_code']} Basic Salary Expense"))
            if allow_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("5120"), entry_type="Debit", amount_paise=allow_tot, narration=f"{period['period_code']} Staff Allowances Expense"))
            if ot_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("5130"), entry_type="Debit", amount_paise=ot_tot, narration=f"{period['period_code']} Overtime & Arrears Expense"))
            if er_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("5140"), entry_type="Debit", amount_paise=er_tot, narration=f"{period['period_code']} Employer Statutory Contributions"))

            if net_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("2120"), entry_type="Credit", amount_paise=net_tot, narration=f"{period['period_code']} Net Salaries Payable"))
            if pf_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("2121"), entry_type="Credit", amount_paise=pf_tot, narration=f"{period['period_code']} Provident Fund Payable"))
            if esi_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("2122"), entry_type="Credit", amount_paise=esi_tot, narration=f"{period['period_code']} ESI Payable"))
            if pt_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("2123"), entry_type="Credit", amount_paise=pt_tot, narration=f"{period['period_code']} Professional Tax Payable"))
            if tds_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("2124"), entry_type="Credit", amount_paise=tds_tot, narration=f"{period['period_code']} TDS Payable"))
            if adv_tot > 0:
                lines.append(JournalEntryLineItemDTO(account_id=_get_acc_id("2125"), entry_type="Credit", amount_paise=adv_tot, narration=f"{period['period_code']} Advance Recovery Clearing"))

            # Construct Payload
            dto = JournalEntryCreateDTO(
                voucher_type="General_Journal",
                entry_date=period["end_date"],
                narration=f"Monthly Payroll Accrual for {period['period_name']} ({period['period_code']})",
                source_module="PAYROLL",
                source_reference_id=str(payroll_period_id),
                source_reference_type="PAYROLL_PERIOD",
                lines=lines
            )

            # Post via Prompt 14 AccountingService
            res = AccountingService.create_journal_entry(payload=dto, current_user=current_user, auto_post=True)
            je_id = res.get("id")

            # Link journal entry to period
            cursor = conn.cursor()
            cursor.execute("UPDATE payroll_periods SET journal_entry_id = ? WHERE id = ?", (je_id, payroll_period_id))
            conn.commit()

            return {
                "status": "Success",
                "payroll_period_id": payroll_period_id,
                "journal_entry_id": je_id,
                "entry_number": res.get("entry_number"),
                "total_debits_paise": total_debits,
                "total_credits_paise": total_credits,
                "total_paise": total_debits
            }
        finally:
            conn.close()

    # =====================================================================
    # 11. Budget Integration (Prompt 15)
    # =====================================================================
    @classmethod
    def update_payroll_budget_utilization(cls, payroll_period_id: int) -> Dict[str, Any]:
        """
        Updates institutional_budgets utilized_paise for Staff Salaries & Operations budget category.
        """
        conn = get_db_connection()
        try:
            period = cls.get_payroll_period(payroll_period_id, conn=conn)
            if not period:
                raise ValueError("Payroll period not found.")

            total_cost = period["gross_earnings_paise"] + period["employer_contributions_paise"]

            # Locate active Staff Salaries budget
            cursor = conn.cursor()
            b = conn.execute("""
                SELECT id, budget_reference, allocated_paise, utilized_paise
                FROM institutional_budgets
                WHERE budget_category_id = 4 AND status IN ('Active', 'Approved')
                ORDER BY id ASC LIMIT 1
            """).fetchone()

            if not b:
                # Auto-seed initial approved staff salaries budget
                cursor.execute("""
                    INSERT INTO institutional_budgets (
                        budget_reference, budget_name, financial_year_id, period_type,
                        start_date, end_date, budget_category_id, cost_centre_id,
                        allocated_paise, approved_paise, revised_paise, committed_paise,
                        utilized_paise, warning_threshold_pct, status, budget_owner_user_id
                    ) VALUES (
                        'HMS-BDG-2026-HR-STAFF', 'FY 2026-2027 Staff Salaries Budget', 1, 'Annual',
                        '2026-04-01', '2027-03-31', 4, 1,
                        1000000000, 1000000000, 1000000000, 0,
                        0, 85.0, 'Approved', 1
                    )
                """)
                conn.commit()
                b = conn.execute("SELECT id, budget_reference, allocated_paise, utilized_paise FROM institutional_budgets WHERE budget_category_id = 4").fetchone()

            if b:
                new_utilized = b["utilized_paise"] + total_cost
                cursor.execute("""
                    UPDATE institutional_budgets
                    SET utilized_paise = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (new_utilized, b["id"]))
                conn.commit()
                return {
                    "status": "Success",
                    "budget_id": b["id"],
                    "budget_reference": b["budget_reference"],
                    "previous_utilized_paise": b["utilized_paise"],
                    "added_payroll_cost_paise": total_cost,
                    "payroll_gross_paise": total_cost,
                    "new_utilized_paise": new_utilized,
                    "budget_category_id": 4
                }
            return {"status": "Not_Found", "message": "No active Staff Salaries budget found to update"}
        finally:
            conn.close()

    # =====================================================================
    # 12. Payroll Reports & Analytics
    # =====================================================================
    @classmethod
    def get_payroll_register(cls, payroll_period_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            period = conn.execute("SELECT * FROM payroll_periods WHERE id = ?", (payroll_period_id,)).fetchone()
            rows = conn.execute("""
                SELECT 
                    re.*,
                    ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                    d.name AS department_name, des.name AS designation_name,
                    pp.payroll_code, pp.bank_account_number, pp.bank_ifsc_code
                FROM payroll_run_employees re
                JOIN employee_profiles ep ON re.employee_id = ep.id
                LEFT JOIN departments d ON ep.department_id = d.id
                LEFT JOIN designations des ON ep.designation_id = des.id
                JOIN employee_payroll_profiles pp ON re.payroll_profile_id = pp.id
                WHERE re.run_id = (SELECT id FROM payroll_runs WHERE payroll_period_id = ? ORDER BY id DESC LIMIT 1)
                ORDER BY ep.id ASC
            """, (payroll_period_id,)).fetchall()
            emp_list = [dict(r) for r in rows]
            gross = sum(r["gross_earnings_paise"] for r in emp_list)
            deductions = sum(r["total_deductions_paise"] for r in emp_list)
            net = sum(r["net_salary_paise"] for r in emp_list)
            return {
                "period_id": payroll_period_id,
                "period_code": period["period_code"] if period else "",
                "period_name": period["period_name"] if period else "",
                "total_employees": len(emp_list),
                "summary": {
                    "gross_earnings_paise": gross,
                    "total_deductions_paise": deductions,
                    "net_salary_paise": net
                },
                "employees": emp_list
            }
        finally:
            conn.close()
