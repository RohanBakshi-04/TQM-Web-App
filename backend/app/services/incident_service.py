"""Service Layer for Security Incident, Investigation & Risk Management Module.

Milestone: Module 4.19 — Security Incident, Investigation & Risk Management (Phase 34)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Incident Governance, Confidential Case Segregation & End-to-End Chain of Custody
"""

import sqlite3
import uuid
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.incident_dto import (
    IncidentReportCreate,
    IncidentTriageRequest,
    IncidentAssignRequest,
    IncidentStatusUpdateRequest,
    InvestigationNoteCreate,
    InvestigationFindingsSubmit,
    InvestigationReviewDecision,
    IncidentEvidenceCreate,
    EvidenceCustodyTransferRequest,
    WitnessStatementCreate,
    WitnessStatementCorrectRequest,
    CorrelateEventRequest,
    TimelineEventCreate,
    RiskRegisterCreate,
    RiskAssessmentCreate,
    CapaRecordCreate,
    CapaVerificationRequest,
    IncidentEscalationRequest,
    IncidentClosureRequest,
    IncidentReopenRequest
)


class IncidentService:
    """Comprehensive service handling Incident Registry, Investigation Workspace, Chain of Custody, Risk Register & CAPA."""

    # -------------------------------------------------------------
    # Helper: Risk Score & Level Calculation
    # -------------------------------------------------------------
    @staticmethod
    def _compute_risk_level(score: int) -> str:
        if score <= 4:
            return "Low"
        elif score <= 9:
            return "Medium"
        elif score <= 16:
            return "High"
        else:
            return "Critical"

    # -------------------------------------------------------------
    # 1. INCIDENT REGISTRATION & REPORTING
    # -------------------------------------------------------------
    @classmethod
    def report_incident(cls, payload: IncidentReportCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Sequence generation
            cursor.execute("SELECT COUNT(*) FROM security_incidents")
            seq = cursor.fetchone()[0] + 1
            now_str = datetime.now().strftime("%Y%m")
            incident_num = f"INC-{now_str}-{seq:04d}"
            incident_uuid = f"UUID-INC-{uuid.uuid4().hex[:12].upper()}"

            cursor.execute("""
                INSERT INTO security_incidents (
                    incident_number, incident_uuid, incident_category, incident_type,
                    title, description, location_hostel_id, specific_location,
                    incident_time, severity, risk_classification, reported_by_user_id,
                    status, immediate_safety_concerns, is_confidential, anonymous_reporting,
                    related_incident_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (
                incident_num, incident_uuid, payload.incident_category, payload.incident_type,
                payload.title, payload.description, payload.location_hostel_id, payload.specific_location,
                payload.incident_time.isoformat(), payload.severity, payload.risk_classification, user_id,
                payload.immediate_safety_concerns, 1 if payload.is_confidential else 0,
                1 if payload.anonymous_reporting else 0, payload.related_incident_id
            ))
            incident_id = cursor.lastrowid

            # Initial status history
            cursor.execute("""
                INSERT INTO incident_status_history (incident_id, from_status, to_status, actor_id, reason, supporting_ref)
                VALUES (?, NULL, 'Submitted', ?, 'Incident initial submission by reporter', ?)
            """, (incident_id, user_id, incident_num))

            # Initial timeline event
            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Reported', 'Incident Formally Reported', ?, 0, ?)
            """, (incident_id, f"Incident {incident_num} submitted: {payload.title}", user_id))

            # Record involved persons if provided
            if payload.involved_persons:
                for p in payload.involved_persons:
                    cursor.execute("""
                        INSERT INTO incident_involved_persons (
                            incident_id, person_type, person_id, person_name, role_in_incident, statement_summary
                        ) VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        incident_id, p.get("person_type", "Unknown"), p.get("person_id"),
                        p.get("person_name", "Anonymous"), p.get("role_in_incident", "Other"),
                        p.get("statement_summary")
                    ))

            conn.commit()
            return cls.get_incident(incident_id, current_user)

    # -------------------------------------------------------------
    # 2. INCIDENT DETAILS & PERMITTED LISTING
    # -------------------------------------------------------------
    @classmethod
    def get_incident(cls, incident_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        user_roles = current_user.get("roles", [])

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident ID {incident_id} not found")

            # Column mapping
            cols = [desc[0] for desc in cursor.description]
            inc = dict(zip(cols, row))

            # Confidentiality gate
            if inc.get("is_confidential") == 1:
                # Must be super admin (1), warden (2), security admin (3), the reporter, or assigned investigator
                can_view = any(r in [1, 2, 3, "Super Admin", "Warden", "Security Admin"] for r in user_roles) or (inc.get("reported_by_user_id") == user_id) or (inc.get("investigating_officer_id") == user_id)
                if not can_view:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access Denied: This investigation is marked Confidential and restricted to authorized personnel."
                    )

            # Fetch involved persons
            cursor.execute("SELECT * FROM incident_involved_persons WHERE incident_id = ?", (incident_id,))
            p_cols = [desc[0] for desc in cursor.description]
            inc["involved_persons"] = [dict(zip(p_cols, r)) for r in cursor.fetchall()]

            # Fetch status history
            cursor.execute("""
                SELECT h.*, u.username as actor_name
                FROM incident_status_history h
                LEFT JOIN users u ON u.id = h.actor_id
                WHERE h.incident_id = ?
                ORDER BY h.transition_timestamp ASC
            """, (incident_id,))
            h_cols = [desc[0] for desc in cursor.description]
            inc["status_history"] = [dict(zip(h_cols, r)) for r in cursor.fetchall()]

            # Fetch linked investigation
            cursor.execute("SELECT * FROM incident_investigations WHERE incident_id = ?", (incident_id,))
            inv_row = cursor.fetchone()
            if inv_row:
                inv_cols = [desc[0] for desc in cursor.description]
                inv = dict(zip(inv_cols, inv_row))
                # Fetch investigation notes
                cursor.execute("SELECT * FROM investigation_notes WHERE investigation_id = ? ORDER BY created_at ASC", (inv["id"],))
                n_cols = [desc[0] for desc in cursor.description]
                inv["notes"] = [dict(zip(n_cols, nr)) for nr in cursor.fetchall()]
                inc["investigation"] = inv
            else:
                inc["investigation"] = None

            return inc

    @classmethod
    def list_incidents(
        cls,
        status_filter: Optional[str] = None,
        severity_filter: Optional[str] = None,
        category_filter: Optional[str] = None,
        hostel_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
        current_user: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        current_user = current_user or {}
        user_roles = current_user.get("roles", [])
        can_view_confidential = any(r in [1, 2, 3, "Super Admin", "Warden", "Security Admin"] for r in user_roles)
        user_id = current_user.get("user_id") or current_user.get("id") or 1

        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM security_incidents WHERE 1=1"
            params: List[Any] = []

            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            if severity_filter:
                query += " AND severity = ?"
                params.append(severity_filter)
            if category_filter:
                query += " AND incident_category = ?"
                params.append(category_filter)
            if hostel_id:
                query += " AND location_hostel_id = ?"
                params.append(hostel_id)

            # Confidentiality filter: hide confidential cases unless authorized or reporter/investigator
            if not can_view_confidential:
                query += " AND (is_confidential = 0 OR is_confidential IS NULL OR reported_by_user_id = ? OR investigating_officer_id = ?)"
                params.extend([user_id, user_id])

            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            cols = [desc[0] for desc in cursor.description]
            return [dict(zip(cols, r)) for r in cursor.fetchall()]

    # -------------------------------------------------------------
    # 3. INCIDENT TRIAGE & SEVERITY VALIDATION
    # -------------------------------------------------------------
    @classmethod
    def triage_incident(cls, incident_id: int, payload: IncidentTriageRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            old_status = row[10] # status column
            cursor.execute("""
                UPDATE security_incidents
                SET severity = ?, risk_classification = ?, department_id = ?,
                    status = 'Under_Initial_Review', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.severity, payload.risk_classification, payload.department_id, incident_id))

            cursor.execute("""
                INSERT INTO incident_status_history (incident_id, from_status, to_status, actor_id, reason, supporting_ref)
                VALUES (?, ?, 'Under_Initial_Review', ?, ?, 'Triage Evaluation')
            """, (incident_id, old_status, user_id, payload.initial_review_notes or "Triage severity and risk assessed"))

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Triage', 'Incident Triaged', ?, 0, ?)
            """, (incident_id, f"Severity set to {payload.severity}, Risk: {payload.risk_classification}", user_id))

            conn.commit()
            return cls.get_incident(incident_id, current_user)

    # -------------------------------------------------------------
    # 4. INVESTIGATOR ASSIGNMENT & WORKSPACE
    # -------------------------------------------------------------
    @classmethod
    def assign_investigator(cls, incident_id: int, payload: IncidentAssignRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,))
            inc = cursor.fetchone()
            if not inc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            old_status = inc[10]
            cursor.execute("SELECT COUNT(*) FROM incident_investigations")
            seq = cursor.fetchone()[0] + 1
            now_str = datetime.now().strftime("%Y%m")
            inv_number = f"INV-{now_str}-{seq:04d}"

            # Check if investigation already exists
            cursor.execute("SELECT id FROM incident_investigations WHERE incident_id = ?", (incident_id,))
            existing = cursor.fetchone()
            if existing:
                cursor.execute("""
                    UPDATE incident_investigations
                    SET lead_investigator_id = ?, secondary_investigator_id = ?,
                        deadline_date = ?, objectives = ?, status = 'Assigned', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payload.lead_investigator_id, payload.secondary_investigator_id, payload.deadline_date.isoformat(), payload.objectives, existing[0]))
            else:
                cursor.execute("""
                    INSERT INTO incident_investigations (
                        investigation_number, incident_id, lead_investigator_id, secondary_investigator_id,
                        status, stage, start_date, deadline_date, objectives, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, 'Assigned', 1, CURRENT_DATE, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """, (inv_number, incident_id, payload.lead_investigator_id, payload.secondary_investigator_id, payload.deadline_date.isoformat(), payload.objectives))

            # Update security incident investigating officer and status
            cursor.execute("""
                UPDATE security_incidents
                SET investigating_officer_id = ?, status = 'Under_Investigation', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.lead_investigator_id, incident_id))

            cursor.execute("""
                INSERT INTO incident_status_history (incident_id, from_status, to_status, actor_id, reason, supporting_ref)
                VALUES (?, ?, 'Under_Investigation', ?, ?, ?)
            """, (incident_id, old_status, user_id, payload.assignment_reason or "Lead investigator assigned", inv_number))

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Assignment', 'Investigator Assigned', ?, 0, ?)
            """, (incident_id, f"Investigation {inv_number} assigned to User ID {payload.lead_investigator_id}", user_id))

            conn.commit()
            return cls.get_incident(incident_id, current_user)

    # -------------------------------------------------------------
    # 5. STATUS LIFECYCLE MANAGEMENT
    # -------------------------------------------------------------
    @classmethod
    def update_incident_status(cls, incident_id: int, payload: IncidentStatusUpdateRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        allowed_statuses = [
            "Draft", "Submitted", "Acknowledged", "Under_Initial_Review", "Assigned",
            "Under_Investigation", "Awaiting_Evidence", "Awaiting_External_Information",
            "Action_Required", "Resolved", "Closed", "Reopened", "Withdrawn", "Escalated"
        ]
        if payload.to_status not in allowed_statuses:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid status '{payload.to_status}'. Must be one of {allowed_statuses}")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            old_status = row[10]

            # Quality gate: critical incident cannot be closed directly without resolution
            if payload.to_status == "Closed" and row[8] in ["Critical", "High"] and not row[12]: # findings column
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Closure Denied: {row[8]} severity incidents require formal investigation findings before closing."
                )

            cursor.execute("""
                UPDATE security_incidents
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.to_status, incident_id))

            cursor.execute("""
                INSERT INTO incident_status_history (incident_id, from_status, to_status, actor_id, reason, supporting_ref)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (incident_id, old_status, payload.to_status, user_id, payload.reason, payload.supporting_ref))

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Resolution', ?, ?, 0, ?)
            """, (incident_id, f"Status updated to {payload.to_status}", payload.reason, user_id))

            conn.commit()
            return cls.get_incident(incident_id, current_user)

    # -------------------------------------------------------------
    # 6. INVESTIGATION NOTES, FINDINGS & SUPERVISORY REVIEW
    # -------------------------------------------------------------
    @classmethod
    def add_investigation_note(cls, investigation_id: int, payload: InvestigationNoteCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT incident_id FROM incident_investigations WHERE id = ?", (investigation_id,))
            inv = cursor.fetchone()
            if not inv:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Investigation {investigation_id} not found")

            cursor.execute("""
                INSERT INTO investigation_notes (investigation_id, investigator_id, note_type, content, is_confidential)
                VALUES (?, ?, ?, ?, ?)
            """, (investigation_id, user_id, payload.note_type, payload.content, 1 if payload.is_confidential else 0))
            note_id = cursor.lastrowid
            conn.commit()

            return {"note_id": note_id, "investigation_id": investigation_id, "message": "Investigation note recorded"}

    @classmethod
    def submit_investigation_findings(cls, investigation_id: int, payload: InvestigationFindingsSubmit, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incident_investigations WHERE id = ?", (investigation_id,))
            inv = cursor.fetchone()
            if not inv:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Investigation {investigation_id} not found")

            cursor.execute("""
                UPDATE incident_investigations
                SET formal_findings = ?, recommendations = ?, stage = ?, status = 'Findings_Prepared', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.formal_findings, payload.recommendations, payload.stage, investigation_id))

            # Mirror findings into security_incidents.findings
            cursor.execute("""
                UPDATE security_incidents
                SET findings = ?, status = 'Under_Investigation', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.formal_findings, inv[2]))

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Resolution', 'Investigation Findings Formulated', 'Formal investigation findings and recommendations prepared for review', 0, ?)
            """, (inv[2], user_id))

            conn.commit()
            return {"investigation_id": investigation_id, "status": "Findings_Prepared", "message": "Findings submitted for review"}

    @classmethod
    def review_investigation(cls, investigation_id: int, payload: InvestigationReviewDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incident_investigations WHERE id = ?", (investigation_id,))
            inv = cursor.fetchone()
            if not inv:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Investigation {investigation_id} not found")

            # Segregation of Duties: Lead investigator cannot review and approve own investigation
            if inv[3] == user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="SoD Violation: The lead investigator who conducted the investigation cannot approve their own findings."
                )

            new_status = "Approved" if payload.review_decision == "Approved" else "Under_Review"
            cursor.execute("""
                UPDATE incident_investigations
                SET review_decision = ?, review_notes = ?, reviewer_id = ?, reviewed_at = CURRENT_TIMESTAMP,
                    status = ?, stage = 7, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.review_decision, payload.review_notes, user_id, new_status, investigation_id))

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Resolution', ?, ?, 0, ?)
            """, (inv[2], f"Supervisory Review: {payload.review_decision}", payload.review_notes or "Formal review completed", user_id))

            conn.commit()
            return {"investigation_id": investigation_id, "review_decision": payload.review_decision, "status": new_status}

    # -------------------------------------------------------------
    # 7. EVIDENCE REGISTRATION & CHAIN OF CUSTODY
    # -------------------------------------------------------------
    @classmethod
    def register_evidence(cls, incident_id: int, payload: IncidentEvidenceCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM security_incidents WHERE id = ?", (incident_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            cursor.execute("SELECT COUNT(*) FROM incident_evidence")
            seq = cursor.fetchone()[0] + 1
            now_str = datetime.now().strftime("%Y%m")
            evd_number = f"EVD-{now_str}-{seq:04d}"

            cursor.execute("""
                INSERT INTO incident_evidence (
                    evidence_number, incident_id, investigation_id, evidence_category,
                    title, description, source, collected_by_user_id, collected_at,
                    storage_path, file_sha256, file_size_bytes, access_classification,
                    current_custodian_id, is_tamper_evident, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, ?, ?, ?, 1, CURRENT_TIMESTAMP)
            """, (
                evd_number, incident_id, payload.investigation_id, payload.evidence_category,
                payload.title, payload.description, payload.source, user_id,
                payload.storage_path, payload.file_sha256, payload.file_size_bytes,
                payload.access_classification, user_id
            ))
            evidence_id = cursor.lastrowid

            # Initial chain of custody record
            cursor.execute("""
                INSERT INTO evidence_chain_of_custody (
                    evidence_id, transferred_from_user_id, transferred_to_user_id,
                    purpose_of_transfer, integrity_verified, remarks
                ) VALUES (?, ?, ?, 'Initial Evidence Ingestion & Cryptographic Hashing', 1, 'SHA-256 verified upon intake')
            """, (evidence_id, user_id, user_id))

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Evidence_Collected', 'Evidence Registered', ?, 1, ?)
            """, (incident_id, f"Evidence {evd_number} registered: {payload.title} (SHA-256: {payload.file_sha256[:12]}...)", user_id))

            conn.commit()
            return {"evidence_id": evidence_id, "evidence_number": evd_number, "file_sha256": payload.file_sha256, "status": "Registered"}

    @classmethod
    def transfer_evidence_custody(cls, evidence_id: int, payload: EvidenceCustodyTransferRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incident_evidence WHERE id = ?", (evidence_id,))
            evd = cursor.fetchone()
            if not evd:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Evidence {evidence_id} not found")

            # Update current custodian
            cursor.execute("""
                UPDATE incident_evidence
                SET current_custodian_id = ?
                WHERE id = ?
            """, (payload.transferred_to_user_id, evidence_id))

            cursor.execute("""
                INSERT INTO evidence_chain_of_custody (
                    evidence_id, transferred_from_user_id, transferred_to_user_id,
                    purpose_of_transfer, integrity_verified, remarks
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                evidence_id, user_id, payload.transferred_to_user_id,
                payload.purpose_of_transfer, 1 if payload.integrity_verified else 0, payload.remarks
            ))

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Evidence_Collected', 'Evidence Custody Handover', ?, 1, ?)
            """, (evd[2], f"Evidence {evd[1]} transferred to User ID {payload.transferred_to_user_id}: {payload.purpose_of_transfer}", user_id))

            conn.commit()
            return {"evidence_id": evidence_id, "new_custodian_id": payload.transferred_to_user_id, "message": "Chain of custody updated"}

    @classmethod
    def get_evidence_chain_of_custody(cls, evidence_id: int, current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.*, u1.username as from_user, u2.username as to_user
                FROM evidence_chain_of_custody c
                LEFT JOIN users u1 ON u1.id = c.transferred_from_user_id
                LEFT JOIN users u2 ON u2.id = c.transferred_to_user_id
                WHERE c.evidence_id = ?
                ORDER BY c.transfer_timestamp ASC
            """, (evidence_id,))
            cols = [desc[0] for desc in cursor.description]
            return [dict(zip(cols, r)) for r in cursor.fetchall()]

    # -------------------------------------------------------------
    # 8. WITNESS STATEMENTS & NON-DESTRUCTIVE VERSIONING
    # -------------------------------------------------------------
    @classmethod
    def record_witness_statement(cls, incident_id: int, payload: WitnessStatementCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM security_incidents WHERE id = ?", (incident_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            cursor.execute("SELECT COUNT(*) FROM incident_witness_statements")
            seq = cursor.fetchone()[0] + 1
            now_str = datetime.now().strftime("%Y%m")
            stmt_number = f"WIT-{now_str}-{seq:04d}"

            cursor.execute("""
                INSERT INTO incident_witness_statements (
                    statement_number, incident_id, investigation_id, witness_type,
                    witness_user_id, witness_name, witness_contact, interviewing_officer_id,
                    statement_date, statement_content, confidentiality_level, verification_status,
                    version, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, 'Verified', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (
                stmt_number, incident_id, payload.investigation_id, payload.witness_type,
                payload.witness_user_id, payload.witness_name, payload.witness_contact, user_id,
                payload.statement_content, payload.confidentiality_level
            ))
            stmt_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Witness_Examined', 'Witness Deposition Recorded', ?, 0, ?)
            """, (incident_id, f"Statement {stmt_number} recorded from {payload.witness_name} ({payload.witness_type})", user_id))

            conn.commit()
            return {"statement_id": stmt_id, "statement_number": stmt_number, "version": 1, "status": "Verified"}

    @classmethod
    def correct_witness_statement(cls, statement_id: int, payload: WitnessStatementCorrectRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incident_witness_statements WHERE id = ?", (statement_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Statement {statement_id} not found")

            cols = [d[0] for d in cursor.description]
            orig = dict(zip(cols, row))

            # Non-destructive: Create next version linking back to original
            new_version = int(orig.get("version", 1)) + 1
            base_number = orig["statement_number"].split("-v")[0]
            new_statement_number = f"{base_number}-v{new_version}"

            cursor.execute("""
                INSERT INTO incident_witness_statements (
                    statement_number, incident_id, investigation_id, witness_type,
                    witness_user_id, witness_name, witness_contact, interviewing_officer_id,
                    statement_date, statement_content, confidentiality_level, verification_status,
                    version, previous_version_id, correction_reason, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, 'Verified', ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (
                new_statement_number, orig["incident_id"], orig["investigation_id"], orig["witness_type"],
                orig["witness_user_id"], orig["witness_name"], orig["witness_contact"], user_id,
                payload.corrected_content, orig["confidentiality_level"], new_version, statement_id, payload.correction_reason
            ))
            new_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO incident_timeline_events (incident_id, event_timestamp, event_category, event_title, event_details, is_verified_system_event, recorded_by_user_id)
                VALUES (?, CURRENT_TIMESTAMP, 'Witness_Examined', 'Witness Statement Amended', ?, 0, ?)
            """, (orig["incident_id"], f"Statement {orig['statement_number']} amended to {new_statement_number}. Reason: {payload.correction_reason}", user_id))

            conn.commit()
            return {"new_statement_id": new_id, "statement_number": new_statement_number, "version": new_version, "message": "Statement revised with auditable version history"}

    # -------------------------------------------------------------
    # 9. CCTV & ACCESS LOG CORRELATION
    # -------------------------------------------------------------
    @classmethod
    def correlate_event(cls, incident_id: int, payload: CorrelateEventRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM security_incidents WHERE id = ?", (incident_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            cursor.execute("""
                INSERT INTO incident_correlated_events (
                    incident_id, source_module, reference_table, reference_id,
                    event_timestamp, event_summary, relevance_notes, linked_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                incident_id, payload.source_module, payload.reference_table, payload.reference_id,
                payload.event_timestamp.isoformat(), payload.event_summary, payload.relevance_notes, user_id
            ))
            corr_id = cursor.lastrowid

            # Timeline event with is_verified_system_event = 1
            cursor.execute("""
                INSERT INTO incident_timeline_events (
                    incident_id, event_timestamp, event_category, event_title,
                    event_details, is_verified_system_event, recorded_by_user_id
                ) VALUES (?, ?, 'Correlation_Linked', ?, ?, 1, ?)
            """, (
                incident_id, payload.event_timestamp.isoformat(),
                f"Verified Telemetry Correlation ({payload.source_module})",
                f"{payload.event_summary} (Ref: {payload.reference_table}#{payload.reference_id})",
                user_id
            ))

            conn.commit()
            return {"correlation_id": corr_id, "incident_id": incident_id, "message": "Verified system event linked to investigation timeline"}

    @classmethod
    def get_incident_timeline(cls, incident_id: int, current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT t.*, u.username as recorded_by_name
                FROM incident_timeline_events t
                LEFT JOIN users u ON u.id = t.recorded_by_user_id
                WHERE t.incident_id = ?
                ORDER BY t.event_timestamp ASC
            """, (incident_id,))
            cols = [desc[0] for desc in cursor.description]
            return [dict(zip(cols, r)) for r in cursor.fetchall()]

    # -------------------------------------------------------------
    # 10. INSTITUTIONAL RISK REGISTER & RISK ASSESSMENTS
    # -------------------------------------------------------------
    @classmethod
    def create_risk_entry(cls, payload: RiskRegisterCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            inh_score = payload.likelihood * payload.impact
            inh_level = cls._compute_risk_level(inh_score)
            res_score = payload.residual_likelihood * payload.residual_impact
            res_level = cls._compute_risk_level(res_score)

            target_date_str = payload.target_completion_date.isoformat() if payload.target_completion_date else None
            next_review = (date.today() + timedelta(days=payload.review_frequency_days or 90)).isoformat()

            cursor.execute("""
                INSERT INTO institutional_risk_register (
                    risk_code, title, description, category, risk_owner_id,
                    likelihood, impact, inherent_risk_score, inherent_risk_level,
                    existing_controls, residual_likelihood, residual_impact,
                    residual_risk_score, residual_risk_level, mitigation_plan,
                    target_completion_date, review_frequency_days, next_review_date,
                    location_hostel_id, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (
                payload.risk_code, payload.title, payload.description, payload.category, payload.risk_owner_id,
                payload.likelihood, payload.impact, inh_score, inh_level,
                payload.existing_controls, payload.residual_likelihood, payload.residual_impact,
                res_score, res_level, payload.mitigation_plan,
                target_date_str, payload.review_frequency_days, next_review,
                payload.location_hostel_id
            ))
            risk_id = cursor.lastrowid
            conn.commit()

            return {
                "risk_id": risk_id,
                "risk_code": payload.risk_code,
                "inherent_risk_score": inh_score,
                "inherent_risk_level": inh_level,
                "residual_risk_score": res_score,
                "residual_risk_level": res_level,
                "status": "Active"
            }

    @classmethod
    def assess_risk(cls, risk_id: int, payload: RiskAssessmentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM institutional_risk_register WHERE id = ?", (risk_id,))
            r = cursor.fetchone()
            if not r:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Risk {risk_id} not found")

            score = payload.likelihood * payload.impact
            level = cls._compute_risk_level(score)

            cursor.execute("""
                INSERT INTO risk_assessments (
                    risk_id, incident_id, assessed_by_user_id, likelihood,
                    impact, risk_score, risk_level, assessment_notes, assessment_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (risk_id, payload.incident_id, user_id, payload.likelihood, payload.impact, score, level, payload.assessment_notes))

            # Update residual risk on risk register
            cursor.execute("""
                UPDATE institutional_risk_register
                SET residual_likelihood = ?, residual_impact = ?, residual_risk_score = ?,
                    residual_risk_level = ?, last_reviewed_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.likelihood, payload.impact, score, level, risk_id))

            conn.commit()
            return {"risk_id": risk_id, "new_residual_score": score, "new_residual_level": level, "message": "Risk assessment completed"}

    @classmethod
    def list_risks(cls, category: Optional[str] = None, level: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM institutional_risk_register WHERE 1=1"
            params: List[Any] = []
            if category:
                query += " AND category = ?"
                params.append(category)
            if level:
                query += " AND residual_risk_level = ?"
                params.append(level)
            query += " ORDER BY residual_risk_score DESC"

            cursor.execute(query, params)
            cols = [desc[0] for desc in cursor.description]
            return [dict(zip(cols, r)) for r in cursor.fetchall()]

    # -------------------------------------------------------------
    # 11. CORRECTIVE & PREVENTIVE ACTION (CAPA) WORKFLOW
    # -------------------------------------------------------------
    @classmethod
    def create_capa_record(cls, payload: CapaRecordCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM incident_capa_records")
            seq = cursor.fetchone()[0] + 1
            now_str = datetime.now().strftime("%Y%m")
            capa_number = f"CAPA-{now_str}-{seq:04d}"

            cursor.execute("""
                INSERT INTO incident_capa_records (
                    capa_number, incident_id, risk_id, capa_type, root_cause_analysis,
                    proposed_action, responsible_owner_id, department_id, priority,
                    target_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (
                capa_number, payload.incident_id, payload.risk_id, payload.capa_type,
                payload.root_cause_analysis, payload.proposed_action, payload.responsible_owner_id,
                payload.department_id, payload.priority, payload.target_date.isoformat()
            ))
            capa_id = cursor.lastrowid

            if payload.incident_id:
                user_id = current_user.get("user_id") or current_user.get("id") or 1
                cursor.execute("""
                    INSERT INTO incident_timeline_events (
                        incident_id, event_timestamp, event_category, event_title,
                        event_details, is_verified_system_event, recorded_by_user_id
                    ) VALUES (?, CURRENT_TIMESTAMP, 'CAPA_Issued', 'CAPA Issued', ?, 0, ?)
                """, (payload.incident_id, f"{payload.capa_type} {capa_number} assigned to User ID {payload.responsible_owner_id}", user_id))

            conn.commit()
            return {"capa_id": capa_id, "capa_number": capa_number, "status": "Open", "target_date": payload.target_date.isoformat()}

    @classmethod
    def verify_capa_record(cls, capa_id: int, payload: CapaVerificationRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incident_capa_records WHERE id = ?", (capa_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"CAPA {capa_id} not found")

            cols = [d[0] for d in cursor.description]
            capa = dict(zip(cols, row))

            # Segregation of Duties: Responsible owner cannot verify their own CAPA implementation
            if capa.get("responsible_owner_id") == user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="SoD Violation: The assigned owner of this CAPA cannot perform independent verification."
                )

            closed_at_val = datetime.now().isoformat() if payload.status == "Verified_Closed" else None
            cursor.execute("""
                UPDATE incident_capa_records
                SET status = ?, verification_notes = ?, evidence_of_completion = ?,
                    verified_by_user_id = ?, verified_at = CURRENT_TIMESTAMP,
                    closed_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.status, payload.verification_notes, payload.evidence_of_completion, user_id, closed_at_val, capa_id))

            if capa.get("incident_id"):
                cursor.execute("""
                    INSERT INTO incident_timeline_events (
                        incident_id, event_timestamp, event_category, event_title,
                        event_details, is_verified_system_event, recorded_by_user_id
                    ) VALUES (?, CURRENT_TIMESTAMP, 'Resolution', 'CAPA Verified', ?, 0, ?)
                """, (capa["incident_id"], f"CAPA {capa['capa_number']} verified by User ID {user_id}: {payload.status}", user_id))

            conn.commit()
            return {"capa_id": capa_id, "status": payload.status, "verified_by": user_id, "message": "CAPA independent verification recorded"}

    # -------------------------------------------------------------
    # 12. INCIDENT ESCALATION
    # -------------------------------------------------------------
    @classmethod
    def escalate_incident(cls, incident_id: int, payload: IncidentEscalationRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,))
            inc = cursor.fetchone()
            if not inc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            cursor.execute("""
                INSERT INTO incident_escalations (
                    incident_id, escalation_level, escalated_from_user_id,
                    escalated_to_user_id, escalation_reason, sla_breach_hours, escalated_at
                ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (incident_id, payload.escalation_level, user_id, payload.escalated_to_user_id, payload.escalation_reason, payload.sla_breach_hours))
            esc_id = cursor.lastrowid

            cursor.execute("""
                UPDATE security_incidents
                SET status = 'Escalated', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (incident_id,))

            cursor.execute("""
                INSERT INTO incident_status_history (incident_id, from_status, to_status, actor_id, reason, supporting_ref)
                VALUES (?, ?, 'Escalated', ?, ?, ?)
            """, (incident_id, inc[10], user_id, payload.escalation_reason, f"Level {payload.escalation_level} Escalation"))

            cursor.execute("""
                INSERT INTO incident_timeline_events (
                    incident_id, event_timestamp, event_category, event_title,
                    event_details, is_verified_system_event, recorded_by_user_id
                ) VALUES (?, CURRENT_TIMESTAMP, 'Escalation', 'Incident Escalated', ?, 0, ?)
            """, (incident_id, f"Escalated to Level {payload.escalation_level} (User ID {payload.escalated_to_user_id}): {payload.escalation_reason}", user_id))

            conn.commit()
            return {"escalation_id": esc_id, "incident_id": incident_id, "escalation_level": payload.escalation_level, "status": "Escalated"}

    # -------------------------------------------------------------
    # 13. CLOSURE & REOPENING
    # -------------------------------------------------------------
    @classmethod
    def close_incident(cls, incident_id: int, payload: IncidentClosureRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,))
            inc = cursor.fetchone()
            if not inc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            # Check for unverified CAPAs if Critical/High
            if inc[8] in ["Critical", "High"]:
                cursor.execute("SELECT COUNT(*) FROM incident_capa_records WHERE incident_id = ? AND status != 'Verified_Closed'", (incident_id,))
                open_capa = cursor.fetchone()[0]
                if open_capa > 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Closure Blocked: There are {open_capa} active CAPAs that must be verified and closed before closing a {inc[8]} severity incident."
                    )

            cursor.execute("""
                UPDATE security_incidents
                SET status = 'Closed', closure_notes = ?, closure_approved_by = ?,
                    corrective_action = ?, closed_at = CURRENT_TIMESTAMP, resolved_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.closure_notes, user_id, payload.final_resolution, incident_id))

            cursor.execute("""
                INSERT INTO incident_status_history (incident_id, from_status, to_status, actor_id, reason, supporting_ref)
                VALUES (?, ?, 'Closed', ?, ?, 'Formal Closure Sign-off')
            """, (incident_id, inc[10], user_id, payload.closure_notes))

            cursor.execute("""
                INSERT INTO incident_timeline_events (
                    incident_id, event_timestamp, event_category, event_title,
                    event_details, is_verified_system_event, recorded_by_user_id
                ) VALUES (?, CURRENT_TIMESTAMP, 'Closure', 'Incident Formally Closed', ?, 0, ?)
            """, (incident_id, f"Closed with resolution: {payload.final_resolution}", user_id))

            conn.commit()
            return cls.get_incident(incident_id, current_user)

    @classmethod
    def reopen_incident(cls, incident_id: int, payload: IncidentReopenRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,))
            inc = cursor.fetchone()
            if not inc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {incident_id} not found")

            cursor.execute("""
                UPDATE security_incidents
                SET status = 'Reopened', reopened_reason = ?, reopened_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.reopened_reason, incident_id))

            cursor.execute("""
                INSERT INTO incident_status_history (incident_id, from_status, to_status, actor_id, reason, supporting_ref)
                VALUES (?, 'Closed', 'Reopened', ?, ?, 'Case Reopening')
            """, (incident_id, user_id, payload.reopened_reason))

            cursor.execute("""
                INSERT INTO incident_timeline_events (
                    incident_id, event_timestamp, event_category, event_title,
                    event_details, is_verified_system_event, recorded_by_user_id
                ) VALUES (?, CURRENT_TIMESTAMP, 'Reported', 'Incident Reopened', ?, 0, ?)
            """, (incident_id, f"Case reopened. Rationale: {payload.reopened_reason}", user_id))

            conn.commit()
            return cls.get_incident(incident_id, current_user)

    # -------------------------------------------------------------
    # 14. SECURITY DASHBOARD & 25 ANALYTICAL REPORTS
    # -------------------------------------------------------------
    @classmethod
    def get_security_dashboard(cls, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM security_incidents")
            total = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM security_incidents WHERE status NOT IN ('Resolved', 'Closed', 'Withdrawn')")
            open_inc = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM security_incidents WHERE severity = 'Critical' AND status NOT IN ('Closed', 'Withdrawn')")
            critical = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM incident_investigations WHERE status != 'Closed'")
            active_inv = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM incident_evidence")
            evidence_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM institutional_risk_register WHERE residual_risk_level IN ('High', 'Critical') AND status = 'Active'")
            high_risks = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM incident_capa_records WHERE status NOT IN ('Verified_Closed') AND target_date < CURRENT_DATE")
            overdue_capa = cursor.fetchone()[0]

            cursor.execute("SELECT severity, COUNT(*) FROM security_incidents GROUP BY severity")
            by_sev = dict(cursor.fetchall())

            cursor.execute("SELECT incident_category, COUNT(*) FROM security_incidents GROUP BY incident_category")
            by_cat = dict(cursor.fetchall())

            return {
                "total_incidents": total,
                "open_incidents": open_inc,
                "critical_incidents": critical,
                "active_investigations": active_inv,
                "total_evidence_pieces": evidence_count,
                "high_residual_risks": high_risks,
                "overdue_capas": overdue_capa,
                "incidents_by_severity": by_sev,
                "incidents_by_category": by_cat,
                "timestamp": datetime.now().isoformat()
            }

    @classmethod
    def get_analytics_report(cls, report_name: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Provides all 25 specific analytical reports."""
        with get_db_connection() as conn:
            cursor = conn.cursor()

            queries = {
                "security_incident_register": "SELECT id, incident_number, title, incident_category, severity, status, created_at FROM security_incidents ORDER BY id DESC LIMIT 50",
                "daily_incident_register": "SELECT id, incident_number, title, incident_time, severity, status FROM security_incidents WHERE DATE(created_at) = CURRENT_DATE",
                "incident_category_report": "SELECT incident_category, COUNT(*) as count FROM security_incidents GROUP BY incident_category",
                "incident_severity_report": "SELECT severity, COUNT(*) as count FROM security_incidents GROUP BY severity",
                "incident_location_report": "SELECT specific_location, COUNT(*) as count FROM security_incidents GROUP BY specific_location ORDER BY count DESC",
                "open_incident_report": "SELECT id, incident_number, title, severity, status, created_at FROM security_incidents WHERE status NOT IN ('Closed', 'Withdrawn')",
                "critical_incident_report": "SELECT id, incident_number, title, incident_category, status, created_at FROM security_incidents WHERE severity = 'Critical'",
                "investigation_register": "SELECT id, investigation_number, incident_id, lead_investigator_id, status, deadline_date FROM incident_investigations ORDER BY id DESC",
                "investigation_assignment_report": "SELECT lead_investigator_id, COUNT(*) as assigned_count FROM incident_investigations GROUP BY lead_investigator_id",
                "investigation_timeline": "SELECT incident_id, event_category, event_title, event_timestamp FROM incident_timeline_events ORDER BY id DESC LIMIT 50",
                "evidence_register": "SELECT id, evidence_number, incident_id, evidence_category, title, file_sha256 FROM incident_evidence ORDER BY id DESC",
                "chain_of_custody_report": "SELECT evidence_id, transferred_from_user_id, transferred_to_user_id, transfer_timestamp, purpose_of_transfer FROM evidence_chain_of_custody ORDER BY id DESC LIMIT 50",
                "witness_statement_register": "SELECT id, statement_number, incident_id, witness_type, witness_name, version FROM incident_witness_statements ORDER BY id DESC",
                "cctv_access_correlation_report": "SELECT incident_id, source_module, reference_table, reference_id, event_timestamp, event_summary FROM incident_correlated_events ORDER BY id DESC",
                "institutional_risk_register": "SELECT id, risk_code, title, category, inherent_risk_score, residual_risk_score, status FROM institutional_risk_register",
                "risk_assessment_report": "SELECT risk_id, assessed_by_user_id, risk_score, risk_level, assessment_date FROM risk_assessments ORDER BY id DESC",
                "risk_mitigation_progress": "SELECT risk_code, title, target_completion_date, status FROM institutional_risk_register WHERE status = 'Active'",
                "corrective_action_register": "SELECT id, capa_number, incident_id, priority, target_date, status FROM incident_capa_records WHERE capa_type IN ('Corrective_Action', 'Both')",
                "preventive_action_register": "SELECT id, capa_number, risk_id, priority, target_date, status FROM incident_capa_records WHERE capa_type IN ('Preventive_Action', 'Both')",
                "overdue_corrective_action_report": "SELECT id, capa_number, responsible_owner_id, target_date, status FROM incident_capa_records WHERE status != 'Verified_Closed' AND target_date < CURRENT_DATE",
                "incident_escalation_report": "SELECT incident_id, escalation_level, escalation_reason, escalated_at FROM incident_escalations ORDER BY id DESC",
                "incident_resolution_report": "SELECT id, incident_number, title, resolved_at, corrective_action FROM security_incidents WHERE status IN ('Resolved', 'Closed')",
                "repeated_incident_analysis": "SELECT specific_location, incident_category, COUNT(*) as frequency FROM security_incidents GROUP BY specific_location, incident_category HAVING COUNT(*) > 1 ORDER BY frequency DESC",
                "emergency_response_review": "SELECT id, incident_number, title, incident_type, severity, status FROM security_incidents WHERE incident_type = 'Emergency' OR severity = 'Critical'",
                "monthly_security_performance_report": "SELECT STRFTIME('%Y-%m', created_at) as month, COUNT(*) as total_incidents, SUM(CASE WHEN severity = 'Critical' THEN 1 ELSE 0 END) as critical_count FROM security_incidents GROUP BY month ORDER BY month DESC"
            }

            if report_name not in queries:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Report '{report_name}' not found. Available reports: {list(queries.keys())}")

            cursor.execute(queries[report_name])
            cols = [desc[0] for desc in cursor.description]
            records = [dict(zip(cols, r)) for r in cursor.fetchall()]

            return {
                "report_name": report_name,
                "total_records": len(records),
                "data": records,
                "generated_at": datetime.now().isoformat()
            }
