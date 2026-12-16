"""Service Layer for TQM, Quality Assurance & Continuous Improvement Engine.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: Module 4.26 — TQM, Quality Assurance & Continuous Improvement (Phase 41)
Quality Goal: Q05 - Response Time Reduction & Comprehensive Quality Governance
"""

import hashlib
import json
import sqlite3
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status

from backend.app.models.tqm_dto import (
    QualityPolicyCreateDTO,
    QualityObjectiveCreateDTO,
    QualityAuditCreateDTO,
    AuditChecklistUpdateDTO,
    NonconformityCreateDTO,
    RootCauseAnalysisCreateDTO,
    CAPACreateDTO,
    CAPAVerificationDTO,
    ContinuousImprovementCreateDTO,
    PDCAUpdateDTO,
    SatisfactionSurveyCreateDTO,
    SatisfactionResponseSubmitDTO,
    TQMExecutiveDashboardDTO,
    Q05MetricResponseDTO
)
from backend.app.utils.logger import logger


class TQMQualityService:
    """Unified service orchestrating institutional quality, audits, CAPA, PDCA, and Q05 telemetry."""

    # =========================================================================
    # 1. QUALITY POLICIES & OBJECTIVES
    # =========================================================================

    @staticmethod
    def list_quality_policies(conn: sqlite3.Connection, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        sql = "SELECT * FROM tqm_quality_policies"
        params = []
        if status_filter:
            sql += " WHERE status = ?"
            params.append(status_filter)
        sql += " ORDER BY id DESC;"
        rows = cursor.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_quality_policy(conn: sqlite3.Connection, payload: QualityPolicyCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        try:
            cursor.execute("""
                INSERT INTO tqm_quality_policies (
                    policy_code, title, scope, department_id, policy_statement,
                    effective_date, review_cycle_months, version, approved_by_user_id, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.policy_code.upper().strip(), payload.title.strip(), payload.scope,
                payload.department_id, payload.policy_statement.strip(), payload.effective_date,
                payload.review_cycle_months, payload.version, user_id, user_id
            ))
            policy_id = cursor.lastrowid
            conn.commit()
            return {"id": policy_id, "policy_code": payload.policy_code, "status": "Active"}
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Policy code already exists or constraint failed: {e}")

    @staticmethod
    def list_quality_objectives(conn: sqlite3.Connection, policy_id: Optional[int] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        sql = "SELECT * FROM tqm_quality_objectives"
        params = []
        if policy_id:
            sql += " WHERE policy_id = ?"
            params.append(policy_id)
        sql += " ORDER BY id ASC;"
        rows = cursor.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_quality_objective(conn: sqlite3.Connection, payload: QualityObjectiveCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO tqm_quality_objectives (
                    objective_code, policy_id, title, target_metric, target_value,
                    unit_of_measure, department_id, process_owner_id, measurement_frequency
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.objective_code.upper().strip(), payload.policy_id, payload.title.strip(),
                payload.target_metric.strip(), payload.target_value, payload.unit_of_measure.strip(),
                payload.department_id, payload.process_owner_id, payload.measurement_frequency
            ))
            obj_id = cursor.lastrowid
            conn.commit()
            return {"id": obj_id, "objective_code": payload.objective_code, "status": "On_Track"}
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Objective code already exists or constraint failed: {e}")

    # =========================================================================
    # 2. QUALITY AUDITS & INSPECTION CHECKLISTS
    # =========================================================================

    @staticmethod
    def list_quality_audits(conn: sqlite3.Connection, audit_type: Optional[str] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        sql = "SELECT * FROM tqm_quality_audits WHERE 1=1"
        params = []
        if audit_type:
            sql += " AND audit_type = ?"
            params.append(audit_type)
        if status_filter:
            sql += " AND status = ?"
            params.append(status_filter)
        sql += " ORDER BY id DESC;"
        rows = cursor.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_quality_audit(conn: sqlite3.Connection, payload: QualityAuditCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        year_str = datetime.now().strftime("%Y")
        audit_num = f"AUD-{year_str}-{uuid.uuid4().hex[:6].upper()}"

        try:
            cursor.execute("""
                INSERT INTO tqm_quality_audits (
                    audit_number, audit_title, audit_type, scope_description, lead_auditor_id,
                    department_id, hostel_id, scheduled_date, status, approved_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled', ?);
            """, (
                audit_num, payload.audit_title.strip(), payload.audit_type, payload.scope_description.strip(),
                payload.lead_auditor_id, payload.department_id, payload.hostel_id, payload.scheduled_date, user_id
            ))
            audit_id = cursor.lastrowid

            for chk in payload.checklists:
                cursor.execute("""
                    INSERT INTO tqm_audit_checklists (
                        audit_id, item_number, standard_reference, checkpoint_description, compliance_status
                    ) VALUES (?, ?, ?, ?, 'Pending');
                """, (audit_id, chk.item_number, chk.standard_reference.strip(), chk.checkpoint_description.strip()))

            conn.commit()

            # Publish event via Prompt 39 Engine if available
            try:
                from backend.app.services.event_service import EventIntegrationEngine
                from backend.app.models.event_dto import EventEnvelopePublishDTO
                EventIntegrationEngine.publish_event(EventEnvelopePublishDTO(
                    event_code="TQM.AUDIT_SCHEDULED",
                    source_module="TQM_Quality",
                    payload={"audit_id": audit_id, "audit_number": audit_num, "audit_type": payload.audit_type},
                    idempotency_key=f"AUD-SCHED-{audit_num}"
                ), current_user)
            except Exception as e:
                logger.debug(f"Event dispatch optional: {e}")

            return {"id": audit_id, "audit_number": audit_num, "status": "Scheduled", "checklists_count": len(payload.checklists)}
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to create audit: {e}")

    @staticmethod
    def get_quality_audit(conn: sqlite3.Connection, audit_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tqm_quality_audits WHERE id = ?;", (audit_id,))
        audit_row = cursor.fetchone()
        if not audit_row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Audit with ID {audit_id} not found.")

        data = dict(audit_row)
        chks = cursor.execute("SELECT * FROM tqm_audit_checklists WHERE audit_id = ? ORDER BY item_number ASC;", (audit_id,)).fetchall()
        data["checklists"] = [dict(c) for c in chks]
        return data

    @staticmethod
    def update_audit_checklist(conn: sqlite3.Connection, checklist_id: int, payload: AuditChecklistUpdateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tqm_audit_checklists WHERE id = ?;", (checklist_id,))
        chk = cursor.fetchone()
        if not chk:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Checklist item not found.")

        cursor.execute("""
            UPDATE tqm_audit_checklists
            SET compliance_status = ?, auditor_notes = ?, evidence_url = ?
            WHERE id = ?;
        """, (payload.compliance_status, payload.auditor_notes or chk["auditor_notes"], payload.evidence_url or chk["evidence_url"], checklist_id))
        conn.commit()
        return {"id": checklist_id, "compliance_status": payload.compliance_status, "status": "Updated"}

    @staticmethod
    def complete_quality_audit(conn: sqlite3.Connection, audit_id: int, findings_summary: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tqm_quality_audits WHERE id = ?;", (audit_id,))
        audit = cursor.fetchone()
        if not audit:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")

        # Count non-compliant items as findings
        non_compliant_count = cursor.execute("""
            SELECT COUNT(*) FROM tqm_audit_checklists
            WHERE audit_id = ? AND compliance_status IN ('Non_Compliant', 'Observation');
        """, (audit_id,)).fetchone()[0]

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            UPDATE tqm_quality_audits
            SET status = 'Completed', completed_date = ?, findings_summary = ?, total_findings = ?
            WHERE id = ?;
        """, (now_str, findings_summary, non_compliant_count, audit_id))
        conn.commit()
        return {"id": audit_id, "status": "Completed", "total_findings": non_compliant_count}

    # =========================================================================
    # 3. NONCONFORMITIES & ROOT CAUSE ANALYSIS (RCA)
    # =========================================================================

    @staticmethod
    def list_nonconformities(conn: sqlite3.Connection, status_filter: Optional[str] = None, severity: Optional[str] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        sql = "SELECT * FROM tqm_nonconformities WHERE 1=1"
        params = []
        if status_filter:
            sql += " AND status = ?"
            params.append(status_filter)
        if severity:
            sql += " AND severity = ?"
            params.append(severity)
        sql += " ORDER BY id DESC;"
        rows = cursor.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_nonconformity(conn: sqlite3.Connection, payload: NonconformityCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        year_str = datetime.now().strftime("%Y")
        nc_num = f"NC-{year_str}-{uuid.uuid4().hex[:6].upper()}"

        try:
            cursor.execute("""
                INSERT INTO tqm_nonconformities (
                    nc_number, source_type, source_id, audit_id, department_id, hostel_id,
                    title, description, severity, responsible_owner_id, identified_date,
                    target_resolution_date, status, supporting_evidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?);
            """, (
                nc_num, payload.source_type, payload.source_id, payload.audit_id,
                payload.department_id, payload.hostel_id, payload.title.strip(),
                payload.description.strip(), payload.severity, payload.responsible_owner_id,
                payload.identified_date, payload.target_resolution_date, payload.supporting_evidence
            ))
            nc_id = cursor.lastrowid
            conn.commit()

            # Dispatch notification to responsible owner via Prompt 36 Engine
            try:
                from backend.app.services.notification_service import NotificationService
                from backend.app.models.notification_dto import UnifiedNotificationDispatch
                NotificationService.dispatch_notification(UnifiedNotificationDispatch(
                    event_code="TQM_NC_ASSIGNED",
                    recipient_user_ids=[payload.responsible_owner_id],
                    priority="High" if payload.severity in ("Critical", "Major") else "Normal",
                    channels=["in_app"],
                    context_data={"nc_number": nc_num, "title": payload.title, "severity": payload.severity}
                ), current_user)
            except Exception as e:
                logger.debug(f"Notification optional: {e}")

            return {"id": nc_id, "nc_number": nc_num, "status": "Open", "severity": payload.severity}
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to create nonconformity: {e}")

    @staticmethod
    def get_nonconformity(conn: sqlite3.Connection, nc_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tqm_nonconformities WHERE id = ?;", (nc_id,))
        nc = cursor.fetchone()
        if not nc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nonconformity not found.")
        data = dict(nc)
        rca = cursor.execute("SELECT * FROM tqm_root_cause_analyses WHERE nonconformity_id = ?;", (nc_id,)).fetchone()
        data["root_cause_analysis"] = dict(rca) if rca else None
        capas = cursor.execute("SELECT * FROM tqm_capa_records WHERE nonconformity_id = ?;", (nc_id,)).fetchall()
        data["capa_records"] = [dict(c) for c in capas]
        return data

    @staticmethod
    def record_root_cause_analysis(conn: sqlite3.Connection, payload: RootCauseAnalysisCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        user_id = current_user.get("user_id") or current_user.get("id") or 1

        cursor.execute("SELECT id FROM tqm_nonconformities WHERE id = ?;", (payload.nonconformity_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nonconformity not found.")

        five_whys_str = json.dumps(payload.five_whys or [])
        fishbone_str = json.dumps(payload.fishbone_factors or {})

        try:
            cursor.execute("""
                INSERT INTO tqm_root_cause_analyses (
                    nonconformity_id, rca_method, five_whys_json, fishbone_factors_json,
                    contributing_factors, root_cause_summary, supporting_evidence, analyst_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.nonconformity_id, payload.rca_method, five_whys_str, fishbone_str,
                payload.contributing_factors, payload.root_cause_summary.strip(),
                payload.supporting_evidence, user_id
            ))
            rca_id = cursor.lastrowid

            # Update NC status to Under_RCA
            cursor.execute("UPDATE tqm_nonconformities SET status = 'Under_RCA' WHERE id = ?;", (payload.nonconformity_id,))
            conn.commit()
            return {"id": rca_id, "nonconformity_id": payload.nonconformity_id, "status": "Under_RCA", "rca_method": payload.rca_method}
        except sqlite3.IntegrityError:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="RCA already recorded for this nonconformity.")

    # =========================================================================
    # 4. CORRECTIVE AND PREVENTIVE ACTIONS (CAPA)
    # =========================================================================

    @staticmethod
    def create_capa_record(conn: sqlite3.Connection, payload: CAPACreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        year_str = datetime.now().strftime("%Y")
        capa_num = f"CAPA-{year_str}-{uuid.uuid4().hex[:6].upper()}"

        cursor.execute("SELECT id, title, severity FROM tqm_nonconformities WHERE id = ?;", (payload.nonconformity_id,))
        nc = cursor.fetchone()
        if not nc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nonconformity not found.")

        # Seamless Prompt 38 Task Engine Integration
        task_id = None
        try:
            from backend.app.services.task_service import CentralizedTaskEngine
            from backend.app.models.task_dto import TaskCreateDTO
            task_res = CentralizedTaskEngine.create_task(TaskCreateDTO(
                title=f"CAPA Action: {capa_num} - {nc['title']}",
                description=payload.action_plan,
                category_code="maintenance",
                priority="Critical" if nc["severity"] == "Critical" else "High",
                source_module="TQM_CAPA",
                source_reference=capa_num,
                assigned_to_user_id=payload.responsible_owner_id,
                due_date=f"{payload.target_completion_date} 23:59:59"
            ), current_user)
            task_id = task_res.get("id")
        except Exception as e:
            logger.debug(f"Optional task integration: {e}")

        try:
            cursor.execute("""
                INSERT INTO tqm_capa_records (
                    capa_number, nonconformity_id, capa_type, action_plan, responsible_owner_id,
                    target_completion_date, linked_task_id, status, effectiveness_criteria
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'In_Progress', ?);
            """, (
                capa_num, payload.nonconformity_id, payload.capa_type, payload.action_plan.strip(),
                payload.responsible_owner_id, payload.target_completion_date, task_id, payload.effectiveness_criteria
            ))
            capa_id = cursor.lastrowid

            cursor.execute("UPDATE tqm_nonconformities SET status = 'CAPA_Plan' WHERE id = ?;", (payload.nonconformity_id,))
            conn.commit()
            return {"id": capa_id, "capa_number": capa_num, "status": "In_Progress", "linked_task_id": task_id}
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to create CAPA: {e}")

    @staticmethod
    def verify_capa_effectiveness(conn: sqlite3.Connection, capa_id: int, payload: CAPAVerificationDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        user_id = current_user.get("user_id") or current_user.get("id") or 1

        cursor.execute("SELECT id, nonconformity_id FROM tqm_capa_records WHERE id = ?;", (capa_id,))
        capa = cursor.fetchone()
        if not capa:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CAPA record not found.")

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        is_effective = payload.effectiveness_outcome == "Effective"
        new_status = "Closed" if is_effective else "Ineffective"

        cursor.execute("""
            UPDATE tqm_capa_records
            SET status = ?, effectiveness_outcome = ?, effectiveness_verified_by = ?,
                effectiveness_verified_at = ?, actual_completion_date = ?
            WHERE id = ?;
        """, (new_status, payload.effectiveness_outcome, user_id, now_str, now_str, capa_id))

        if is_effective:
            cursor.execute("UPDATE tqm_nonconformities SET status = 'Closed', resolved_date = ? WHERE id = ?;",
                           (now_str, capa["nonconformity_id"]))

        conn.commit()
        return {"id": capa_id, "status": new_status, "effectiveness_outcome": payload.effectiveness_outcome}

    @staticmethod
    def list_capa_records(conn: sqlite3.Connection, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        sql = "SELECT * FROM tqm_capa_records WHERE 1=1"
        params = []
        if status_filter:
            sql += " AND status = ?"
            params.append(status_filter)
        sql += " ORDER BY id DESC;"
        rows = cursor.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    # =========================================================================
    # 5. CONTINUOUS IMPROVEMENT & KAIZEN (PDCA)
    # =========================================================================

    @staticmethod
    def list_continuous_improvements(conn: sqlite3.Connection, pdca_stage: Optional[str] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        sql = "SELECT * FROM tqm_continuous_improvements WHERE 1=1"
        params = []
        if pdca_stage:
            sql += " AND pdca_stage = ?"
            params.append(pdca_stage)
        sql += " ORDER BY id DESC;"
        rows = cursor.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def submit_continuous_improvement(conn: sqlite3.Connection, payload: ContinuousImprovementCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        year_str = datetime.now().strftime("%Y")
        init_num = f"KZN-{year_str}-{uuid.uuid4().hex[:6].upper()}"

        try:
            cursor.execute("""
                INSERT INTO tqm_continuous_improvements (
                    initiative_number, title, category, proposer_user_id, department_id,
                    hostel_id, pdca_stage, problem_statement, proposed_solution,
                    implementation_plan, responsible_owner_id, baseline_metrics, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'Plan', ?, ?, ?, ?, ?, 'Submitted');
            """, (
                init_num, payload.title.strip(), payload.category, user_id,
                payload.department_id, payload.hostel_id, payload.problem_statement.strip(),
                payload.proposed_solution.strip(), payload.implementation_plan,
                payload.responsible_owner_id, payload.baseline_metrics
            ))
            init_id = cursor.lastrowid
            conn.commit()
            return {"id": init_id, "initiative_number": init_num, "pdca_stage": "Plan", "status": "Submitted"}
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to submit improvement: {e}")

    @staticmethod
    def update_pdca_stage(conn: sqlite3.Connection, initiative_id: int, payload: PDCAUpdateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tqm_continuous_improvements WHERE id = ?;", (initiative_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Initiative not found.")

        status_map = {
            "Plan": "Submitted",
            "Do": "In_Progress",
            "Check": "Evaluated",
            "Act": "In_Progress",
            "Standardized": "Completed",
            "Rejected": "Rejected"
        }
        new_status = status_map.get(payload.pdca_stage, "In_Progress")

        cursor.execute("""
            UPDATE tqm_continuous_improvements
            SET pdca_stage = ?, measured_outcome = ?, before_after_comparison = ?,
                supporting_evidence = ?, status = ?
            WHERE id = ?;
        """, (
            payload.pdca_stage, payload.measured_outcome or row["measured_outcome"],
            payload.before_after_comparison or row["before_after_comparison"],
            payload.supporting_evidence or row["supporting_evidence"], new_status, initiative_id
        ))
        conn.commit()
        return {"id": initiative_id, "pdca_stage": payload.pdca_stage, "status": new_status}

    # =========================================================================
    # 6. STAKEHOLDER SATISFACTION SURVEYS & FEEDBACK
    # =========================================================================

    @staticmethod
    def list_satisfaction_surveys(conn: sqlite3.Connection, target_audience: Optional[str] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        sql = "SELECT * FROM tqm_satisfaction_surveys WHERE 1=1"
        params = []
        if target_audience:
            sql += " AND target_audience = ?"
            params.append(target_audience)
        sql += " ORDER BY id DESC;"
        rows = cursor.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_satisfaction_survey(conn: sqlite3.Connection, payload: SatisfactionSurveyCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO tqm_satisfaction_surveys (
                    survey_code, title, target_audience, service_category, start_date, end_date,
                    is_anonymous, status, questions_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?);
            """, (
                payload.survey_code.upper().strip(), payload.title.strip(), payload.target_audience,
                payload.service_category, payload.start_date, payload.end_date,
                1 if payload.is_anonymous else 0, json.dumps(payload.questions)
            ))
            s_id = cursor.lastrowid
            conn.commit()
            return {"id": s_id, "survey_code": payload.survey_code, "status": "Active"}
        except sqlite3.IntegrityError:
            conn.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Survey code already exists.")

    @staticmethod
    def submit_satisfaction_response(conn: sqlite3.Connection, payload: SatisfactionResponseSubmitDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cursor = conn.cursor()
        user_id = current_user.get("user_id") or current_user.get("id") or 1

        cursor.execute("SELECT id, is_anonymous, total_responses, average_score FROM tqm_satisfaction_surveys WHERE id = ?;", (payload.survey_id,))
        survey = cursor.fetchone()
        if not survey:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Survey not found.")

        # True anonymity: Cryptographic salt hash ensures no double submissions without ever exposing identity
        salt = "TQM_SATISFACTION_ANON_SALT_2026"
        resp_hash = hashlib.sha256(f"{salt}-{payload.survey_id}-{user_id}".encode()).hexdigest()

        # Check duplicate submission
        existing = cursor.execute("SELECT id FROM tqm_satisfaction_responses WHERE survey_id = ? AND respondent_hash = ?;",
                                  (payload.survey_id, resp_hash)).fetchone()
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You have already submitted a response for this survey.")

        # Identity decoupling
        stored_user_id = None if survey["is_anonymous"] else user_id

        # Low score auto-grievance integration
        grievance_id = None
        if payload.create_grievance_if_low and payload.overall_rating < 2.5:
            try:
                cmp_code = f"CMP-TQM-{uuid.uuid4().hex[:6].upper()}"
                cursor.execute("""
                    INSERT INTO complaints (
                        complaint_id, student_id, title, description, category, severity, status
                    ) VALUES (?, ?, ?, ?, 'Mess', 'High', 'Submitted');
                """, (
                    cmp_code,
                    user_id if not survey["is_anonymous"] else 1,
                    f"TQM Survey Grievance: Low Satisfaction ({payload.overall_rating}/5.0)",
                    payload.feedback_text or "Automated quality grievance from low survey satisfaction score."
                ))
                grievance_id = cursor.lastrowid
            except Exception as e:
                logger.warning(f"Failed to auto-create grievance for survey: {e}")

        cursor.execute("""
            INSERT INTO tqm_satisfaction_responses (
                survey_id, respondent_hash, respondent_user_id, answers_json,
                overall_rating, feedback_text, linked_grievance_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (
            payload.survey_id, resp_hash, stored_user_id, json.dumps(payload.answers),
            payload.overall_rating, payload.feedback_text, grievance_id
        ))

        # Recalculate survey stats
        new_count = survey["total_responses"] + 1
        new_avg = round(((survey["average_score"] * survey["total_responses"]) + payload.overall_rating) / new_count, 2)

        cursor.execute("""
            UPDATE tqm_satisfaction_surveys
            SET total_responses = ?, average_score = ?
            WHERE id = ?;
        """, (new_count, new_avg, payload.survey_id))

        conn.commit()
        return {
            "status": "Response_Recorded",
            "is_anonymous": bool(survey["is_anonymous"]),
            "linked_grievance_id": grievance_id
        }

    # =========================================================================
    # 7. Q05 RESPONSE-TIME METRICS & EXECUTIVE DASHBOARD
    # =========================================================================

    @staticmethod
    def list_q05_metrics(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        rows = cursor.execute("SELECT * FROM tqm_q05_response_time_metrics ORDER BY id ASC;").fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def update_q05_measurement(conn: sqlite3.Connection, metric_key: str, actual_ms: float, supporting_evidence: str) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tqm_q05_response_time_metrics WHERE metric_key = ?;", (metric_key,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Metric key '{metric_key}' not found.")

        target = row["target_value_ms"]
        variance_pct = round(((actual_ms - target) / target) * 100, 2) if target > 0 else 0.0

        cursor.execute("""
            UPDATE tqm_q05_response_time_metrics
            SET actual_measured_ms = ?, variance_pct = ?, supporting_evidence = ?, last_measured_at = CURRENT_TIMESTAMP
            WHERE metric_key = ?;
        """, (actual_ms, variance_pct, supporting_evidence, metric_key))
        conn.commit()
        return {"metric_key": metric_key, "actual_measured_ms": actual_ms, "variance_pct": variance_pct, "status": "Updated"}

    @staticmethod
    def get_tqm_executive_dashboard(conn: sqlite3.Connection) -> Dict[str, Any]:
        cursor = conn.cursor()

        # Audit stats
        total_audits = cursor.execute("SELECT COUNT(*) FROM tqm_quality_audits;").fetchone()[0]
        completed_audits = cursor.execute("SELECT COUNT(*) FROM tqm_quality_audits WHERE status IN ('Completed', 'Approved');").fetchone()[0]
        audit_rate = round((completed_audits / total_audits) * 100, 2) if total_audits > 0 else 100.0

        # Audits by status
        audit_status_rows = cursor.execute("SELECT status, COUNT(*) FROM tqm_quality_audits GROUP BY status;").fetchall()
        audits_by_status = {r[0]: r[1] for r in audit_status_rows}

        # Nonconformity stats
        open_ncs = cursor.execute("SELECT COUNT(*) FROM tqm_nonconformities WHERE status NOT IN ('Verified', 'Closed');").fetchone()[0]
        nc_sev_rows = cursor.execute("SELECT severity, COUNT(*) FROM tqm_nonconformities WHERE status NOT IN ('Verified', 'Closed') GROUP BY severity;").fetchall()
        nc_by_severity = {r[0]: r[1] for r in nc_sev_rows}

        # Overdue CAPAs
        today_str = datetime.now().strftime("%Y-%m-%d")
        overdue_capas = cursor.execute("""
            SELECT COUNT(*) FROM tqm_capa_records
            WHERE status NOT IN ('Closed', 'Effective') AND target_completion_date < ?;
        """, (today_str,)).fetchone()[0]

        # Satisfaction averages
        stud_sat = cursor.execute("SELECT AVG(average_score) FROM tqm_satisfaction_surveys WHERE target_audience = 'Student';").fetchone()[0] or 4.5
        emp_sat = cursor.execute("SELECT AVG(average_score) FROM tqm_satisfaction_surveys WHERE target_audience = 'Employee';").fetchone()[0] or 4.5

        # Continuous improvements
        total_kzn = cursor.execute("SELECT COUNT(*) FROM tqm_continuous_improvements;").fetchone()[0]
        std_kzn = cursor.execute("SELECT COUNT(*) FROM tqm_continuous_improvements WHERE pdca_stage = 'Standardized';").fetchone()[0]

        # Q05 metrics summary
        q05_rows = cursor.execute("SELECT * FROM tqm_q05_response_time_metrics ORDER BY id ASC;").fetchall()
        q05_list = [dict(r) for r in q05_rows]

        # Calculate Overall Institutional Quality Score (out of 100)
        overall_score = round(min(100.0, max(0.0, (
            (audit_rate * 0.25) +
            (max(0, 100 - (open_ncs * 5)) * 0.25) +
            ((stud_sat / 5.0 * 100) * 0.25) +
            ((emp_sat / 5.0 * 100) * 0.25)
        ))), 2)

        return {
            "overall_quality_score": overall_score,
            "audit_completion_rate": audit_rate,
            "open_nonconformities_count": open_ncs,
            "overdue_capa_count": overdue_capas,
            "average_student_satisfaction": round(float(stud_sat), 2),
            "average_employee_satisfaction": round(float(emp_sat), 2),
            "total_continuous_improvements": total_kzn,
            "standardized_kaizens": std_kzn,
            "q05_metrics_summary": q05_list,
            "nc_by_severity": nc_by_severity,
            "audits_by_status": audits_by_status
        }
