"""
FastAPI Router for Phase 18: Payroll, Salary, Allowance & Statutory Deduction Management
Module 4.3
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional, List, Dict, Any

from backend.app.models.payroll_dto import (
    SalaryStructureCreate, SalaryStructureUpdate, SalaryStructureResponse,
    PayrollProfileCreate, PayrollProfileUpdate, PayrollProfileResponse,
    PayrollPeriodCreate, PayrollPeriodResponse,
    PayrollRunExecuteRequest, PayrollApprovalRequest,
    SalaryRevisionCreate, PayrollArrearsCreate,
    PayrollRecoveryInstructionCreate,
    PaymentBatchCreate, PaymentSettleRequest,
    PayrollJournalPostRequest
)
from backend.app.services.payroll_service import PayrollService

router = APIRouter(prefix="/api/v1/payroll", tags=["Payroll & Salary Management"])


# =====================================================================
# 1. Salary Structures Endpoints
# =====================================================================
@router.get("/structures", response_model=List[Dict[str, Any]])
def list_salary_structures(active_only: bool = True):
    """List configured salary structures."""
    return PayrollService.list_salary_structures(active_only)


@router.post("/structures", status_code=status.HTTP_201_CREATED)
def create_salary_structure(data: SalaryStructureCreate):
    """Create a new grade-based salary structure."""
    try:
        return PayrollService.create_salary_structure(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/structures/{structure_id}")
def get_salary_structure(structure_id: int):
    """Get details of a specific salary structure."""
    st = PayrollService.get_salary_structure(structure_id)
    if not st:
        raise HTTPException(status_code=404, detail="Salary structure not found")
    return st


# =====================================================================
# 2. Employee Payroll Profiles Endpoints
# =====================================================================
@router.get("/profiles", response_model=List[Dict[str, Any]])
def list_payroll_profiles(
    department_id: Optional[int] = None,
    pay_grade: Optional[str] = None,
    active_only: bool = True
):
    """List employee payroll profiles."""
    return PayrollService.list_payroll_profiles(department_id, pay_grade, active_only)


@router.post("/profiles", status_code=status.HTTP_201_CREATED)
def create_payroll_profile(data: PayrollProfileCreate):
    """Create or link payroll profile to employee master record."""
    try:
        return PayrollService.create_payroll_profile(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/profiles/{employee_id}")
def get_payroll_profile(employee_id: int):
    """Get payroll profile for a specific employee."""
    prof = PayrollService.get_payroll_profile(employee_id)
    if not prof:
        raise HTTPException(status_code=404, detail="Payroll profile not found")
    return prof


# =====================================================================
# 3. Payroll Period Endpoints
# =====================================================================
@router.get("/periods", response_model=List[Dict[str, Any]])
def list_payroll_periods(status: Optional[str] = None):
    """List payroll periods."""
    return PayrollService.list_payroll_periods(status)


@router.post("/periods", status_code=status.HTTP_201_CREATED)
def create_payroll_period(data: PayrollPeriodCreate):
    """Create a new payroll period cycle."""
    try:
        return PayrollService.create_payroll_period(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/periods/{period_id}")
def get_payroll_period(period_id: int):
    """Get payroll period details."""
    p = PayrollService.get_payroll_period(period_id)
    if not p:
        raise HTTPException(status_code=404, detail="Payroll period not found")
    return p


# =====================================================================
# 4. Payroll Calculation & Approval Endpoints
# =====================================================================
@router.post("/calculate", status_code=status.HTTP_200_OK)
def calculate_payroll(data: PayrollRunExecuteRequest):
    """Execute monthly payroll calculation from attendance, leave, and overtime."""
    try:
        return PayrollService.execute_payroll_calculation(
            payroll_period_id=data.payroll_period_id,
            run_type=data.run_type,
            executed_by_user_id=data.executed_by_user_id
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/review/{period_id}")
def review_payroll(period_id: int, action: PayrollApprovalRequest):
    """Maker-Checker review and approval/rejection of calculated payroll."""
    try:
        return PayrollService.review_payroll(period_id, action)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 5. Payslips & Employee Self-Service (ESS)
# =====================================================================
@router.post("/payslips/generate-and-publish")
def generate_and_publish_payslips(payroll_period_id: int = Query(...)):
    """Generate and publish official payslips for an approved payroll period."""
    try:
        return PayrollService.generate_and_publish_payslips(payroll_period_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/payslips/{employee_id}/{period_id}")
def get_employee_payslip(employee_id: int, period_id: int, current_user_id: int = Query(1)):
    """Get single employee payslip with itemized earnings and deductions."""
    psl = PayrollService.get_employee_payslip(employee_id, period_id, current_user_id)
    if not psl:
        raise HTTPException(status_code=404, detail="Payslip not found for employee and period")
    return psl


# =====================================================================
# 6. Salary Revisions & Arrears
# =====================================================================
@router.post("/revisions", status_code=status.HTTP_201_CREATED)
def create_salary_revision(data: SalaryRevisionCreate):
    """Record an official salary revision preserving historical structure."""
    try:
        return PayrollService.create_salary_revision(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/arrears", status_code=status.HTTP_201_CREATED)
def record_arrears(data: PayrollArrearsCreate):
    """Record retroactive salary arrears for subsequent payout."""
    try:
        return PayrollService.record_arrears(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 7. Advance Recovery Instructions
# =====================================================================
@router.post("/recoveries", status_code=status.HTTP_201_CREATED)
def create_recovery_instruction(data: PayrollRecoveryInstructionCreate):
    """Link staff advance recovery from Phase 15 to payroll deductions."""
    try:
        return PayrollService.create_recovery_instruction(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 8. Payment Batches & Disbursements
# =====================================================================
@router.post("/disbursements/batches", status_code=status.HTTP_201_CREATED)
def create_payment_batch(data: PaymentBatchCreate):
    """Create salary disbursement batch for bank transfer."""
    try:
        return PayrollService.create_payment_batch(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/disbursements/settle")
def settle_payment_batch(data: PaymentSettleRequest):
    """Settle disbursement batch with bank UTR reference."""
    try:
        return PayrollService.settle_payment_batch(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 9. Accounting & Budget Integration
# =====================================================================
@router.post("/accounting/post-journal")
def post_payroll_journal(data: PayrollJournalPostRequest):
    """Post balanced double-entry payroll voucher into Prompt 14 General Ledger."""
    try:
        user_dict = {"id": data.posted_by_user_id, "user_id": data.posted_by_user_id}
        return PayrollService.post_payroll_journal_entry(data.payroll_period_id, user_dict)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/budget/utilize")
def update_payroll_budget(payroll_period_id: int = Query(...)):
    """Update Prompt 15 Staff Salaries institutional budget utilization."""
    try:
        return PayrollService.update_payroll_budget_utilization(payroll_period_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 10. Reports
# =====================================================================
@router.get("/reports/register/{period_id}")
def get_payroll_register(period_id: int):
    """Get full monthly payroll register with individual employee breakdowns."""
    return PayrollService.get_payroll_register(period_id)
