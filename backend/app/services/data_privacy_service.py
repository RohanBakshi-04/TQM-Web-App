"""Data Privacy, Consent, Retention & Personal Data Management Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q46 - Zero-Defect Privacy Governance, Consent Tracking & Personal Data Management
Phase: Phase 48 / 60 - Module 4.33
"""

import os
import re
import json
import time
import uuid
import hashlib
import sqlite3
import logging
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any, Tuple
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.data_privacy_dto import (
    DataInventoryCreateDTO,
    ProcessingPurposeCreateDTO,
    ConsentCreateDTO,
    ConsentWithdrawDTO,
    PrivacyNoticeCreateDTO,
    PrivacyRequestCreateDTO,
    PrivacyRequestReviewDTO,
    PrivacyRequestFulfillDTO,
    DataCorrectionCreateDTO,
    DataCorrectionReviewDTO,
    PrivacyIncidentCreateDTO,
    PrivacyIncidentUpdateDTO,
    ExportAuthorizationRequestDTO,
    ExportAuthorizationReviewDTO
)
from backend.app.services.audit_governance_service import EnterpriseAuditService, AuditEventCreateDTO

logger = logging.getLogger("hms_data_privacy")


class DataPrivacyService:
    """Centralized service orchestrating privacy inventory, consent, DSR workflows, and governance."""

    # =========================================================================
    # 1. PERSONAL DATA INVENTORY & PURPOSES
    # =========================================================================

    @staticmethod
    def list_inventory() -> List[Dict[str, Any]]:
        """Retrieve all registered personal data categories and governance parameters."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            rows = cur.execute("""
                SELECT id, category_code, category_name, data_owner, responsible_department,
                       purpose_of_collection, data_source, authorized_roles_json,
                       classification_tier, retention_policy_code, sharing_restrictions,
                       processing_basis, is_sensitive, minimization_guideline, created_at
                FROM privacy_data_inventory
                ORDER BY id ASC;
            """).fetchall()

            res = []
            for r in rows:
                try:
                    roles = json.loads(r[7])
                except Exception:
                    roles = []
                res.append({
                    "id": r[0],
                    "category_code": r[1],
                    "category_name": r[2],
                    "data_owner": r[3],
                    "responsible_department": r[4],
                    "purpose_of_collection": r[5],
                    "data_source": r[6],
                    "authorized_roles": roles,
                    "classification_tier": r[8],
                    "retention_policy_code": r[9],
                    "sharing_restrictions": r[10],
                    "processing_basis": r[11],
                    "is_sensitive": bool(r[12]),
                    "minimization_guideline": r[13],
                    "created_at": r[14]
                })
            return res
        finally:
            conn.close()

    @staticmethod
    def create_inventory_item(dto: DataInventoryCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        """Register a new personal data category in the institutional inventory."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            roles_json = json.dumps(dto.authorized_roles)
            cur.execute("""
                INSERT INTO privacy_data_inventory (
                    category_code, category_name, data_owner, responsible_department,
                    purpose_of_collection, data_source, authorized_roles_json,
                    classification_tier, retention_policy_code, sharing_restrictions,
                    processing_basis, is_sensitive, minimization_guideline
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                dto.category_code.upper().strip(),
                dto.category_name.strip(),
                dto.data_owner.strip(),
                dto.responsible_department.strip(),
                dto.purpose_of_collection.strip(),
                dto.data_source.strip(),
                roles_json,
                dto.classification_tier,
                dto.retention_policy_code.strip(),
                dto.sharing_restrictions.strip(),
                dto.processing_basis,
                1 if dto.is_sensitive else 0,
                dto.minimization_guideline
            ))
            item_id = cur.lastrowid
            conn.commit()

            # Audit log
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="PRIVACY_INVENTORY_CREATED",
                module="DATA_PRIVACY",
                action="CREATE",
                actor_user_id=creator_user_id,
                affected_entity_type="privacy_data_inventory",
                affected_entity_id=str(item_id),
                record_reference=dto.category_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"category_name": dto.category_name, "tier": dto.classification_tier})
            ))

            return {"id": item_id, "category_code": dto.category_code, "status": "REGISTERED"}
        except sqlite3.IntegrityError:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Data category '{dto.category_code}' already exists.")
        finally:
            conn.close()

    @staticmethod
    def list_purposes() -> List[Dict[str, Any]]:
        """Retrieve all active processing purposes."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            rows = cur.execute("""
                SELECT id, purpose_code, purpose_name, target_category, responsible_module,
                       is_required, data_source, applicable_policy_ref, authorized_roles_json, is_active, created_at
                FROM privacy_processing_purposes
                ORDER BY id ASC;
            """).fetchall()

            res = []
            for r in rows:
                try:
                    roles = json.loads(r[8])
                except Exception:
                    roles = []
                res.append({
                    "id": r[0],
                    "purpose_code": r[1],
                    "purpose_name": r[2],
                    "target_category": r[3],
                    "responsible_module": r[4],
                    "is_required": bool(r[5]),
                    "data_source": r[6],
                    "applicable_policy_ref": r[7],
                    "authorized_roles": roles,
                    "is_active": bool(r[9]),
                    "created_at": r[10]
                })
            return res
        finally:
            conn.close()

    @staticmethod
    def create_purpose(dto: ProcessingPurposeCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        """Register a new processing purpose."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            roles_json = json.dumps(dto.authorized_roles)
            cur.execute("""
                INSERT INTO privacy_processing_purposes (
                    purpose_code, purpose_name, target_category, responsible_module,
                    is_required, data_source, applicable_policy_ref, authorized_roles_json, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                dto.purpose_code.strip(),
                dto.purpose_name.strip(),
                dto.target_category.strip(),
                dto.responsible_module.strip(),
                1 if dto.is_required else 0,
                dto.data_source.strip(),
                dto.applicable_policy_ref,
                roles_json
            ))
            pid = cur.lastrowid
            conn.commit()
            return {"id": pid, "purpose_code": dto.purpose_code, "status": "REGISTERED"}
        except sqlite3.IntegrityError:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Purpose '{dto.purpose_code}' already exists.")
        finally:
            conn.close()

    # =========================================================================
    # 2. CONSENT MANAGEMENT
    # =========================================================================

    @staticmethod
    def list_consents(user_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve consents with optional user and status filters."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            query = """
                SELECT id, consent_code, user_id, subject_name, subject_type,
                       consent_category, purpose_code, notice_version, status,
                       granted_at, withdrawn_at, withdrawal_reason, consent_source,
                       evidence_text, guardian_user_id, created_at, updated_at
                FROM privacy_consents
                WHERE 1=1
            """
            params = []
            if user_id is not None:
                query += " AND user_id = ?"
                params.append(user_id)
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            query += " ORDER BY id DESC;"

            rows = cur.execute(query, params).fetchall()
            return [
                {
                    "id": r[0],
                    "consent_code": r[1],
                    "user_id": r[2],
                    "subject_name": r[3],
                    "subject_type": r[4],
                    "consent_category": r[5],
                    "purpose_code": r[6],
                    "notice_version": r[7],
                    "status": r[8],
                    "granted_at": r[9],
                    "withdrawn_at": r[10],
                    "withdrawal_reason": r[11],
                    "consent_source": r[12],
                    "evidence_text": r[13],
                    "guardian_user_id": r[14],
                    "created_at": r[15],
                    "updated_at": r[16]
                }
                for r in rows
            ]
        finally:
            conn.close()

    @staticmethod
    def create_consent(dto: ConsentCreateDTO, user_id: int) -> Dict[str, Any]:
        """Record an explicit personal data processing consent."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            # Generate consent code
            consent_code = f"CNS-{datetime.utcnow().year}-{user_id}-{uuid.uuid4().hex[:6].upper()}"

            cur.execute("""
                INSERT INTO privacy_consents (
                    consent_code, user_id, subject_name, subject_type, consent_category,
                    purpose_code, notice_version, status, consent_source, evidence_text, guardian_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?);
            """, (
                consent_code,
                user_id,
                dto.subject_name.strip(),
                dto.subject_type,
                dto.consent_category,
                dto.purpose_code.strip(),
                dto.notice_version.strip(),
                dto.consent_source,
                dto.evidence_text,
                dto.guardian_user_id
            ))
            consent_id = cur.lastrowid

            # Record in consent history
            cur.execute("""
                INSERT INTO privacy_consent_history (
                    consent_id, action_type, performed_by_user_id, previous_status, new_status, notes
                ) VALUES (?, 'GRANTED', ?, NULL, 'ACTIVE', ?);
            """, (consent_id, user_id, f"Granted consent for {dto.consent_category}"))

            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="CONSENT_GRANTED",
                module="DATA_PRIVACY",
                action="CREATE",
                actor_user_id=user_id,
                affected_entity_type="privacy_consents",
                affected_entity_id=str(consent_id),
                record_reference=consent_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"category": dto.consent_category, "source": dto.consent_source})
            ))

            return {
                "id": consent_id,
                "consent_code": consent_code,
                "status": "ACTIVE",
                "consent_category": dto.consent_category,
                "message": "Consent recorded successfully."
            }
        finally:
            conn.close()

    @staticmethod
    def withdraw_consent(consent_code: str, user_id: int, reason: str, is_admin: bool = False) -> Dict[str, Any]:
        """Process an authorized withdrawal of an active processing consent."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT id, user_id, status, consent_category FROM privacy_consents WHERE consent_code = ?;", (consent_code,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Consent record '{consent_code}' not found.")

            c_id, owner_id, curr_status, category = row
            if not is_admin and owner_id != user_id:
                raise HTTPException(status_code=403, detail="Forbidden. You may only withdraw your own consent.")

            if curr_status == "WITHDRAWN":
                return {"consent_code": consent_code, "status": "WITHDRAWN", "message": "Consent was already withdrawn."}

            now_ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("""
                UPDATE privacy_consents
                SET status = 'WITHDRAWN', withdrawn_at = ?, withdrawal_reason = ?, updated_at = ?
                WHERE id = ?;
            """, (now_ts, reason.strip(), now_ts, c_id))

            # History entry
            cur.execute("""
                INSERT INTO privacy_consent_history (
                    consent_id, action_type, performed_by_user_id, previous_status, new_status, notes
                ) VALUES (?, 'WITHDRAWN', ?, ?, 'WITHDRAWN', ?);
            """, (c_id, user_id, curr_status, reason.strip()))

            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="CONSENT_WITHDRAWN",
                module="DATA_PRIVACY",
                action="UPDATE",
                actor_user_id=user_id,
                affected_entity_type="privacy_consents",
                affected_entity_id=str(c_id),
                record_reference=consent_code,
                outcome="SUCCESS",
                reason=reason,
                metadata_json=json.dumps({"category": category})
            ))

            return {
                "consent_code": consent_code,
                "status": "WITHDRAWN",
                "withdrawn_at": now_ts,
                "message": f"Consent for {category} withdrawn successfully."
            }
        finally:
            conn.close()

    @staticmethod
    def get_consent_history(consent_id: int) -> List[Dict[str, Any]]:
        """Retrieve full lifecycle audit log for a given consent record."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            rows = cur.execute("""
                SELECT id, action_type, performed_by_user_id, previous_status, new_status, notes, timestamp
                FROM privacy_consent_history
                WHERE consent_id = ?
                ORDER BY id ASC;
            """, (consent_id,)).fetchall()
            return [
                {
                    "id": r[0],
                    "action_type": r[1],
                    "performed_by_user_id": r[2],
                    "previous_status": r[3],
                    "new_status": r[4],
                    "notes": r[5],
                    "timestamp": r[6]
                }
                for r in rows
            ]
        finally:
            conn.close()

    # =========================================================================
    # 3. PRIVACY NOTICE MANAGEMENT
    # =========================================================================

    @staticmethod
    def get_active_notice() -> Optional[Dict[str, Any]]:
        """Fetch the current active institutional privacy notice."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, notice_code, title, version, effective_date, publication_date,
                       status, content_markdown, summary_of_changes, requires_acknowledgment, created_at
                FROM privacy_notices
                WHERE status = 'ACTIVE'
                ORDER BY id DESC LIMIT 1;
            """)
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": r[0],
                "notice_code": r[1],
                "title": r[2],
                "version": r[3],
                "effective_date": r[4],
                "publication_date": r[5],
                "status": r[6],
                "content_markdown": r[7],
                "summary_of_changes": r[8],
                "requires_acknowledgment": bool(r[9]),
                "created_at": r[10]
            }
        finally:
            conn.close()

    @staticmethod
    def list_notices() -> List[Dict[str, Any]]:
        """List all registered privacy notice versions."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            rows = cur.execute("""
                SELECT id, notice_code, title, version, effective_date, publication_date,
                       status, summary_of_changes, requires_acknowledgment, created_at
                FROM privacy_notices
                ORDER BY id DESC;
            """).fetchall()
            return [
                {
                    "id": r[0],
                    "notice_code": r[1],
                    "title": r[2],
                    "version": r[3],
                    "effective_date": r[4],
                    "publication_date": r[5],
                    "status": r[6],
                    "summary_of_changes": r[7],
                    "requires_acknowledgment": bool(r[8]),
                    "created_at": r[9]
                }
                for r in rows
            ]
        finally:
            conn.close()

    @staticmethod
    def create_notice(dto: PrivacyNoticeCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        """Publish a new privacy notice version, superseding older active versions."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            if dto.status == "ACTIVE":
                cur.execute("UPDATE privacy_notices SET status = 'SUPERSEDED' WHERE status = 'ACTIVE';")

            cur.execute("""
                INSERT INTO privacy_notices (
                    notice_code, title, version, effective_date, publication_date,
                    status, content_markdown, summary_of_changes, requires_acknowledgment, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                dto.notice_code.strip(),
                dto.title.strip(),
                dto.version.strip(),
                dto.effective_date.isoformat(),
                dto.publication_date.isoformat(),
                dto.status,
                dto.content_markdown,
                dto.summary_of_changes,
                1 if dto.requires_acknowledgment else 0,
                creator_user_id
            ))
            nid = cur.lastrowid
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="PRIVACY_NOTICE_PUBLISHED",
                module="DATA_PRIVACY",
                action="CREATE",
                actor_user_id=creator_user_id,
                affected_entity_type="privacy_notices",
                affected_entity_id=str(nid),
                record_reference=dto.notice_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"version": dto.version, "title": dto.title})
            ))

            return {"id": nid, "notice_code": dto.notice_code, "version": dto.version, "status": dto.status}
        except sqlite3.IntegrityError:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Notice '{dto.notice_code}' already exists.")
        finally:
            conn.close()

    @staticmethod
    def acknowledge_notice(notice_id: int, user_id: int, ip_address: Optional[str] = None, user_agent: Optional[str] = None) -> Dict[str, Any]:
        """Record a user acknowledgment of an active privacy notice."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT OR REPLACE INTO privacy_notice_acknowledgments (
                    notice_id, user_id, acknowledged_at, ip_address, user_agent
                ) VALUES (?, ?, CURRENT_TIMESTAMP, ?, ?);
            """, (notice_id, user_id, ip_address, user_agent))
            conn.commit()
            return {"notice_id": notice_id, "user_id": user_id, "status": "ACKNOWLEDGED"}
        finally:
            conn.close()

    # =========================================================================
    # 4. PERSONAL DATA REQUESTS (DSR / DSAR)
    # =========================================================================

    @staticmethod
    def submit_privacy_request(dto: PrivacyRequestCreateDTO, user_id: int, user_role: str, user_email: Optional[str] = None) -> Dict[str, Any]:
        """Submit a new Data Subject Request (DSR) with SLA due date."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            request_code = f"DSR-{datetime.utcnow().year}-{uuid.uuid4().hex[:6].upper()}"
            # Standard SLA: 30 days
            due_date = (date.today() + timedelta(days=30)).isoformat()
            email = dto.requester_email or user_email or "unknown@institution.edu"

            cur.execute("""
                INSERT INTO privacy_requests (
                    request_code, requester_user_id, requester_role, requester_email,
                    request_type, data_category, target_record_ref, due_date,
                    status, verification_status, response_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'SUBMITTED', 'VERIFIED', ?);
            """, (
                request_code,
                user_id,
                user_role,
                str(email),
                dto.request_type,
                dto.data_category,
                dto.target_record_ref,
                due_date,
                dto.response_notes
            ))
            req_id = cur.lastrowid
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="PRIVACY_REQUEST_SUBMITTED",
                module="DATA_PRIVACY",
                action="CREATE",
                actor_user_id=user_id,
                affected_entity_type="privacy_requests",
                affected_entity_id=str(req_id),
                record_reference=request_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"type": dto.request_type, "category": dto.data_category})
            ))

            return {
                "id": req_id,
                "request_code": request_code,
                "request_type": dto.request_type,
                "status": "SUBMITTED",
                "due_date": due_date,
                "message": "Privacy request submitted successfully and queued for review."
            }
        finally:
            conn.close()

    @staticmethod
    def list_privacy_requests(status_filter: Optional[str] = None, request_type: Optional[str] = None, requester_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """List privacy requests matching filter criteria."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            query = """
                SELECT id, request_code, requester_user_id, requester_role, requester_email,
                       request_type, data_category, target_record_ref, submission_date,
                       verification_status, assigned_officer_id, status, decision,
                       decision_reason, completion_evidence, response_notes, due_date, fulfilled_at, created_at
                FROM privacy_requests
                WHERE 1=1
            """
            params = []
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            if request_type:
                query += " AND request_type = ?"
                params.append(request_type)
            if requester_id is not None:
                query += " AND requester_user_id = ?"
                params.append(requester_id)
            query += " ORDER BY id DESC;"

            rows = cur.execute(query, params).fetchall()
            return [
                {
                    "id": r[0],
                    "request_code": r[1],
                    "requester_user_id": r[2],
                    "requester_role": r[3],
                    "requester_email": r[4],
                    "request_type": r[5],
                    "data_category": r[6],
                    "target_record_ref": r[7],
                    "submission_date": r[8],
                    "verification_status": r[9],
                    "assigned_officer_id": r[10],
                    "status": r[11],
                    "decision": r[12],
                    "decision_reason": r[13],
                    "completion_evidence": r[14],
                    "response_notes": r[15],
                    "due_date": r[16],
                    "fulfilled_at": r[17],
                    "created_at": r[18]
                }
                for r in rows
            ]
        finally:
            conn.close()

    @staticmethod
    def get_privacy_request(request_code: str) -> Dict[str, Any]:
        """Fetch details of a single privacy request."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, request_code, requester_user_id, requester_role, requester_email,
                       request_type, data_category, target_record_ref, submission_date,
                       verification_status, assigned_officer_id, status, decision,
                       decision_reason, completion_evidence, response_notes, due_date, fulfilled_at, created_at
                FROM privacy_requests
                WHERE request_code = ?;
            """, (request_code,))
            r = cur.fetchone()
            if not r:
                raise HTTPException(status_code=404, detail=f"Privacy request '{request_code}' not found.")
            return {
                "id": r[0],
                "request_code": r[1],
                "requester_user_id": r[2],
                "requester_role": r[3],
                "requester_email": r[4],
                "request_type": r[5],
                "data_category": r[6],
                "target_record_ref": r[7],
                "submission_date": r[8],
                "verification_status": r[9],
                "assigned_officer_id": r[10],
                "status": r[11],
                "decision": r[12],
                "decision_reason": r[13],
                "completion_evidence": r[14],
                "response_notes": r[15],
                "due_date": r[16],
                "fulfilled_at": r[17],
                "created_at": r[18]
            }
        finally:
            conn.close()

    @staticmethod
    def review_privacy_request(request_code: str, dto: PrivacyRequestReviewDTO, officer_user_id: int) -> Dict[str, Any]:
        """Review an open privacy request and record an authorized institutional decision."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, request_type, target_record_ref, requester_user_id, status
                FROM privacy_requests WHERE request_code = ?;
            """, (request_code,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Request '{request_code}' not found.")

            req_id, req_type, target_ref, requester_id, curr_status = row

            # If request is ERASURE/DELETION, check if legal hold or statutory obligation blocks deletion
            if req_type == "ERASURE" and dto.decision in ("APPROVED_FULL", "APPROVED_PARTIAL"):
                is_held, hold_reason = DataPrivacyService._check_legal_holds(cur, requester_id)
                if is_held:
                    # Automatically enforce retention priority
                    decision = "REJECTED_LEGAL_HOLD"
                    decision_reason = f"Deletion cannot be approved: active legal/statutory hold exists ({hold_reason})."
                    new_status = "REJECTED"
                else:
                    decision = dto.decision
                    decision_reason = dto.decision_reason
                    new_status = "APPROVED"
            else:
                decision = dto.decision
                decision_reason = dto.decision_reason
                new_status = "REJECTED" if "REJECTED" in dto.decision else "APPROVED"

            now_ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            assigned_officer = dto.assigned_officer_id or officer_user_id
            due_date_str = dto.due_date.isoformat() if dto.due_date else None

            cur.execute("""
                UPDATE privacy_requests
                SET decision = ?, decision_reason = ?, assigned_officer_id = ?,
                    status = ?, due_date = COALESCE(?, due_date), updated_at = ?
                WHERE id = ?;
            """, (decision, decision_reason, assigned_officer, new_status, due_date_str, now_ts, req_id))
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="PRIVACY_REQUEST_REVIEWED",
                module="DATA_PRIVACY",
                action="UPDATE",
                actor_user_id=officer_user_id,
                affected_entity_type="privacy_requests",
                affected_entity_id=str(req_id),
                record_reference=request_code,
                outcome="SUCCESS",
                reason=decision_reason,
                metadata_json=json.dumps({"decision": decision, "status": new_status})
            ))

            return {
                "request_code": request_code,
                "status": new_status,
                "decision": decision,
                "decision_reason": decision_reason
            }
        finally:
            conn.close()

    @staticmethod
    def fulfill_privacy_request(request_code: str, dto: PrivacyRequestFulfillDTO, officer_user_id: int) -> Dict[str, Any]:
        """Mark an approved privacy request as fulfilled with completion evidence."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT id, request_type, status, requester_user_id FROM privacy_requests WHERE request_code = ?;", (request_code,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Request '{request_code}' not found.")

            req_id, req_type, curr_status, requester_id = row
            if curr_status != "APPROVED":
                raise HTTPException(status_code=400, detail=f"Only APPROVED requests can be fulfilled (current: {curr_status}).")

            now_ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("""
                UPDATE privacy_requests
                SET status = 'FULFILLED', completion_evidence = ?, response_notes = COALESCE(?, response_notes),
                    fulfilled_at = ?, updated_at = ?
                WHERE id = ?;
            """, (dto.completion_evidence, dto.response_notes, now_ts, now_ts, req_id))
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="PRIVACY_REQUEST_FULFILLED",
                module="DATA_PRIVACY",
                action="EXECUTE",
                actor_user_id=officer_user_id,
                affected_entity_type="privacy_requests",
                affected_entity_id=str(req_id),
                record_reference=request_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"evidence": dto.completion_evidence})
            ))

            return {
                "request_code": request_code,
                "status": "FULFILLED",
                "fulfilled_at": now_ts,
                "evidence": dto.completion_evidence
            }
        finally:
            conn.close()

    @staticmethod
    def _check_legal_holds(cur: sqlite3.Cursor, user_id: int) -> Tuple[bool, str]:
        """Verify whether an active legal hold or statutory retention policy prevents deletion."""
        # 1. Check data_retention_policies with legal_hold_active = 1
        held_policies = cur.execute("""
            SELECT policy_code, category_name, legal_hold_reason
            FROM data_retention_policies
            WHERE legal_hold_active = 1 AND is_active = 1;
        """).fetchall()

        if held_policies:
            reasons = [f"{p[1]} ({p[2] or 'Statutory litigation hold'})" for p in held_policies]
            return True, "; ".join(reasons)

        # 2. Check if student has pending unpaid invoices or open disciplinary incidents
        student_row = cur.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,)).fetchone()
        if student_row:
            s_id = student_row[0]
            unpaid_invoices = cur.execute("""
                SELECT COUNT(*) FROM invoices
                WHERE student_id = ? AND payment_status IN ('UNPAID', 'PARTIALLY_PAID', 'OVERDUE');
            """, (s_id,)).fetchone()[0]

            if unpaid_invoices > 0:
                return True, f"Statutory Financial Audit Hold: {unpaid_invoices} outstanding fiscal invoices require audit preservation"

        return False, ""

    # =========================================================================
    # 5. DATA CORRECTION WORKFLOW
    # =========================================================================

    @staticmethod
    def submit_correction(dto: DataCorrectionCreateDTO, submitter_user_id: int) -> Dict[str, Any]:
        """Submit a structured personal data correction request."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            correction_code = f"COR-{datetime.utcnow().year}-{uuid.uuid4().hex[:6].upper()}"

            # Auto-fetch current value if not provided
            curr_val = dto.current_value
            if not curr_val:
                try:
                    query = f"SELECT {dto.field_name} FROM {dto.entity_type} WHERE id = ?;"
                    r = cur.execute(query, (dto.entity_id,)).fetchone()
                    if r:
                        curr_val = str(r[0])
                except Exception:
                    pass

            cur.execute("""
                INSERT INTO privacy_data_corrections (
                    correction_code, request_id, entity_type, entity_id,
                    field_name, current_value, proposed_value, evidence_document_ref,
                    review_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING');
            """, (
                correction_code,
                dto.request_id,
                dto.entity_type.strip(),
                str(dto.entity_id).strip(),
                dto.field_name.strip(),
                curr_val,
                dto.proposed_value.strip(),
                dto.evidence_document_ref
            ))
            cid = cur.lastrowid
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="DATA_CORRECTION_SUBMITTED",
                module="DATA_PRIVACY",
                action="CREATE",
                actor_user_id=submitter_user_id,
                affected_entity_type="privacy_data_corrections",
                affected_entity_id=str(cid),
                record_reference=correction_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"entity": dto.entity_type, "field": dto.field_name})
            ))

            return {
                "id": cid,
                "correction_code": correction_code,
                "status": "PENDING",
                "field_name": dto.field_name,
                "current_value": curr_val,
                "proposed_value": dto.proposed_value
            }
        finally:
            conn.close()

    @staticmethod
    def review_and_apply_correction(correction_code: str, dto: DataCorrectionReviewDTO, officer_user_id: int) -> Dict[str, Any]:
        """Review and, if approved, apply personal data correction with full before-and-after audit logging."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, entity_type, entity_id, field_name, current_value, proposed_value, review_status
                FROM privacy_data_corrections WHERE correction_code = ?;
            """, (correction_code,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Correction '{correction_code}' not found.")

            c_id, entity_type, entity_id, field_name, curr_val, prop_val, curr_review = row
            if curr_review != "PENDING":
                raise HTTPException(status_code=400, detail=f"Correction was already reviewed ({curr_review}).")

            now_ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

            if dto.review_status == "APPROVED":
                # Safe validation of allowed correction target tables and fields to prevent injection
                allowed_targets = {
                    "students": {"phone", "email", "emergency_contact", "first_name", "last_name", "address", "blood_group"},
                    "parents": {"father_name", "mother_name", "phone", "email", "occupation", "address"},
                    "users": {"email", "phone", "full_name"},
                    "employee_profiles": {"phone", "email", "emergency_contact", "address"}
                }

                if entity_type not in allowed_targets or field_name not in allowed_targets[entity_type]:
                    raise HTTPException(status_code=400, detail=f"Target entity '{entity_type}' field '{field_name}' is not authorized for automated correction.")

                # Apply mutation
                update_query = f"UPDATE {entity_type} SET {field_name} = ? WHERE id = ?;"
                cur.execute(update_query, (prop_val, entity_id))

                # Update correction record
                cur.execute("""
                    UPDATE privacy_data_corrections
                    SET review_status = 'APPLIED', reviewed_by_user_id = ?, review_notes = ?, applied_at = ?
                    WHERE id = ?;
                """, (officer_user_id, dto.review_notes, now_ts, c_id))
                conn.commit()

                # Record in audit change history & enterprise audit events
                try:
                    audit_dto = AuditEventCreateDTO(
                        event_category="DATA_GOVERNANCE",
                        event_type="PERSONAL_DATA_CORRECTED",
                        module="DATA_PRIVACY",
                        action="UPDATE",
                        actor_user_id=officer_user_id,
                        affected_entity_type=entity_type,
                        affected_entity_id=str(entity_id),
                        record_reference=correction_code,
                        outcome="SUCCESS",
                        reason=dto.review_notes,
                        before_state_json=json.dumps({field_name: curr_val}),
                        after_state_json=json.dumps({field_name: prop_val})
                    )
                    EnterpriseAuditService.log_event(audit_dto)
                except Exception as e:
                    logger.warning(f"Failed to log correction audit event: {e}")
                status_res = "APPLIED"
            else:
                cur.execute("""
                    UPDATE privacy_data_corrections
                    SET review_status = 'REJECTED', reviewed_by_user_id = ?, review_notes = ?
                    WHERE id = ?;
                """, (officer_user_id, dto.review_notes, c_id))
                conn.commit()
                status_res = "REJECTED"

            conn.commit()
            return {
                "correction_code": correction_code,
                "status": status_res,
                "entity_type": entity_type,
                "field_name": field_name,
                "reviewed_at": now_ts
            }
        finally:
            conn.close()

    # =========================================================================
    # 6. ANONYMIZATION, PSEUDONYMIZATION & DATA MASKING
    # =========================================================================

    @staticmethod
    def mask_string(val: Optional[str], rule: str = "PARTIAL_EMAIL") -> str:
        """Apply deterministic field-level privacy masking."""
        if not val:
            return ""

        rule = rule.upper()
        if rule == "PARTIAL_PHONE":
            # Keep last 4 digits: +91 ******4321
            digits = re.sub(r"\D", "", val)
            if len(digits) >= 4:
                return f"+91 ******{digits[-4:]}"
            return "******"

        elif rule == "PARTIAL_EMAIL":
            # rohan.bakshi@university.edu -> r***i@university.edu
            if "@" in val:
                local, domain = val.split("@", 1)
                if len(local) > 2:
                    masked_local = local[0] + "***" + local[-1]
                else:
                    masked_local = "***"
                return f"{masked_local}@{domain}"
            return "***@masked.local"

        elif rule == "REDACT_FULL":
            return "[REDACTED_CONFIDENTIAL]"

        elif rule == "HASH":
            return hashlib.sha256(val.encode("utf-8")).hexdigest()[:16]

        return val

    @staticmethod
    def pseudonymize_identifier(val: str, salt: str = "hms_enterprise_salt_2026") -> str:
        """Generate a cryptographically secure, consistent pseudonymized identifier."""
        combined = f"{salt}:{val}".encode("utf-8")
        return "PSN-" + hashlib.sha256(combined).hexdigest()[:16].upper()

    # =========================================================================
    # 7. PRIVACY INCIDENT MANAGEMENT
    # =========================================================================

    @staticmethod
    def report_privacy_incident(dto: PrivacyIncidentCreateDTO, reporter_user_id: int) -> Dict[str, Any]:
        """Report a suspected privacy incident or unauthorized disclosure."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            incident_code = f"PINC-{datetime.utcnow().year}-{int(time.time()) % 100000:05d}"
            cats_json = json.dumps(dto.affected_data_categories)

            cur.execute("""
                INSERT INTO privacy_incidents (
                    incident_code, title, affected_data_categories_json, affected_records_count,
                    scope_assessment, incident_type, responsible_officer_id, containment_actions,
                    investigation_notes, remediation_plan, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'REPORTED');
            """, (
                incident_code,
                dto.title.strip(),
                cats_json,
                dto.affected_records_count,
                dto.scope_assessment,
                dto.incident_type,
                dto.responsible_officer_id,
                dto.containment_actions,
                dto.investigation_notes,
                dto.remediation_plan
            ))
            inc_id = cur.lastrowid
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="SECURITY_WELFARE",
                event_type="PRIVACY_INCIDENT_REPORTED",
                module="DATA_PRIVACY",
                action="CREATE",
                actor_user_id=reporter_user_id,
                affected_entity_type="privacy_incidents",
                affected_entity_id=str(inc_id),
                record_reference=incident_code,
                outcome="WARNING",
                reason=dto.title,
                metadata_json=json.dumps({"type": dto.incident_type, "scope": dto.scope_assessment})
            ))

            return {
                "id": inc_id,
                "incident_code": incident_code,
                "status": "REPORTED",
                "scope_assessment": dto.scope_assessment,
                "title": dto.title
            }
        finally:
            conn.close()

    @staticmethod
    def list_privacy_incidents(status_filter: Optional[str] = None, scope_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List reported privacy incidents."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            query = """
                SELECT id, incident_code, title, discovery_timestamp, affected_data_categories_json,
                       affected_records_count, scope_assessment, incident_type, responsible_officer_id,
                       containment_actions, investigation_notes, remediation_plan, status,
                       closure_review_notes, created_at, updated_at
                FROM privacy_incidents
                WHERE 1=1
            """
            params = []
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            if scope_filter:
                query += " AND scope_assessment = ?"
                params.append(scope_filter)
            query += " ORDER BY id DESC;"

            rows = cur.execute(query, params).fetchall()
            res = []
            for r in rows:
                try:
                    cats = json.loads(r[4])
                except Exception:
                    cats = []
                res.append({
                    "id": r[0],
                    "incident_code": r[1],
                    "title": r[2],
                    "discovery_timestamp": r[3],
                    "affected_data_categories": cats,
                    "affected_records_count": r[5],
                    "scope_assessment": r[6],
                    "incident_type": r[7],
                    "responsible_officer_id": r[8],
                    "containment_actions": r[9],
                    "investigation_notes": r[10],
                    "remediation_plan": r[11],
                    "status": r[12],
                    "closure_review_notes": r[13],
                    "created_at": r[14],
                    "updated_at": r[15]
                })
            return res
        finally:
            conn.close()

    @staticmethod
    def update_privacy_incident(incident_code: str, dto: PrivacyIncidentUpdateDTO, officer_user_id: int) -> Dict[str, Any]:
        """Update containment, investigation, and lifecycle status of a privacy incident."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT id, status FROM privacy_incidents WHERE incident_code = ?;", (incident_code,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Incident '{incident_code}' not found.")

            inc_id, curr_status = row
            now_ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

            cur.execute("""
                UPDATE privacy_incidents
                SET status = ?, scope_assessment = COALESCE(?, scope_assessment),
                    containment_actions = COALESCE(?, containment_actions),
                    investigation_notes = COALESCE(?, investigation_notes),
                    remediation_plan = COALESCE(?, remediation_plan),
                    closure_review_notes = COALESCE(?, closure_review_notes),
                    updated_at = ?
                WHERE id = ?;
            """, (
                dto.status,
                dto.scope_assessment,
                dto.containment_actions,
                dto.investigation_notes,
                dto.remediation_plan,
                dto.closure_review_notes,
                now_ts,
                inc_id
            ))
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="SECURITY_WELFARE",
                event_type="PRIVACY_INCIDENT_UPDATED",
                module="DATA_PRIVACY",
                action="UPDATE",
                actor_user_id=officer_user_id,
                affected_entity_type="privacy_incidents",
                affected_entity_id=str(inc_id),
                record_reference=incident_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"old_status": curr_status, "new_status": dto.status})
            ))

            return {
                "incident_code": incident_code,
                "status": dto.status,
                "updated_at": now_ts
            }
        finally:
            conn.close()

    # =========================================================================
    # 8. EXPORT GOVERNANCE & PORTABLE PERSONAL DATA
    # =========================================================================

    @staticmethod
    def request_export_authorization(dto: ExportAuthorizationRequestDTO, requester_user_id: int) -> Dict[str, Any]:
        """Request formal approval for personal data export."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            export_code = f"EXP-{datetime.utcnow().year}-{int(time.time()) % 100000:05d}"
            cur.execute("""
                INSERT INTO privacy_export_authorizations (
                    export_code, request_id, requested_by_user_id, target_entity,
                    export_purpose, field_masking_applied, recipient_identity, approval_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING');
            """, (
                export_code,
                dto.request_id,
                requester_user_id,
                dto.target_entity.strip(),
                dto.export_purpose.strip(),
                dto.field_masking_applied,
                dto.recipient_identity.strip()
            ))
            eid = cur.lastrowid
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="EXPORT_AUTHORIZATION_REQUESTED",
                module="DATA_PRIVACY",
                action="CREATE",
                actor_user_id=requester_user_id,
                affected_entity_type="privacy_export_authorizations",
                affected_entity_id=str(eid),
                record_reference=export_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"target": dto.target_entity, "purpose": dto.export_purpose})
            ))

            return {
                "id": eid,
                "export_code": export_code,
                "status": "PENDING",
                "message": "Export authorization submitted for data privacy officer review."
            }
        finally:
            conn.close()

    @staticmethod
    def review_export_authorization(export_code: str, dto: ExportAuthorizationReviewDTO, officer_user_id: int) -> Dict[str, Any]:
        """Review and approve/reject an export authorization."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT id, requested_by_user_id, target_entity FROM privacy_export_authorizations WHERE export_code = ?;", (export_code,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Export authorization '{export_code}' not found.")

            eid, req_by, target = row
            expires_at = (datetime.utcnow() + timedelta(days=dto.valid_days)).strftime("%Y-%m-%d %H:%M:%S")

            cur.execute("""
                UPDATE privacy_export_authorizations
                SET approval_status = ?, approved_by_user_id = ?, expires_at = ?
                WHERE id = ?;
            """, (dto.approval_status, officer_user_id, expires_at if dto.approval_status == "APPROVED" else None, eid))
            conn.commit()

            # Audit trail
            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="DATA_GOVERNANCE",
                event_type="EXPORT_AUTHORIZATION_REVIEWED",
                module="DATA_PRIVACY",
                action="UPDATE",
                actor_user_id=officer_user_id,
                affected_entity_type="privacy_export_authorizations",
                affected_entity_id=str(eid),
                record_reference=export_code,
                outcome="SUCCESS",
                metadata_json=json.dumps({"decision": dto.approval_status, "expires_at": expires_at})
            ))

            return {
                "export_code": export_code,
                "approval_status": dto.approval_status,
                "expires_at": expires_at if dto.approval_status == "APPROVED" else None
            }
        finally:
            conn.close()

    @staticmethod
    def export_subject_portable_data(user_id: int, mask_sensitive: bool = False) -> Dict[str, Any]:
        """Generate a structured, portable JSON bundle of all personal data held for a subject."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()

            # 1. User Account
            user_row = cur.execute("SELECT id, username, email, first_name, last_name, is_active, created_at FROM users WHERE id = ?;", (user_id,)).fetchone()
            if not user_row:
                raise HTTPException(status_code=404, detail="User account not found.")

            full_name = f"{user_row[3] or ''} {user_row[4] or ''}".strip() or user_row[1]
            user_data = {
                "user_id": user_row[0],
                "username": user_row[1],
                "email": DataPrivacyService.mask_string(user_row[2], "PARTIAL_EMAIL") if mask_sensitive else user_row[2],
                "full_name": full_name,
                "created_at": user_row[6]
            }

            # 2. Student Profile (if student)
            student_row = cur.execute("""
                SELECT id, student_id, first_name, last_name, email, phone,
                       emergency_contact_phone, blood_group, date_of_birth, gender, status, created_at
                FROM students WHERE user_id = ?;
            """, (user_id,)).fetchone()

            student_data = None
            if student_row:
                student_data = {
                    "student_system_id": student_row[0],
                    "roll_number": student_row[1],
                    "first_name": student_row[2],
                    "last_name": student_row[3],
                    "email": DataPrivacyService.mask_string(student_row[4], "PARTIAL_EMAIL") if mask_sensitive else student_row[4],
                    "phone": DataPrivacyService.mask_string(student_row[5], "PARTIAL_PHONE") if mask_sensitive else student_row[5],
                    "emergency_contact": DataPrivacyService.mask_string(student_row[6], "PARTIAL_PHONE") if mask_sensitive else student_row[6],
                    "blood_group": student_row[7],
                    "dob": student_row[8],
                    "gender": student_row[9],
                    "status": student_row[10]
                }

            # 3. Consents
            cur.execute("""
                SELECT consent_code, consent_category, purpose_code, status, granted_at, withdrawn_at
                FROM privacy_consents WHERE user_id = ?;
            """, (user_id,))
            consents = [
                {"code": r[0], "category": r[1], "purpose": r[2], "status": r[3], "granted_at": r[4], "withdrawn_at": r[5]}
                for r in cur.fetchall()
            ]

            # 4. Outpasses / Movement Logs (sample last 10)
            cur.execute("""
                SELECT outpass_number, status, expected_exit_time, expected_return_time
                FROM outpasses WHERE student_id = (SELECT id FROM students WHERE user_id = ?)
                ORDER BY id DESC LIMIT 10;
            """, (user_id,))
            outpasses = [
                {"outpass_number": r[0], "status": r[1], "departure": r[2], "return": r[3]}
                for r in cur.fetchall()
            ]

            # 5. Invoices & Fees
            cur.execute("""
                SELECT invoice_number, total_amount, status, due_date
                FROM invoices WHERE student_id = (SELECT id FROM students WHERE user_id = ?)
                ORDER BY id DESC LIMIT 10;
            """, (user_id,))
            invoices = [
                {"invoice_number": r[0], "amount_paise": r[1], "status": r[2], "due_date": r[3]}
                for r in cur.fetchall()
            ]

            export_bundle = {
                "export_metadata": {
                    "generated_at": datetime.utcnow().isoformat(),
                    "format_version": "DSR-EXPORT-v1.0",
                    "subject_user_id": user_id,
                    "masked_preview": mask_sensitive
                },
                "user_account": user_data,
                "student_profile": student_data,
                "active_consents": consents,
                "recent_movements": outpasses,
                "recent_invoices": invoices
            }

            return export_bundle
        finally:
            conn.close()

    # =========================================================================
    # 9. PRIVACY GOVERNANCE DASHBOARD
    # =========================================================================

    @staticmethod
    def get_privacy_dashboard_metrics() -> Dict[str, Any]:
        """Aggregate high-level metrics for the institutional privacy governance dashboard."""
        conn = get_db_connection()
        try:
            cur = conn.cursor()

            # Personal data categories count
            categories_count = cur.execute("SELECT COUNT(*) FROM privacy_data_inventory;").fetchone()[0]
            sensitive_categories = cur.execute("SELECT COUNT(*) FROM privacy_data_inventory WHERE is_sensitive = 1;").fetchone()[0]

            # Consents
            total_consents = cur.execute("SELECT COUNT(*) FROM privacy_consents;").fetchone()[0]
            active_consents = cur.execute("SELECT COUNT(*) FROM privacy_consents WHERE status = 'ACTIVE';").fetchone()[0]
            withdrawn_consents = cur.execute("SELECT COUNT(*) FROM privacy_consents WHERE status = 'WITHDRAWN';").fetchone()[0]

            # Privacy requests
            total_requests = cur.execute("SELECT COUNT(*) FROM privacy_requests;").fetchone()[0]
            pending_requests = cur.execute("SELECT COUNT(*) FROM privacy_requests WHERE status IN ('SUBMITTED', 'UNDER_REVIEW');").fetchone()[0]
            fulfilled_requests = cur.execute("SELECT COUNT(*) FROM privacy_requests WHERE status = 'FULFILLED';").fetchone()[0]
            overdue_requests = cur.execute("SELECT COUNT(*) FROM privacy_requests WHERE status IN ('SUBMITTED', 'UNDER_REVIEW') AND due_date < date('now');").fetchone()[0]

            # Corrections
            total_corrections = cur.execute("SELECT COUNT(*) FROM privacy_data_corrections;").fetchone()[0]
            pending_corrections = cur.execute("SELECT COUNT(*) FROM privacy_data_corrections WHERE review_status = 'PENDING';").fetchone()[0]
            applied_corrections = cur.execute("SELECT COUNT(*) FROM privacy_data_corrections WHERE review_status = 'APPLIED';").fetchone()[0]

            # Incidents
            total_incidents = cur.execute("SELECT COUNT(*) FROM privacy_incidents;").fetchone()[0]
            open_incidents = cur.execute("SELECT COUNT(*) FROM privacy_incidents WHERE status IN ('REPORTED', 'INVESTIGATING', 'CONTAINED');").fetchone()[0]

            # Retention & Legal Holds
            legal_holds_count = cur.execute("SELECT COUNT(*) FROM data_retention_policies WHERE legal_hold_active = 1;").fetchone()[0]

            # Active Notice
            active_notice = cur.execute("SELECT notice_code, version, effective_date FROM privacy_notices WHERE status = 'ACTIVE' LIMIT 1;").fetchone()
            active_notice_info = {
                "code": active_notice[0],
                "version": active_notice[1],
                "effective_date": active_notice[2]
            } if active_notice else None

            return {
                "personal_data_inventory": {
                    "total_categories": categories_count,
                    "sensitive_categories": sensitive_categories
                },
                "consent_metrics": {
                    "total": total_consents,
                    "active": active_consents,
                    "withdrawn": withdrawn_consents
                },
                "request_metrics": {
                    "total": total_requests,
                    "pending": pending_requests,
                    "fulfilled": fulfilled_requests,
                    "overdue": overdue_requests
                },
                "correction_metrics": {
                    "total": total_corrections,
                    "pending": pending_corrections,
                    "applied": applied_corrections
                },
                "incident_metrics": {
                    "total": total_incidents,
                    "open": open_incidents
                },
                "retention_and_holds": {
                    "active_legal_holds": legal_holds_count
                },
                "active_privacy_notice": active_notice_info
            }
        finally:
            conn.close()
