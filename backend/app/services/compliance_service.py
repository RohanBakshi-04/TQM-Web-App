"""Institutional Compliance, Statutory Audit & Regulatory Management Service (Module 4.27 - Phase 42)
"""
import sqlite3
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta

from backend.app.database.connection import get_db_connection
from backend.app.models.compliance_dto import (
    ComplianceFrameworkCreateDTO, ComplianceFrameworkUpdateDTO,
    ComplianceRequirementCreateDTO, ComplianceRequirementUpdateDTO,
    ComplianceEvidenceCreateDTO, ComplianceEvidenceVerifyDTO,
    ComplianceAuditCreateDTO, ComplianceAuditUpdateDTO, ComplianceAuditAssessmentCreateDTO,
    ComplianceRiskCreateDTO, ComplianceRiskUpdateDTO,
    RegulatoryDeadlineCreateDTO, RegulatoryDeadlineUpdateDTO,
    ComplianceDashboardResponseDTO, DepartmentComplianceStatusDTO, ComplianceCalendarItemDTO
)

logger = logging.getLogger("compliance_service")

class InstitutionalComplianceService:

    # =========================================================================
    # 1. Compliance Frameworks
    # =========================================================================

    @staticmethod
    def list_frameworks(status: Optional[str] = None, mandatory_only: bool = False) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "SELECT * FROM compliance_frameworks WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if mandatory_only:
            query += " AND is_mandatory = 1"
        query += " ORDER BY id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_framework(framework_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM compliance_frameworks WHERE id = ?", (framework_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_framework(dto: ComplianceFrameworkCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO compliance_frameworks (
                framework_code, framework_name, issuing_authority, jurisdiction,
                scope, institution_id, is_mandatory, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.framework_code, dto.framework_name, dto.issuing_authority, dto.jurisdiction,
            dto.scope, dto.institution_id or 1, dto.is_mandatory if dto.is_mandatory is not None else 1, dto.description
        ))
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM compliance_frameworks WHERE id = ?", (new_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row)

    @staticmethod
    def update_framework(framework_id: int, dto: ComplianceFrameworkUpdateDTO) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        fields = []
        values = []
        for k, v in dto.model_dump(exclude_unset=True).items():
            if v is not None:
                fields.append(f"{k} = ?")
                values.append(v)
        if not fields:
            conn.close()
            return InstitutionalComplianceService.get_framework(framework_id)
        fields.append("updated_at = CURRENT_TIMESTAMP")
        values.append(framework_id)
        query = f"UPDATE compliance_frameworks SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()
        cursor.execute("SELECT * FROM compliance_frameworks WHERE id = ?", (framework_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    # =========================================================================
    # 2. Compliance Categories
    # =========================================================================

    @staticmethod
    def list_categories(active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "SELECT * FROM compliance_categories WHERE 1=1"
        if active_only:
            query += " AND is_active = 1"
        query += " ORDER BY display_order ASC, id ASC"
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    # =========================================================================
    # 3. Compliance Register (Requirements)
    # =========================================================================

    @staticmethod
    def list_requirements(
        framework_id: Optional[int] = None,
        category_id: Optional[int] = None,
        status: Optional[str] = None,
        department_id: Optional[int] = None,
        risk_level: Optional[str] = None,
        search: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            SELECT r.*, 
                   f.framework_name, 
                   c.category_name,
                   d.name as responsible_department_name,
                   u.username as compliance_owner_name,
                   (SELECT COUNT(*) FROM compliance_evidence_records e WHERE e.requirement_id = r.id) as evidence_count
            FROM compliance_requirements r
            LEFT JOIN compliance_frameworks f ON r.framework_id = f.id
            LEFT JOIN compliance_categories c ON r.category_id = c.id
            LEFT JOIN departments d ON r.responsible_department_id = d.id
            LEFT JOIN users u ON r.compliance_owner_id = u.id
            WHERE 1=1
        """
        params = []
        if framework_id:
            query += " AND r.framework_id = ?"
            params.append(framework_id)
        if category_id:
            query += " AND r.category_id = ?"
            params.append(category_id)
        if status:
            query += " AND r.current_status = ?"
            params.append(status)
        if department_id:
            query += " AND r.responsible_department_id = ?"
            params.append(department_id)
        if risk_level:
            query += " AND r.risk_level = ?"
            params.append(risk_level)
        if search:
            query += " AND (r.requirement_code LIKE ? OR r.title LIKE ? OR r.description LIKE ?)"
            s_param = f"%{search}%"
            params.extend([s_param, s_param, s_param])

        query += " ORDER BY r.risk_level DESC, r.due_date ASC, r.id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_requirement(requirement_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.*, 
                   f.framework_name, 
                   c.category_name,
                   d.name as responsible_department_name,
                   u.username as compliance_owner_name,
                   (SELECT COUNT(*) FROM compliance_evidence_records e WHERE e.requirement_id = r.id) as evidence_count
            FROM compliance_requirements r
            LEFT JOIN compliance_frameworks f ON r.framework_id = f.id
            LEFT JOIN compliance_categories c ON r.category_id = c.id
            LEFT JOIN departments d ON r.responsible_department_id = d.id
            LEFT JOIN users u ON r.compliance_owner_id = u.id
            WHERE r.id = ?
        """, (requirement_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_requirement(dto: ComplianceRequirementCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        if dto.applicability_status == "Not_Applicable" and not dto.not_applicable_justification:
            raise ValueError("Justification is mandatory when marking a requirement Not Applicable.")

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO compliance_requirements (
                requirement_code, framework_id, category_id, title, description,
                authority_source_reference, responsible_department_id, compliance_owner_id,
                institution_id, campus_id, hostel_id, applicability_status,
                not_applicable_justification, current_status, risk_level, effective_date,
                due_date, review_frequency_months, evidence_requirements_summary, notes_and_history
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.requirement_code, dto.framework_id, dto.category_id, dto.title, dto.description,
            dto.authority_source_reference, dto.responsible_department_id, dto.compliance_owner_id,
            dto.institution_id or 1, dto.campus_id, dto.hostel_id, dto.applicability_status,
            dto.not_applicable_justification, dto.current_status or "Not_Assessed",
            dto.risk_level or "Medium", dto.effective_date, dto.due_date,
            dto.review_frequency_months or 12, dto.evidence_requirements_summary, dto.notes_and_history
        ))
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return InstitutionalComplianceService.get_requirement(new_id)

    @staticmethod
    def update_requirement(requirement_id: int, dto: ComplianceRequirementUpdateDTO, user_id: int) -> Optional[Dict[str, Any]]:
        existing = InstitutionalComplianceService.get_requirement(requirement_id)
        if not existing:
            return None

        applicability = dto.applicability_status or existing["applicability_status"]
        justification = dto.not_applicable_justification if dto.not_applicable_justification is not None else existing.get("not_applicable_justification")
        if applicability == "Not_Applicable" and not justification:
            raise ValueError("Justification is mandatory when marking a requirement Not Applicable.")

        conn = get_db_connection()
        cursor = conn.cursor()
        fields = []
        values = []
        for k, v in dto.model_dump(exclude_unset=True).items():
            if v is not None:
                fields.append(f"{k} = ?")
                values.append(v)
        if not fields:
            conn.close()
            return existing

        fields.append("updated_at = CURRENT_TIMESTAMP")
        values.append(requirement_id)
        query = f"UPDATE compliance_requirements SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        return InstitutionalComplianceService.get_requirement(requirement_id)

    # =========================================================================
    # 4. Compliance Evidence Management
    # =========================================================================

    @staticmethod
    def list_evidence(requirement_id: Optional[int] = None, verification_status: Optional[str] = None, is_admin: bool = False) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            SELECT e.*, 
                   r.requirement_code, 
                   r.title as requirement_title,
                   u.username as uploaded_by_name,
                   v.username as verified_by_name
            FROM compliance_evidence_records e
            JOIN compliance_requirements r ON e.requirement_id = r.id
            JOIN users u ON e.uploaded_by_user_id = u.id
            LEFT JOIN users v ON e.verified_by_user_id = v.id
            WHERE 1=1
        """
        params = []
        if requirement_id:
            query += " AND e.requirement_id = ?"
            params.append(requirement_id)
        if verification_status:
            query += " AND e.verification_status = ?"
            params.append(verification_status)
        if not is_admin:
            query += " AND e.is_confidential = 0"

        query += " ORDER BY e.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def submit_evidence(dto: ComplianceEvidenceCreateDTO, uploaded_by_user_id: int) -> Dict[str, Any]:
        req = InstitutionalComplianceService.get_requirement(dto.requirement_id)
        if not req:
            raise ValueError(f"Requirement with ID {dto.requirement_id} does not exist.")

        conn = get_db_connection()
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM compliance_evidence_records")
        count = cursor.fetchone()[0] + 1
        evidence_code = f"EVID-{year}-{count:04d}"

        today_str = date.today().isoformat()
        cursor.execute("""
            INSERT INTO compliance_evidence_records (
                evidence_code, requirement_id, document_id, evidence_type, title,
                description, file_path, uploaded_by_user_id, submission_date,
                verification_status, expiry_date, version_number, is_confidential
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?, ?)
        """, (
            evidence_code, dto.requirement_id, dto.document_id, dto.evidence_type, dto.title,
            dto.description, dto.file_path, uploaded_by_user_id, today_str,
            dto.expiry_date, dto.version_number or "1.0", dto.is_confidential or 0
        ))
        new_id = cursor.lastrowid

        # Update requirement status to Under_Review or In_Progress if was Evidence_Pending
        if req["current_status"] in ("Evidence_Pending", "Not_Assessed"):
            cursor.execute("""
                UPDATE compliance_requirements 
                SET current_status = 'Under_Review', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (dto.requirement_id,))

        conn.commit()
        conn.close()

        ev_list = InstitutionalComplianceService.list_evidence(is_admin=True)
        return next((e for e in ev_list if e["id"] == new_id), None)

    @staticmethod
    def verify_evidence(evidence_id: int, dto: ComplianceEvidenceVerifyDTO, reviewer_user_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM compliance_evidence_records WHERE id = ?", (evidence_id,))
        ev = cursor.fetchone()
        if not ev:
            conn.close()
            return None

        now_str = datetime.now().isoformat()
        cursor.execute("""
            UPDATE compliance_evidence_records
            SET verification_status = ?,
                verified_by_user_id = ?,
                verified_at = ?,
                verification_notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.verification_status, reviewer_user_id, now_str, dto.verification_notes, evidence_id))

        # Check if all evidence for this requirement is verified
        req_id = ev["requirement_id"]
        if dto.verification_status == "Verified":
            cursor.execute("""
                SELECT COUNT(*) FROM compliance_evidence_records 
                WHERE requirement_id = ? AND verification_status != 'Verified'
            """, (req_id,))
            unverified_count = cursor.fetchone()[0]
            if unverified_count == 0:
                cursor.execute("""
                    UPDATE compliance_requirements 
                    SET current_status = 'Compliant', last_reviewed_date = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (date.today().isoformat(), req_id))
        elif dto.verification_status == "Rejected":
            cursor.execute("""
                UPDATE compliance_requirements 
                SET current_status = 'Evidence_Pending', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (req_id,))

        conn.commit()
        conn.close()
        ev_list = InstitutionalComplianceService.list_evidence(is_admin=True)
        return next((e for e in ev_list if e["id"] == evidence_id), None)

    # =========================================================================
    # 5. Compliance Audits (Integrated with TQM Phase 41)
    # =========================================================================

    @staticmethod
    def list_audits(status: Optional[str] = None, department_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            SELECT a.*, 
                   f.framework_name,
                   u.username as lead_auditor_name
            FROM compliance_audits a
            LEFT JOIN compliance_frameworks f ON a.framework_id = f.id
            JOIN users u ON a.lead_auditor_id = u.id
            WHERE 1=1
        """
        params = []
        if status:
            query += " AND a.audit_status = ?"
            params.append(status)
        if department_id:
            query += " AND a.department_id = ?"
            params.append(department_id)
        query += " ORDER BY a.scheduled_start_date DESC, a.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_audit(audit_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT a.*, 
                   f.framework_name,
                   u.username as lead_auditor_name
            FROM compliance_audits a
            LEFT JOIN compliance_frameworks f ON a.framework_id = f.id
            JOIN users u ON a.lead_auditor_id = u.id
            WHERE a.id = ?
        """, (audit_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        res = dict(row)
        cursor.execute("""
            SELECT ass.*, 
                   r.requirement_code, 
                   r.title as requirement_title
            FROM compliance_audit_assessments ass
            JOIN compliance_requirements r ON ass.requirement_id = r.id
            WHERE ass.compliance_audit_id = ?
            ORDER BY ass.id ASC
        """, (audit_id,))
        res["assessments"] = [dict(a) for a in cursor.fetchall()]
        conn.close()
        return res

    @staticmethod
    def create_audit(dto: ComplianceAuditCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM compliance_audits")
        count = cursor.fetchone()[0] + 1
        audit_code = f"COMP-AUD-{year}-{count:03d}"

        # If tqm_audit_id is not provided, optionally link to a created tqm_quality_audits record
        tqm_audit_id = dto.tqm_audit_id
        if not tqm_audit_id:
            cursor.execute("""
                INSERT INTO tqm_quality_audits (
                    audit_number, audit_title, audit_type, scope_description,
                    lead_auditor_id, department_id, hostel_id, scheduled_date, status
                ) VALUES (?, ?, 'Process_Specific', ?, ?, ?, ?, ?, 'Scheduled')
            """, (
                f"QAUD-STAT-{year}-{count:03d}", dto.audit_title, dto.audit_scope,
                dto.lead_auditor_id, dto.department_id, dto.hostel_id, dto.scheduled_start_date
            ))
            tqm_audit_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO compliance_audits (
                audit_code, tqm_audit_id, framework_id, audit_title, audit_scope,
                lead_auditor_id, department_id, hostel_id, scheduled_start_date,
                scheduled_end_date, audit_status, findings_summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled', ?)
        """, (
            audit_code, tqm_audit_id, dto.framework_id, dto.audit_title, dto.audit_scope,
            dto.lead_auditor_id, dto.department_id, dto.hostel_id, dto.scheduled_start_date,
            dto.scheduled_end_date, dto.findings_summary
        ))
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return InstitutionalComplianceService.get_audit(new_id)

    @staticmethod
    def add_audit_assessment(audit_id: int, dto: ComplianceAuditAssessmentCreateDTO, auditor_user_id: int) -> Dict[str, Any]:
        audit = InstitutionalComplianceService.get_audit(audit_id)
        if not audit:
            raise ValueError(f"Audit with ID {audit_id} does not exist.")

        conn = get_db_connection()
        cursor = conn.cursor()

        linked_nc_id = None
        # Integrate with Prompt 41 Nonconformities if finding is Non_Compliant or requested
        if dto.create_tqm_nonconformity or dto.assessed_status == "Non_Compliant":
            year = datetime.now().year
            cursor.execute("SELECT COUNT(*) FROM tqm_nonconformities")
            nc_count = cursor.fetchone()[0] + 1
            nc_num = f"NC-COMP-{year}-{nc_count:04d}"
            target_res_date = (date.today() + timedelta(days=14)).isoformat()
            cursor.execute("""
                INSERT INTO tqm_nonconformities (
                    nc_number, source_type, source_id, audit_id, department_id,
                    hostel_id, title, description, severity, responsible_owner_id,
                    identified_date, target_resolution_date, status
                ) VALUES (?, 'Audit', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open')
            """, (
                nc_num, audit_id, audit.get("tqm_audit_id"), audit.get("department_id"),
                audit.get("hostel_id"), f"Compliance Breach: {dto.finding_type}",
                dto.finding_description or f"Audit finding during {audit['audit_code']}",
                dto.severity or "Major", auditor_user_id, date.today().isoformat(),
                target_res_date
            ))
            linked_nc_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO compliance_audit_assessments (
                compliance_audit_id, requirement_id, assessed_status, finding_type,
                finding_description, evidence_verified_notes, linked_tqm_nonconformity_id,
                assessed_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            audit_id, dto.requirement_id, dto.assessed_status, dto.finding_type,
            dto.finding_description, dto.evidence_verified_notes, linked_nc_id, auditor_user_id
        ))

        # Update requirement status according to assessment
        if dto.assessed_status in ("Compliant", "Non_Compliant", "Partially_Compliant"):
            cursor.execute("""
                UPDATE compliance_requirements 
                SET current_status = ?, last_reviewed_date = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (dto.assessed_status, date.today().isoformat(), dto.requirement_id))

        # Recalculate audit statistics
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN assessed_status = 'Compliant' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN assessed_status = 'Non_Compliant' THEN 1 ELSE 0 END)
            FROM compliance_audit_assessments
            WHERE compliance_audit_id = ?
        """, (audit_id,))
        total_assessed, compliant_cnt, non_compliant_cnt = cursor.fetchone()

        cursor.execute("""
            UPDATE compliance_audits
            SET total_requirements_assessed = ?,
                compliant_count = ?,
                non_compliant_count = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (total_assessed, compliant_cnt or 0, non_compliant_cnt or 0, audit_id))

        conn.commit()
        conn.close()
        return InstitutionalComplianceService.get_audit(audit_id)

    @staticmethod
    def update_audit(audit_id: int, dto: ComplianceAuditUpdateDTO, user_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        fields = []
        values = []
        for k, v in dto.model_dump(exclude_unset=True).items():
            if v is not None:
                fields.append(f"{k} = ?")
                values.append(v)
        if not fields:
            conn.close()
            return InstitutionalComplianceService.get_audit(audit_id)
        fields.append("updated_at = CURRENT_TIMESTAMP")
        values.append(audit_id)
        query = f"UPDATE compliance_audits SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        return InstitutionalComplianceService.get_audit(audit_id)

    # =========================================================================
    # 6. Compliance Risk Management
    # =========================================================================

    @staticmethod
    def list_risks(level: Optional[str] = None, department_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            SELECT r.*, 
                   req.requirement_code,
                   req.title as requirement_title,
                   u.username as risk_owner_name
            FROM compliance_risks r
            LEFT JOIN compliance_requirements req ON r.requirement_id = req.id
            JOIN users u ON r.risk_owner_id = u.id
            WHERE 1=1
        """
        params = []
        if level:
            query += " AND r.inherent_risk_level = ?"
            params.append(level)
        if department_id:
            query += " AND r.department_id = ?"
            params.append(department_id)
        if status:
            query += " AND r.status = ?"
            params.append(status)
        query += " ORDER BY r.inherent_risk_score DESC, r.id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_risk(risk_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.*, 
                   req.requirement_code,
                   req.title as requirement_title,
                   u.username as risk_owner_name
            FROM compliance_risks r
            LEFT JOIN compliance_requirements req ON r.requirement_id = req.id
            JOIN users u ON r.risk_owner_id = u.id
            WHERE r.id = ?
        """, (risk_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_risk(dto: ComplianceRiskCreateDTO, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM compliance_risks")
        count = cursor.fetchone()[0] + 1
        risk_code = f"RISK-COMP-{year}-{count:03d}"

        score = dto.likelihood * dto.impact
        if score >= 15:
            level = "Critical"
        elif score >= 10:
            level = "High"
        elif score >= 5:
            level = "Medium"
        else:
            level = "Low"

        residual_score = None
        residual_level = None
        if dto.residual_likelihood and dto.residual_impact:
            residual_score = dto.residual_likelihood * dto.residual_impact
            if residual_score >= 15:
                residual_level = "Critical"
            elif residual_score >= 10:
                residual_level = "High"
            elif residual_score >= 5:
                residual_level = "Medium"
            else:
                residual_level = "Low"

        cursor.execute("""
            INSERT INTO compliance_risks (
                risk_code, requirement_id, risk_title, risk_description,
                likelihood, impact, inherent_risk_score, inherent_risk_level,
                risk_owner_id, department_id, existing_controls, proposed_mitigation,
                target_mitigation_date, residual_likelihood, residual_impact,
                residual_risk_score, residual_risk_level, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open')
        """, (
            risk_code, dto.requirement_id, dto.risk_title, dto.risk_description,
            dto.likelihood, dto.impact, score, level,
            dto.risk_owner_id, dto.department_id, dto.existing_controls, dto.proposed_mitigation,
            dto.target_mitigation_date, dto.residual_likelihood, dto.residual_impact,
            residual_score, residual_level
        ))
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return InstitutionalComplianceService.get_risk(new_id)

    @staticmethod
    def update_risk(risk_id: int, dto: ComplianceRiskUpdateDTO, user_id: int) -> Optional[Dict[str, Any]]:
        existing = InstitutionalComplianceService.get_risk(risk_id)
        if not existing:
            return None

        conn = get_db_connection()
        cursor = conn.cursor()
        data = dto.model_dump(exclude_unset=True)

        likelihood = data.get("likelihood", existing["likelihood"])
        impact = data.get("impact", existing["impact"])
        score = likelihood * impact
        if score >= 15:
            level = "Critical"
        elif score >= 10:
            level = "High"
        elif score >= 5:
            level = "Medium"
        else:
            level = "Low"

        data["inherent_risk_score"] = score
        data["inherent_risk_level"] = level

        res_like = data.get("residual_likelihood", existing.get("residual_likelihood"))
        res_imp = data.get("residual_impact", existing.get("residual_impact"))
        if res_like and res_imp:
            r_score = res_like * res_imp
            data["residual_risk_score"] = r_score
            if r_score >= 15:
                data["residual_risk_level"] = "Critical"
            elif r_score >= 10:
                data["residual_risk_level"] = "High"
            elif r_score >= 5:
                data["residual_risk_level"] = "Medium"
            else:
                data["residual_risk_level"] = "Low"

        if data.get("review_notes"):
            history = existing.get("review_history") or ""
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            new_note = f"[{timestamp} User {user_id}]: {data.pop('review_notes')}\n"
            data["review_history"] = (history + new_note).strip()

        fields = [f"{k} = ?" for k in data.keys()]
        values = list(data.values())
        fields.append("updated_at = CURRENT_TIMESTAMP")
        values.append(risk_id)

        query = f"UPDATE compliance_risks SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        return InstitutionalComplianceService.get_risk(risk_id)

    # =========================================================================
    # 7. Regulatory Deadlines & Renewal Monitoring
    # =========================================================================

    @staticmethod
    def list_deadlines(status: Optional[str] = None, upcoming_days: Optional[int] = None, department_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            SELECT d.*, 
                   req.requirement_code,
                   req.title as requirement_title,
                   u.username as responsible_owner_name
            FROM regulatory_deadlines d
            JOIN compliance_requirements req ON d.requirement_id = req.id
            JOIN users u ON d.responsible_owner_id = u.id
            WHERE 1=1
        """
        params = []
        if status:
            query += " AND d.status = ?"
            params.append(status)
        if department_id:
            query += " AND d.department_id = ?"
            params.append(department_id)
        if upcoming_days is not None:
            max_date = (date.today() + timedelta(days=upcoming_days)).isoformat()
            query += " AND d.due_date <= ? AND d.status != 'Renewed'"
            params.append(max_date)

        query += " ORDER BY d.due_date ASC, d.id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def create_deadline(dto: RegulatoryDeadlineCreateDTO, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM regulatory_deadlines")
        count = cursor.fetchone()[0] + 1
        deadline_code = f"DL-{year}-{count:04d}"

        linked_task_id = None
        # Dispatch in Prompt 38 Task Engine if requested
        if dto.create_task_record:
            cursor.execute("SELECT COUNT(*) FROM task_records")
            task_cnt = cursor.fetchone()[0] + 1
            task_num = f"TASK-COMP-{year}-{task_cnt:04d}"
            cursor.execute("""
                INSERT INTO task_records (
                    task_number, title, description, task_category_id, source_module, source_record_type,
                    source_reference, creator_user_id, assigned_user_id, assigned_department_id,
                    priority, status, scheduled_start_date, due_date
                ) VALUES (?, ?, ?, 11, 'Compliance', 'Regulatory_Deadline', ?, ?, ?, ?, 'High', 'Open', ?, ?)
            """, (
                task_num, f"Regulatory Deadline: {dto.title}", dto.description or f"Compliance renewal for deadline {deadline_code}",
                deadline_code, user_id, dto.responsible_owner_id, dto.department_id,
                date.today().isoformat(), dto.due_date
            ))
            linked_task_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO regulatory_deadlines (
                deadline_code, requirement_id, item_type, title, description,
                due_date, reminder_lead_days, responsible_owner_id, department_id,
                status, linked_task_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
        """, (
            deadline_code, dto.requirement_id, dto.item_type, dto.title, dto.description,
            dto.due_date, dto.reminder_lead_days or 30, dto.responsible_owner_id,
            dto.department_id, linked_task_id
        ))
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()
        dl_list = InstitutionalComplianceService.list_deadlines()
        return next((d for d in dl_list if d["id"] == new_id), None)

    @staticmethod
    def update_deadline(deadline_id: int, dto: RegulatoryDeadlineUpdateDTO, user_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        fields = []
        values = []
        for k, v in dto.model_dump(exclude_unset=True).items():
            if v is not None:
                fields.append(f"{k} = ?")
                values.append(v)
        if not fields:
            conn.close()
            dl_list = InstitutionalComplianceService.list_deadlines()
            return next((d for d in dl_list if d["id"] == deadline_id), None)

        fields.append("updated_at = CURRENT_TIMESTAMP")
        values.append(deadline_id)
        query = f"UPDATE regulatory_deadlines SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        dl_list = InstitutionalComplianceService.list_deadlines()
        return next((d for d in dl_list if d["id"] == deadline_id), None)

    # =========================================================================
    # 8. Calendar, Dashboard & Reports
    # =========================================================================

    @staticmethod
    def get_calendar(start_date: Optional[str] = None, end_date: Optional[str] = None, department_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        events = []

        # 1. Audits
        audit_query = """
            SELECT a.id, 'Audit' as event_type, a.audit_title as title, a.scheduled_start_date as date,
                   d.name as department_name, a.audit_status as status, a.audit_code as reference_code
            FROM compliance_audits a
            LEFT JOIN departments d ON a.department_id = d.id
            WHERE 1=1
        """
        audit_params = []
        if start_date:
            audit_query += " AND a.scheduled_start_date >= ?"
            audit_params.append(start_date)
        if end_date:
            audit_query += " AND a.scheduled_start_date <= ?"
            audit_params.append(end_date)
        if department_id:
            audit_query += " AND a.department_id = ?"
            audit_params.append(department_id)
        cursor.execute(audit_query, audit_params)
        events.extend([dict(r) for r in cursor.fetchall()])

        # 2. Deadlines
        dl_query = """
            SELECT d.id, 'Deadline' as event_type, d.title as title, d.due_date as date,
                   dept.name as department_name, d.status as status, d.deadline_code as reference_code
            FROM regulatory_deadlines d
            LEFT JOIN departments dept ON d.department_id = dept.id
            WHERE 1=1
        """
        dl_params = []
        if start_date:
            dl_query += " AND d.due_date >= ?"
            dl_params.append(start_date)
        if end_date:
            dl_query += " AND d.due_date <= ?"
            dl_params.append(end_date)
        if department_id:
            dl_query += " AND d.department_id = ?"
            dl_params.append(department_id)
        cursor.execute(dl_query, dl_params)
        events.extend([dict(r) for r in cursor.fetchall()])

        # 3. Requirement Reviews
        req_query = """
            SELECT r.id, 'Requirement_Review' as event_type, r.title as title, r.due_date as date,
                   d.name as department_name, r.current_status as status, r.requirement_code as reference_code
            FROM compliance_requirements r
            LEFT JOIN departments d ON r.responsible_department_id = d.id
            WHERE r.due_date IS NOT NULL
        """
        req_params = []
        if start_date:
            req_query += " AND r.due_date >= ?"
            req_params.append(start_date)
        if end_date:
            req_query += " AND r.due_date <= ?"
            req_params.append(end_date)
        if department_id:
            req_query += " AND r.responsible_department_id = ?"
            req_params.append(department_id)
        cursor.execute(req_query, req_params)
        events.extend([dict(r) for r in cursor.fetchall()])

        conn.close()
        events.sort(key=lambda x: x["date"] or "")
        return events

    @staticmethod
    def get_dashboard(department_id: Optional[int] = None) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        today_str = date.today().isoformat()
        thirty_days = (date.today() + timedelta(days=30)).isoformat()

        # Status counts
        dept_filter = "AND responsible_department_id = ?" if department_id else ""
        params = [department_id] if department_id else []

        cursor.execute(f"""
            SELECT 
                COUNT(*) as total_applicable,
                SUM(CASE WHEN current_status = 'Compliant' THEN 1 ELSE 0 END) as compliant,
                SUM(CASE WHEN current_status = 'Partially_Compliant' THEN 1 ELSE 0 END) as partially_compliant,
                SUM(CASE WHEN current_status = 'Non_Compliant' THEN 1 ELSE 0 END) as non_compliant,
                SUM(CASE WHEN current_status = 'In_Progress' THEN 1 ELSE 0 END) as in_progress,
                SUM(CASE WHEN current_status = 'Not_Assessed' THEN 1 ELSE 0 END) as not_assessed,
                SUM(CASE WHEN current_status = 'Evidence_Pending' THEN 1 ELSE 0 END) as evidence_pending
            FROM compliance_requirements
            WHERE applicability_status = 'Applicable' {dept_filter}
        """, params)
        c_row = cursor.fetchone()

        total = c_row[0] or 0
        compliant = c_row[1] or 0
        partially = c_row[2] or 0
        non_comp = c_row[3] or 0
        in_prog = c_row[4] or 0
        not_assessed = c_row[5] or 0
        ev_pending = c_row[6] or 0

        # Deadlines
        dl_filter = "AND department_id = ?" if department_id else ""
        cursor.execute(f"""
            SELECT 
                SUM(CASE WHEN due_date >= ? AND due_date <= ? AND status != 'Renewed' THEN 1 ELSE 0 END) as upcoming,
                SUM(CASE WHEN due_date < ? AND status != 'Renewed' THEN 1 ELSE 0 END) as overdue
            FROM regulatory_deadlines
            WHERE 1=1 {dl_filter}
        """, ([today_str, thirty_days, today_str] + params if department_id else [today_str, thirty_days, today_str]))
        dl_row = cursor.fetchone()
        upcoming_dl = dl_row[0] or 0
        overdue_dl = dl_row[1] or 0

        # High/Critical Risks
        r_filter = "AND department_id = ?" if department_id else ""
        cursor.execute(f"""
            SELECT COUNT(*) FROM compliance_risks 
            WHERE inherent_risk_level IN ('High', 'Critical') AND status != 'Closed' {r_filter}
        """, params)
        high_crit_risks = cursor.fetchone()[0] or 0

        # Open TQM NCs from Compliance
        cursor.execute("""
            SELECT COUNT(*) FROM tqm_nonconformities
            WHERE source_type = 'Compliance' AND status != 'Closed'
        """)
        open_ncs = cursor.fetchone()[0] or 0

        # Department breakdown
        cursor.execute("""
            SELECT d.id, d.name,
                   COUNT(r.id) as total_req,
                   SUM(CASE WHEN r.current_status = 'Compliant' THEN 1 ELSE 0 END) as comp,
                   SUM(CASE WHEN r.current_status = 'Non_Compliant' THEN 1 ELSE 0 END) as non_comp,
                   SUM(CASE WHEN r.current_status = 'In_Progress' THEN 1 ELSE 0 END) as in_prog
            FROM departments d
            LEFT JOIN compliance_requirements r ON d.id = r.responsible_department_id AND r.applicability_status = 'Applicable'
            GROUP BY d.id, d.name
            HAVING COUNT(r.id) > 0
            ORDER BY total_req DESC
        """)
        dept_rows = cursor.fetchall()
        dept_summary = []
        for dr in dept_rows:
            d_total = dr[2] or 0
            d_comp = dr[3] or 0
            d_pct = round((d_comp / d_total * 100), 1) if d_total > 0 else 0.0
            dept_summary.append({
                "department_id": dr[0],
                "department_name": dr[1],
                "total_requirements": d_total,
                "compliant": d_comp,
                "non_compliant": dr[4] or 0,
                "in_progress": dr[5] or 0,
                "compliance_percentage": d_pct
            })

        score_pct = round((compliant / total * 100), 1) if total > 0 else 0.0
        conn.close()

        return {
            "total_applicable_requirements": total,
            "compliant_requirements": compliant,
            "partially_compliant_requirements": partially,
            "non_compliant_requirements": non_comp,
            "in_progress_requirements": in_prog,
            "not_assessed_requirements": not_assessed,
            "evidence_pending_count": ev_pending,
            "upcoming_deadlines_count": upcoming_dl,
            "overdue_deadlines_count": overdue_dl,
            "high_critical_risks_count": high_crit_risks,
            "open_tqm_nonconformities_count": open_ncs,
            "department_summary": dept_summary,
            "compliance_score_percentage": score_pct,
            "reporting_date": today_str,
            "data_source": "Hostel Management System Institutional Compliance Engine M4.27"
        }
