"""Document, Certificate, Digital Verification, Retention & Archival Service.

Milestone: Module 4.14 — Document, Certificate & Digital Verification Management (Phase 29)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Document Lifecycle, Cryptographic Verification & Auditable Archival Control
"""

import os
import re
import hashlib
import uuid
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, date, timedelta
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.services.app_security_service import FileSecurityService
from backend.app.models.document_dto import (
    DocumentCategoryCreate, DocumentCategoryUpdate,
    DocumentRegisterCreate, DocumentUpdate,
    DocumentVersionCreate,
    DocumentVerificationCreate,
    DocumentApprovalCreate, DocumentApprovalAction,
    DocumentAccessGrantCreate,
    CertificateSignatoryCreate, CertificateSignatoryUpdate,
    CertificateTemplateCreate, CertificateTemplateUpdate,
    CertificateGenerateCreate, CertificateRevokeRequest,
    CertificateRequestCreate, CertificateRequestAction,
    DocumentRetentionPolicyCreate,
    DocumentDisposalRequestCreate, DocumentDisposalAction
)

logger = logging.getLogger("hms_app")

UPLOAD_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "uploads", "documents"))
os.makedirs(UPLOAD_BASE_DIR, exist_ok=True)


class DocumentService:

    # =========================================================================
    # AUDIT LOGGING HELPER
    # =========================================================================

    @staticmethod
    def _log_audit(action_type: str, entity_type: str, entity_id: int, user_id: Optional[int], details: str = "", ip_address: str = "127.0.0.1"):
        try:
            with get_db_connection() as conn:
                conn.execute("""
                    INSERT INTO document_audit_logs (action_type, entity_type, entity_id, user_id, details, ip_address)
                    VALUES (?, ?, ?, ?, ?, ?);
                """, (action_type, entity_type, entity_id, user_id, details, ip_address))
                conn.commit()
        except Exception as e:
            logger.warning(f"Failed to record document audit log: {e}")

    # =========================================================================
    # 1. DOCUMENT CATEGORIES
    # =========================================================================

    @staticmethod
    def list_categories(owner_type: Optional[str] = None, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = "SELECT * FROM document_categories WHERE 1=1"
            params: List[Any] = []
            if owner_type:
                query += " AND owner_type = ?"
                params.append(owner_type)
            if is_active is not None:
                query += " AND is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY id ASC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_category(data: DocumentCategoryCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM document_categories WHERE category_code = ?;", (data.category_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Category code '{data.category_code}' already exists.")

            cursor = conn.execute("""
                INSERT INTO document_categories (
                    category_code, name, description, owner_type, sensitivity_level,
                    default_retention_years, requires_verification, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                data.category_code, data.name, data.description or "", data.owner_type,
                data.sensitivity_level, data.default_retention_years,
                1 if data.requires_verification else 0, 1 if data.is_active else 0
            ))
            cat_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("CREATE_CATEGORY", "DocumentCategory", cat_id, current_user.get("id"), f"Created category {data.category_code}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_categories WHERE id = ?;", (cat_id,)).fetchone()
            return dict(row)

    @staticmethod
    def update_category(cat_id: int, data: DocumentCategoryUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cat = conn.execute("SELECT * FROM document_categories WHERE id = ?;", (cat_id,)).fetchone()
            if not cat:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document category {cat_id} not found.")

            updates = []
            params = []
            if data.name is not None:
                updates.append("name = ?"); params.append(data.name)
            if data.description is not None:
                updates.append("description = ?"); params.append(data.description)
            if data.owner_type is not None:
                updates.append("owner_type = ?"); params.append(data.owner_type)
            if data.sensitivity_level is not None:
                updates.append("sensitivity_level = ?"); params.append(data.sensitivity_level)
            if data.default_retention_years is not None:
                updates.append("default_retention_years = ?"); params.append(data.default_retention_years)
            if data.requires_verification is not None:
                updates.append("requires_verification = ?"); params.append(1 if data.requires_verification else 0)
            if data.is_active is not None:
                updates.append("is_active = ?"); params.append(1 if data.is_active else 0)

            if updates:
                params.append(cat_id)
                conn.execute(f"UPDATE document_categories SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        DocumentService._log_audit("UPDATE_CATEGORY", "DocumentCategory", cat_id, current_user.get("id"), f"Updated category {cat_id}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_categories WHERE id = ?;", (cat_id,)).fetchone()
            return dict(row)

    # =========================================================================
    # 2. DOCUMENT MASTER REGISTRY & VERSIONING
    # =========================================================================

    @staticmethod
    def register_document(data: DocumentRegisterCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        doc_code = data.document_code or f"DOC-{datetime.now().year}-{uuid.uuid4().hex[:8].upper()}"

        with get_db_connection() as conn:
            # Validate category
            cat = conn.execute("SELECT * FROM document_categories WHERE id = ?;", (data.category_id,)).fetchone()
            if not cat:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Category ID {data.category_id} not found.")

            # Validate owner
            if data.owner_type == "Student":
                stu = conn.execute("SELECT id FROM students WHERE id = ?;", (data.owner_id,)).fetchone()
                if not stu:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Student ID {data.owner_id} not found.")
            elif data.owner_type == "Employee":
                emp = conn.execute("SELECT id FROM employee_profiles WHERE id = ?;", (data.owner_id,)).fetchone()
                if not emp:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Employee ID {data.owner_id} not found.")

            initial_vstatus = "Submitted" if cat["requires_verification"] == 1 else "Verified"

            cursor = conn.execute("""
                INSERT INTO documents (
                    document_code, title, category_id, document_type, description,
                    owner_type, owner_id, related_module, related_record_id,
                    institution_id, campus_id, hostel_id, department_id,
                    status, verification_status, sensitivity_level,
                    expiry_date, tags, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?, ?, ?, ?);
            """, (
                doc_code, data.title, data.category_id, data.document_type, data.description or "",
                data.owner_type, data.owner_id, data.related_module or "", data.related_record_id,
                data.institution_id, data.campus_id, data.hostel_id, data.department_id,
                initial_vstatus, data.sensitivity_level or cat["sensitivity_level"],
                data.expiry_date, data.tags or "", user_id
            ))
            doc_id = cursor.lastrowid

            # Create initial version v1.0 with security validation & path confinement
            file_name = FileSecurityService.sanitize_filename(data.file_name or f"{doc_code}.pdf")
            is_valid, err_msg = FileSecurityService.validate_file_metadata(file_name, data.mime_type, data.file_size)
            if not is_valid:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

            if data.file_path:
                file_path = FileSecurityService.validate_and_confine_path(data.file_path, UPLOAD_BASE_DIR)
            else:
                cat_code = cat["category_code"] if "category_code" in cat.keys() else "GENERAL"
                file_path = os.path.join(UPLOAD_BASE_DIR, str(datetime.now().year), cat_code, file_name)

            file_hash = data.file_hash_sha256 or hashlib.sha256(f"{doc_code}-{datetime.now()}".encode()).hexdigest()

            conn.execute("""
                INSERT INTO document_versions (
                    document_id, version_number, version_label, file_name, file_path,
                    file_size, mime_type, file_hash_sha256, change_summary,
                    uploaded_by_user_id, is_current
                ) VALUES (?, 1, 'v1.0', ?, ?, ?, ?, ?, 'Initial Registration Version', ?, 1);
            """, (
                doc_id, file_name, file_path, data.file_size or 0,
                data.mime_type or "application/pdf", file_hash, user_id
            ))
            conn.commit()

        DocumentService._log_audit("REGISTER_DOCUMENT", "Document", doc_id, user_id, f"Registered document {doc_code} for owner {data.owner_type}:{data.owner_id}")
        return DocumentService.get_document_by_id(doc_id, current_user)

    @staticmethod
    def get_document_by_id(doc_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            doc = conn.execute("""
                SELECT d.*, c.name as category_name
                FROM documents d
                LEFT JOIN document_categories c ON d.category_id = c.id
                WHERE d.id = ?;
            """, (doc_id,)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document ID {doc_id} not found.")

            res = dict(doc)

            # Resolve owner name
            if res["owner_type"] == "Student":
                stu = conn.execute("SELECT first_name || ' ' || last_name FROM students WHERE id = ?;", (res["owner_id"],)).fetchone()
                res["owner_name"] = stu[0] if stu else f"Student #{res['owner_id']}"
            elif res["owner_type"] == "Employee":
                emp = conn.execute("SELECT (first_name || ' ' || last_name) FROM employee_profiles WHERE id = ?;", (res["owner_id"],)).fetchone()
                res["owner_name"] = emp[0] if emp else f"Employee #{res['owner_id']}"
            else:
                res["owner_name"] = f"Entity #{res['owner_id']}"

            # Current version
            c_ver = conn.execute("""
                SELECT * FROM document_versions WHERE document_id = ? AND is_current = 1 LIMIT 1;
            """, (doc_id,)).fetchone()
            res["current_version"] = dict(c_ver) if c_ver else None

            return res

    @staticmethod
    def list_documents(
        category_id: Optional[int] = None,
        owner_type: Optional[str] = None,
        owner_id: Optional[int] = None,
        verification_status: Optional[str] = None,
        status_val: Optional[str] = None,
        sensitivity_level: Optional[str] = None,
        search: Optional[str] = None,
        current_user: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT d.*, c.name as category_name,
                       v.version_number, v.version_label, v.file_name, v.file_size, v.mime_type, v.file_hash_sha256
                FROM documents d
                LEFT JOIN document_categories c ON d.category_id = c.id
                LEFT JOIN document_versions v ON d.id = v.document_id AND v.is_current = 1
                WHERE 1=1
            """
            params: List[Any] = []

            # RBAC filtration for Student / Parent
            if current_user:
                role_id = current_user.get("role_id")
                user_id = current_user.get("id")
                if role_id == 5:  # Student
                    # Find student record
                    stu = conn.execute("SELECT id FROM students WHERE user_id = ? LIMIT 1;", (user_id,)).fetchone()
                    stu_id = stu[0] if stu else user_id
                    query += " AND ((d.owner_type = 'Student' AND d.owner_id = ?) OR d.sensitivity_level = 'Public')"
                    params.append(stu_id)

            if category_id:
                query += " AND d.category_id = ?"; params.append(category_id)
            if owner_type:
                query += " AND d.owner_type = ?"; params.append(owner_type)
            if owner_id:
                query += " AND d.owner_id = ?"; params.append(owner_id)
            if verification_status:
                query += " AND d.verification_status = ?"; params.append(verification_status)
            if status_val:
                query += " AND d.status = ?"; params.append(status_val)
            if sensitivity_level:
                query += " AND d.sensitivity_level = ?"; params.append(sensitivity_level)
            if search:
                query += " AND (d.document_code LIKE ? OR d.title LIKE ? OR d.tags LIKE ?)"
                term = f"%{search}%"
                params.extend([term, term, term])

            query += " ORDER BY d.id DESC;"
            rows = conn.execute(query, params).fetchall()

            results = []
            for r in rows:
                item = dict(r)
                if item.get("version_number"):
                    item["current_version"] = {
                        "version_number": item["version_number"],
                        "version_label": item["version_label"],
                        "file_name": item["file_name"],
                        "file_size": item["file_size"],
                        "mime_type": item["mime_type"],
                        "file_hash_sha256": item["file_hash_sha256"]
                    }
                else:
                    item["current_version"] = None
                results.append(item)
            return results

    @staticmethod
    def update_document(doc_id: int, data: DocumentUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            doc = conn.execute("SELECT * FROM documents WHERE id = ?;", (doc_id,)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document {doc_id} not found.")

            updates = []
            params = []
            if data.title is not None:
                updates.append("title = ?"); params.append(data.title)
            if data.category_id is not None:
                updates.append("category_id = ?"); params.append(data.category_id)
            if data.document_type is not None:
                updates.append("document_type = ?"); params.append(data.document_type)
            if data.description is not None:
                updates.append("description = ?"); params.append(data.description)
            if data.status is not None:
                updates.append("status = ?"); params.append(data.status)
            if data.verification_status is not None:
                updates.append("verification_status = ?"); params.append(data.verification_status)
            if data.sensitivity_level is not None:
                updates.append("sensitivity_level = ?"); params.append(data.sensitivity_level)
            if data.expiry_date is not None:
                updates.append("expiry_date = ?"); params.append(data.expiry_date)
            if data.tags is not None:
                updates.append("tags = ?"); params.append(data.tags)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(doc_id)
                conn.execute(f"UPDATE documents SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        DocumentService._log_audit("UPDATE_DOCUMENT", "Document", doc_id, current_user.get("id"), f"Updated document metadata {doc_id}")
        return DocumentService.get_document_by_id(doc_id, current_user)

    @staticmethod
    def upload_new_version(doc_id: int, data: DocumentVersionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        # Sanitize filename & prevent path traversal
        clean_filename = FileSecurityService.sanitize_filename(data.file_name)
        is_valid, err_msg = FileSecurityService.validate_file_metadata(clean_filename, data.mime_type, data.file_size)
        if not is_valid:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

        if data.file_path:
            safe_file_path = FileSecurityService.validate_and_confine_path(data.file_path, UPLOAD_BASE_DIR)
        else:
            safe_file_path = os.path.join(UPLOAD_BASE_DIR, str(datetime.now().year), clean_filename)

        with get_db_connection() as conn:
            doc = conn.execute("SELECT * FROM documents WHERE id = ?;", (doc_id,)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document {doc_id} not found.")

            # Get latest version number
            last_ver = conn.execute("SELECT MAX(version_number) FROM document_versions WHERE document_id = ?;", (doc_id,)).fetchone()
            next_ver_num = (last_ver[0] or 0) + 1
            ver_label = data.version_label or f"v{next_ver_num}.0"

            # Archive previous current versions
            conn.execute("UPDATE document_versions SET is_current = 0 WHERE document_id = ?;", (doc_id,))

            # Insert new current version
            cursor = conn.execute("""
                INSERT INTO document_versions (
                    document_id, version_number, version_label, file_name, file_path,
                    file_size, mime_type, file_hash_sha256, change_summary,
                    uploaded_by_user_id, is_current
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                doc_id, next_ver_num, ver_label, clean_filename, safe_file_path,
                data.file_size, data.mime_type, data.file_hash_sha256,
                data.change_summary or "", user_id
            ))
            ver_id = cursor.lastrowid

            # Update document status back to Submitted / Under_Verification if it was Rejected or Requires_Correction
            conn.execute("""
                UPDATE documents
                SET verification_status = 'Submitted', updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND verification_status IN ('Rejected', 'Requires_Correction', 'Expired');
            """, (doc_id,))

            conn.commit()

        DocumentService._log_audit("UPLOAD_VERSION", "DocumentVersion", ver_id, user_id, f"Uploaded version {ver_label} for doc {doc_id}")
        with get_db_connection() as conn:
            v_row = conn.execute("SELECT * FROM document_versions WHERE id = ?;", (ver_id,)).fetchone()
            return dict(v_row)

    @staticmethod
    def get_document_versions(doc_id: int, current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("SELECT * FROM document_versions WHERE document_id = ? ORDER BY version_number DESC;", (doc_id,)).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def download_document_file(doc_id: int, version_id: Optional[int], current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            doc = conn.execute("SELECT * FROM documents WHERE id = ?;", (doc_id,)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

            # Access check: Super Admin / Warden or Owner or Active Grant
            user_id = current_user.get("id")
            role_id = current_user.get("role_id")
            is_admin = role_id in (1, 2, 44, 3)
            is_owner = (doc["owner_type"] == "Student" and doc["owner_id"] == user_id) or doc["created_by_user_id"] == user_id

            grant = conn.execute("""
                SELECT id FROM document_access_grants
                WHERE document_id = ? AND granted_to_user_id = ? AND is_revoked = 0
                AND (valid_until IS NULL OR valid_until > CURRENT_TIMESTAMP)
                LIMIT 1;
            """, (doc_id, user_id)).fetchone()

            if not (is_admin or is_owner or grant or doc["sensitivity_level"] == "Public"):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied. You do not hold an active grant to download this document.")

            if version_id:
                ver = conn.execute("SELECT * FROM document_versions WHERE id = ? AND document_id = ?;", (version_id, doc_id)).fetchone()
            else:
                ver = conn.execute("SELECT * FROM document_versions WHERE document_id = ? AND is_current = 1 LIMIT 1;", (doc_id,)).fetchone()

            if not ver:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Version file not found.")

            # Path confinement check to prevent path traversal on download
            if ver["file_path"]:
                FileSecurityService.validate_and_confine_path(ver["file_path"], UPLOAD_BASE_DIR)

            DocumentService._log_audit("DOWNLOAD_DOCUMENT", "DocumentVersion", ver["id"], user_id, f"Downloaded version {ver['version_label']} of doc {doc_id}")
            return dict(ver)

    # =========================================================================
    # 3. DOCUMENT REVIEW & VERIFICATION WORKFLOW
    # =========================================================================

    @staticmethod
    def verify_document(data: DocumentVerificationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        vcode = f"VER-{datetime.now().year}-{uuid.uuid4().hex[:8].upper()}"

        with get_db_connection() as conn:
            doc = conn.execute("SELECT * FROM documents WHERE id = ?;", (data.document_id,)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document {data.document_id} not found.")

            # Get current or specified version
            if data.version_id:
                ver = conn.execute("SELECT id FROM document_versions WHERE id = ? AND document_id = ?;", (data.version_id, data.document_id)).fetchone()
                if not ver:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specified version not found for document.")
                v_id = ver[0]
            else:
                ver = conn.execute("SELECT id FROM document_versions WHERE document_id = ? AND is_current = 1 LIMIT 1;", (data.document_id,)).fetchone()
                if not ver:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Document has no registered versions.")
                v_id = ver[0]

            cursor = conn.execute("""
                INSERT INTO document_verifications (
                    verification_code, document_id, version_id, verifier_user_id, status,
                    checklist_summary, authenticity_notes, correction_notes, rejection_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                vcode, data.document_id, v_id, user_id, data.status,
                data.checklist_summary or "", data.authenticity_notes or "",
                data.correction_notes or "", data.rejection_reason or ""
            ))
            rec_id = cursor.lastrowid

            # Update document master verification_status
            conn.execute("""
                UPDATE documents
                SET verification_status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (data.status, data.document_id))
            conn.commit()

        DocumentService._log_audit("VERIFY_DOCUMENT", "DocumentVerification", rec_id, user_id, f"Verified document {data.document_id} with status {data.status}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_verifications WHERE id = ?;", (rec_id,)).fetchone()
            return dict(row)

    @staticmethod
    def get_verifications_for_document(doc_id: int, current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT v.*, u.username as verifier_username, (u.first_name || ' ' || u.last_name) as verifier_name
                FROM document_verifications v
                LEFT JOIN users u ON v.verifier_user_id = u.id
                WHERE v.document_id = ?
                ORDER BY v.id DESC;
            """, (doc_id,)).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 4. MULTI-LEVEL APPROVALS WITH MAKER-CHECKER SOD
    # =========================================================================

    @staticmethod
    def create_approval_request(data: DocumentApprovalCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        appr_code = f"APP-{datetime.now().year}-{uuid.uuid4().hex[:8].upper()}"
        with get_db_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO document_approvals (
                    approval_code, document_id, approval_level, approval_role, assigned_user_id, action
                ) VALUES (?, ?, ?, ?, ?, 'Pending');
            """, (appr_code, data.document_id, data.approval_level, data.approval_role, data.assigned_user_id))
            appr_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("CREATE_APPROVAL_STEP", "DocumentApproval", appr_id, current_user.get("id"), f"Created approval step level {data.approval_level} for doc {data.document_id}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_approvals WHERE id = ?;", (appr_id,)).fetchone()
            return dict(row)

    @staticmethod
    def action_approval(approval_id: int, data: DocumentApprovalAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        with get_db_connection() as conn:
            appr = conn.execute("SELECT * FROM document_approvals WHERE id = ?;", (approval_id,)).fetchone()
            if not appr:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Approval step {approval_id} not found.")

            doc = conn.execute("SELECT * FROM documents WHERE id = ?;", (appr["document_id"],)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated document not found.")

            # Maker-Checker SoD Enforcement: Creator cannot approve their own sensitive document
            if doc["created_by_user_id"] == user_id and doc["sensitivity_level"] in ("Confidential", "Restricted"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="SoD Violation: Document creator cannot approve their own confidential/restricted document. Maker-Checker separation required."
                )

            conn.execute("""
                UPDATE document_approvals
                SET action = ?, action_by_user_id = ?, comments = ?, action_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (data.action, user_id, data.comments or "", approval_id))

            # If rejected or returned for correction, update document verification status accordingly
            if data.action == "Rejected":
                conn.execute("UPDATE documents SET verification_status = 'Rejected', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (appr["document_id"],))
            elif data.action == "Returned_For_Correction":
                conn.execute("UPDATE documents SET verification_status = 'Requires_Correction', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (appr["document_id"],))
            elif data.action == "Approved":
                # Check if there are other pending approvals for this document
                pending_others = conn.execute("""
                    SELECT id FROM document_approvals WHERE document_id = ? AND id != ? AND action = 'Pending';
                """, (appr["document_id"], approval_id)).fetchall()
                if not pending_others:
                    conn.execute("UPDATE documents SET verification_status = 'Verified', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (appr["document_id"],))

            conn.commit()

        DocumentService._log_audit("ACTION_APPROVAL", "DocumentApproval", approval_id, user_id, f"Actioned approval with {data.action}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_approvals WHERE id = ?;", (approval_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_approvals(document_id: Optional[int] = None, current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT a.*, (u.first_name || ' ' || u.last_name) as action_by_name, d.document_code, d.title as document_title
                FROM document_approvals a
                LEFT JOIN users u ON a.action_by_user_id = u.id
                LEFT JOIN documents d ON a.document_id = d.id
                WHERE 1=1
            """
            params = []
            if document_id:
                query += " AND a.document_id = ?"; params.append(document_id)
            query += " ORDER BY a.id ASC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 5. ACCESS GRANTS & SHARING
    # =========================================================================

    @staticmethod
    def grant_access(data: DocumentAccessGrantCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        with get_db_connection() as conn:
            doc = conn.execute("SELECT id FROM documents WHERE id = ?;", (data.document_id,)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document {data.document_id} not found.")

            cursor = conn.execute("""
                INSERT INTO document_access_grants (
                    document_id, granted_to_user_id, granted_to_role, access_scope,
                    granted_by_user_id, valid_until, is_revoked
                ) VALUES (?, ?, ?, ?, ?, ?, 0);
            """, (data.document_id, data.granted_to_user_id, data.granted_to_role, data.access_scope, user_id, data.valid_until))
            grant_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("GRANT_ACCESS", "DocumentAccessGrant", grant_id, user_id, f"Granted {data.access_scope} access on doc {data.document_id} to user {data.granted_to_user_id or data.granted_to_role}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_access_grants WHERE id = ?;", (grant_id,)).fetchone()
            return dict(row)

    @staticmethod
    def revoke_access(grant_id: int, reason: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        with get_db_connection() as conn:
            grant = conn.execute("SELECT * FROM document_access_grants WHERE id = ?;", (grant_id,)).fetchone()
            if not grant:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Grant {grant_id} not found.")

            conn.execute("""
                UPDATE document_access_grants
                SET is_revoked = 1, revoked_reason = ?
                WHERE id = ?;
            """, (reason, grant_id))
            conn.commit()

        DocumentService._log_audit("REVOKE_ACCESS", "DocumentAccessGrant", grant_id, user_id, f"Revoked grant {grant_id}: {reason}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_access_grants WHERE id = ?;", (grant_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_access_grants(document_id: int, current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT g.*, (u1.first_name || ' ' || u1.last_name) as granted_to_user_name, (u2.first_name || ' ' || u2.last_name) as granted_by_name
                FROM document_access_grants g
                LEFT JOIN users u1 ON g.granted_to_user_id = u1.id
                LEFT JOIN users u2 ON g.granted_by_user_id = u2.id
                WHERE g.document_id = ?
                ORDER BY g.id DESC;
            """, (document_id,)).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 6. CERTIFICATE SIGNATORIES
    # =========================================================================

    @staticmethod
    def list_signatories(is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = "SELECT * FROM certificate_signatories WHERE 1=1"
            params = []
            if is_active is not None:
                query += " AND is_active = ?"; params.append(1 if is_active else 0)
            query += " ORDER BY id ASC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_signatory(data: CertificateSignatoryCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        sig_code = data.signatory_code or f"SIG-{uuid.uuid4().hex[:6].upper()}"
        with get_db_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO certificate_signatories (
                    signatory_code, user_id, employee_id, name, designation, department,
                    signature_image_path, digital_key_fingerprint, permitted_categories,
                    valid_from, valid_until, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                sig_code, data.user_id, data.employee_id, data.name, data.designation,
                data.department or "Hostel Administration", data.signature_image_path or "",
                data.digital_key_fingerprint or hashlib.sha256(f"{data.name}-{sig_code}".encode()).hexdigest()[:32],
                data.permitted_categories or "ALL", data.valid_from, data.valid_until,
                1 if data.is_active else 0
            ))
            sig_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("CREATE_SIGNATORY", "CertificateSignatory", sig_id, current_user.get("id"), f"Created signatory {sig_code}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM certificate_signatories WHERE id = ?;", (sig_id,)).fetchone()
            return dict(row)

    @staticmethod
    def update_signatory(sig_id: int, data: CertificateSignatoryUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            sig = conn.execute("SELECT * FROM certificate_signatories WHERE id = ?;", (sig_id,)).fetchone()
            if not sig:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Signatory {sig_id} not found.")

            updates = []
            params = []
            if data.name is not None: updates.append("name = ?"); params.append(data.name)
            if data.designation is not None: updates.append("designation = ?"); params.append(data.designation)
            if data.department is not None: updates.append("department = ?"); params.append(data.department)
            if data.signature_image_path is not None: updates.append("signature_image_path = ?"); params.append(data.signature_image_path)
            if data.digital_key_fingerprint is not None: updates.append("digital_key_fingerprint = ?"); params.append(data.digital_key_fingerprint)
            if data.permitted_categories is not None: updates.append("permitted_categories = ?"); params.append(data.permitted_categories)
            if data.valid_from is not None: updates.append("valid_from = ?"); params.append(data.valid_from)
            if data.valid_until is not None: updates.append("valid_until = ?"); params.append(data.valid_until)
            if data.is_active is not None: updates.append("is_active = ?"); params.append(1 if data.is_active else 0)

            if updates:
                params.append(sig_id)
                conn.execute(f"UPDATE certificate_signatories SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        DocumentService._log_audit("UPDATE_SIGNATORY", "CertificateSignatory", sig_id, current_user.get("id"), f"Updated signatory {sig_id}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM certificate_signatories WHERE id = ?;", (sig_id,)).fetchone()
            return dict(row)

    # =========================================================================
    # 7. CERTIFICATE TEMPLATES
    # =========================================================================

    @staticmethod
    def list_templates(category: Optional[str] = None, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT t.*, s.name as default_signatory_name
                FROM certificate_templates t
                LEFT JOIN certificate_signatories s ON t.default_signatory_id = s.id
                WHERE 1=1
            """
            params = []
            if category:
                query += " AND t.certificate_category = ?"; params.append(category)
            if is_active is not None:
                query += " AND t.is_active = ?"; params.append(1 if is_active else 0)
            query += " ORDER BY t.id ASC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_template_by_id(tpl_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT t.*, s.name as default_signatory_name
                FROM certificate_templates t
                LEFT JOIN certificate_signatories s ON t.default_signatory_id = s.id
                WHERE t.id = ?;
            """, (tpl_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Template {tpl_id} not found.")
            return dict(row)

    @staticmethod
    def create_template(data: CertificateTemplateCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        code = data.template_code or f"TMP-{data.certificate_category[:3].upper()}-{uuid.uuid4().hex[:4].upper()}"
        with get_db_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO certificate_templates (
                    template_code, name, certificate_category, institution_id, header_text,
                    body_template, footer_text, terms_conditions, default_validity_days,
                    requires_approval, default_signatory_id, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                code, data.name, data.certificate_category, data.institution_id,
                data.header_text or "", data.body_template, data.footer_text or "",
                data.terms_conditions or "", data.default_validity_days,
                1 if data.requires_approval else 0, data.default_signatory_id,
                1 if data.is_active else 0
            ))
            tpl_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("CREATE_TEMPLATE", "CertificateTemplate", tpl_id, current_user.get("id"), f"Created template {code}")
        return DocumentService.get_template_by_id(tpl_id)

    @staticmethod
    def update_template(tpl_id: int, data: CertificateTemplateUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            tpl = conn.execute("SELECT * FROM certificate_templates WHERE id = ?;", (tpl_id,)).fetchone()
            if not tpl:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Template {tpl_id} not found.")

            updates = []
            params = []
            if data.name is not None: updates.append("name = ?"); params.append(data.name)
            if data.certificate_category is not None: updates.append("certificate_category = ?"); params.append(data.certificate_category)
            if data.institution_id is not None: updates.append("institution_id = ?"); params.append(data.institution_id)
            if data.header_text is not None: updates.append("header_text = ?"); params.append(data.header_text)
            if data.body_template is not None: updates.append("body_template = ?"); params.append(data.body_template)
            if data.footer_text is not None: updates.append("footer_text = ?"); params.append(data.footer_text)
            if data.terms_conditions is not None: updates.append("terms_conditions = ?"); params.append(data.terms_conditions)
            if data.default_validity_days is not None: updates.append("default_validity_days = ?"); params.append(data.default_validity_days)
            if data.requires_approval is not None: updates.append("requires_approval = ?"); params.append(1 if data.requires_approval else 0)
            if data.default_signatory_id is not None: updates.append("default_signatory_id = ?"); params.append(data.default_signatory_id)
            if data.is_active is not None: updates.append("is_active = ?"); params.append(1 if data.is_active else 0)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(tpl_id)
                conn.execute(f"UPDATE certificate_templates SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        DocumentService._log_audit("UPDATE_TEMPLATE", "CertificateTemplate", tpl_id, current_user.get("id"), f"Updated template {tpl_id}")
        return DocumentService.get_template_by_id(tpl_id)

    # =========================================================================
    # 8. CONTROLLED CERTIFICATE GENERATION & REVOCATION
    # =========================================================================

    @staticmethod
    def generate_certificate(data: CertificateGenerateCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        with get_db_connection() as conn:
            tpl = conn.execute("SELECT * FROM certificate_templates WHERE id = ?;", (data.template_id,)).fetchone()
            if not tpl:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Certificate template {data.template_id} not found.")

            # Validate source prerequisites according to category
            category = tpl["certificate_category"]
            if category == "No_Dues":
                # Check for active checkout / room dues
                if data.owner_type == "Student":
                    # Check checkout status or fine balances
                    # If any unpaid fines exist, check if source record provides override
                    unpaid_fines = conn.execute("""
                        SELECT COUNT(*) FROM student_fines WHERE student_id = ? AND status = 'Pending';
                    """, (data.owner_id,)).fetchone()
                    if unpaid_fines and unpaid_fines[0] > 0 and not data.source_record_id:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Cannot issue No-Dues Certificate: Student #{data.owner_id} has {unpaid_fines[0]} pending unpaid fine(s)."
                        )

            # Determine Signatory
            signatory_id = data.signatory_id or tpl["default_signatory_id"]
            if not signatory_id:
                # Default to first active signatory
                first_sig = conn.execute("SELECT id FROM certificate_signatories WHERE is_active = 1 LIMIT 1;").fetchone()
                signatory_id = first_sig[0] if first_sig else 1

            sig = conn.execute("SELECT * FROM certificate_signatories WHERE id = ?;", (signatory_id,)).fetchone()
            if not sig or sig["is_active"] == 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected signatory is invalid or inactive.")

            # Certificate numbers & verification token
            year = datetime.now().year
            cert_num = f"CERT-{category[:3].upper()}-{year}-{uuid.uuid4().hex[:6].upper()}"
            vcode = f"V-{uuid.uuid4().hex[:12].upper()}"
            vurl = f"/api/v1/certificates/verify/{vcode}"

            issue_date = data.issue_date or date.today().isoformat()
            if data.expiry_date:
                expiry_date = data.expiry_date
            elif tpl["default_validity_days"] > 0:
                expiry_date = (date.fromisoformat(issue_date) + timedelta(days=tpl["default_validity_days"])).isoformat()
            else:
                expiry_date = None

            # Render template text
            context = {
                "recipient_name": data.recipient_name,
                "owner_id": str(data.owner_id),
                "issue_date": issue_date,
                "hostel_name": "Boys Hostel Block A",
                "room_number": "101",
                "amount_rupees": "45,000",
                "receipt_number": "REC-2026-001",
                "sport_type": "Badminton",
                "team_name": "Block A Smashers",
                "designation": "Assistant Warden"
            }
            if data.context_data:
                context.update(data.context_data)

            # Insert certificate record
            cursor = conn.execute("""
                INSERT INTO certificates (
                    certificate_number, certificate_type, template_id, owner_type,
                    owner_id, recipient_name, source_module, source_record_id,
                    issue_date, expiry_date, signatory_id, verification_code,
                    verification_url, status, metadata_json, issued_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?);
            """, (
                cert_num, category, data.template_id, data.owner_type,
                data.owner_id, data.recipient_name, data.source_module,
                data.source_record_id, issue_date, expiry_date,
                signatory_id, vcode, vurl, json.dumps(context), user_id
            ))
            cert_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("GENERATE_CERTIFICATE", "Certificate", cert_id, user_id, f"Issued certificate {cert_num} ({category}) to {data.recipient_name}")
        return DocumentService.get_certificate_by_id(cert_id, current_user)

    @staticmethod
    def get_certificate_by_id(cert_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT c.*, t.name as template_name, s.name as signatory_name, s.designation as signatory_designation
                FROM certificates c
                LEFT JOIN certificate_templates t ON c.template_id = t.id
                LEFT JOIN certificate_signatories s ON c.signatory_id = s.id
                WHERE c.id = ?;
            """, (cert_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Certificate {cert_id} not found.")
            return dict(row)

    @staticmethod
    def list_certificates(
        certificate_type: Optional[str] = None,
        owner_type: Optional[str] = None,
        owner_id: Optional[int] = None,
        status_val: Optional[str] = None,
        search: Optional[str] = None,
        current_user: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT c.*, t.name as template_name, s.name as signatory_name, s.designation as signatory_designation
                FROM certificates c
                LEFT JOIN certificate_templates t ON c.template_id = t.id
                LEFT JOIN certificate_signatories s ON c.signatory_id = s.id
                WHERE 1=1
            """
            params = []

            # RBAC filtration for Student
            if current_user:
                role_id = current_user.get("role_id")
                user_id = current_user.get("id")
                if role_id == 5:
                    stu = conn.execute("SELECT id FROM students WHERE user_id = ? LIMIT 1;", (user_id,)).fetchone()
                    stu_id = stu[0] if stu else user_id
                    query += " AND c.owner_type = 'Student' AND c.owner_id = ?"
                    params.append(stu_id)

            if certificate_type:
                query += " AND c.certificate_type = ?"; params.append(certificate_type)
            if owner_type:
                query += " AND c.owner_type = ?"; params.append(owner_type)
            if owner_id:
                query += " AND c.owner_id = ?"; params.append(owner_id)
            if status_val:
                query += " AND c.status = ?"; params.append(status_val)
            if search:
                query += " AND (c.certificate_number LIKE ? OR c.recipient_name LIKE ? OR c.verification_code LIKE ?)"
                term = f"%{search}%"
                params.extend([term, term, term])

            query += " ORDER BY c.id DESC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def revoke_certificate(cert_id: int, req: CertificateRevokeRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        with get_db_connection() as conn:
            cert = conn.execute("SELECT * FROM certificates WHERE id = ?;", (cert_id,)).fetchone()
            if not cert:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Certificate {cert_id} not found.")

            if cert["status"] == "Revoked":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Certificate is already revoked.")

            conn.execute("""
                UPDATE certificates
                SET status = 'Revoked', revocation_reason = ?, revoked_by_user_id = ?, revoked_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (req.revocation_reason, user_id, cert_id))
            conn.commit()

        DocumentService._log_audit("REVOKE_CERTIFICATE", "Certificate", cert_id, user_id, f"Revoked certificate {cert['certificate_number']}: {req.revocation_reason}")
        return DocumentService.get_certificate_by_id(cert_id, current_user)

    # =========================================================================
    # 9. PUBLIC QR DIGITAL VERIFICATION (MINIMAL DISCLOSURE BOUNDARY)
    # =========================================================================

    @staticmethod
    def verify_certificate_public(verification_code: str, ip_address: str = "127.0.0.1", user_agent: str = "") -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT c.*, s.name as signatory_name, s.designation as signatory_designation
                FROM certificates c
                LEFT JOIN certificate_signatories s ON c.signatory_id = s.id
                WHERE c.verification_code = ?;
            """, (verification_code,)).fetchone()

            now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")

            if not row:
                conn.execute("""
                    INSERT INTO certificate_verification_logs (verification_code, ip_address, user_agent, verification_result)
                    VALUES (?, ?, ?, 'Not_Found');
                """, (verification_code, ip_address, user_agent))
                conn.commit()

                return {
                    "certificate_number": "N/A",
                    "certificate_type": "Unknown",
                    "issuing_institution": "Central University Hostel Administration",
                    "recipient_name": "N/A",
                    "issue_date": "N/A",
                    "expiry_date": None,
                    "status": "Not_Found",
                    "signatory_name": "N/A",
                    "signatory_designation": "N/A",
                    "verification_timestamp": now_iso,
                    "authenticity_verified": False,
                    "remarks": "Invalid or non-existent certificate verification code. No authentic institutional record matches this token."
                }

            cert = dict(row)
            # Evaluate validity
            res_status = cert["status"]
            if res_status == "Active" and cert["expiry_date"]:
                if cert["expiry_date"] < date.today().isoformat():
                    res_status = "Expired"

            log_result = "Valid" if res_status == "Active" else res_status
            conn.execute("""
                INSERT INTO certificate_verification_logs (certificate_id, verification_code, ip_address, user_agent, verification_result)
                VALUES (?, ?, ?, ?, ?);
            """, (cert["id"], verification_code, ip_address, user_agent, log_result))
            conn.commit()

            is_valid = (res_status == "Active")
            remarks = "Digitally verified authentic document issued by Central University Hostel Administration." if is_valid else f"Certificate status is {res_status}."
            if res_status == "Revoked":
                remarks = f"REVOKED: This certificate was officially annulled by institutional authority ({cert['revocation_reason'] or 'Administrative cancellation'})."

            # Strict Minimal Disclosure: No private grades, student internal IDs, or transaction numbers
            return {
                "certificate_number": cert["certificate_number"],
                "certificate_type": cert["certificate_type"],
                "issuing_institution": "Central University Hostel Administration",
                "recipient_name": cert["recipient_name"],
                "issue_date": cert["issue_date"],
                "expiry_date": cert["expiry_date"],
                "status": res_status,
                "signatory_name": cert.get("signatory_name") or "Authorized Signatory",
                "signatory_designation": cert.get("signatory_designation") or "Hostel Administrator",
                "verification_timestamp": now_iso,
                "authenticity_verified": is_valid,
                "remarks": remarks
            }

    # =========================================================================
    # 10. CERTIFICATE REQUESTS (SELF-SERVICE)
    # =========================================================================

    @staticmethod
    def create_certificate_request(data: CertificateRequestCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        req_code = f"REQ-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            tpl = conn.execute("SELECT * FROM certificate_templates WHERE id = ?;", (data.template_id,)).fetchone()
            if not tpl:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Template {data.template_id} not found.")

            cursor = conn.execute("""
                INSERT INTO certificate_requests (
                    request_code, requester_user_id, owner_type, owner_id,
                    template_id, purpose, additional_details, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted');
            """, (req_code, user_id, data.owner_type, data.owner_id, data.template_id, data.purpose, data.additional_details or ""))
            req_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("CREATE_CERTIFICATE_REQUEST", "CertificateRequest", req_id, user_id, f"Created certificate request {req_code}")
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT r.*, (u.first_name || ' ' || u.last_name) as requester_name, t.name as template_name
                FROM certificate_requests r
                LEFT JOIN users u ON r.requester_user_id = u.id
                LEFT JOIN certificate_templates t ON r.template_id = t.id
                WHERE r.id = ?;
            """, (req_id,)).fetchone()
            return dict(row)

    @staticmethod
    def action_certificate_request(req_id: int, data: CertificateRequestAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        with get_db_connection() as conn:
            req = conn.execute("SELECT * FROM certificate_requests WHERE id = ?;", (req_id,)).fetchone()
            if not req:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Certificate request {req_id} not found.")

            if req["status"] in ("Approved", "Rejected", "Generated"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Request is already in '{req['status']}' state.")

            if data.action == "Reject":
                conn.execute("""
                    UPDATE certificate_requests
                    SET status = 'Rejected', reviewer_user_id = ?, review_comments = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (user_id, data.comments or "", req_id))
                conn.commit()
            elif data.action == "Approve":
                # Find recipient name
                recipient_name = "Bonafide Member"
                if req["owner_type"] == "Student":
                    s_row = conn.execute("SELECT first_name || ' ' || last_name FROM students WHERE id = ?;", (req["owner_id"],)).fetchone()
                    if s_row: recipient_name = s_row[0]
                elif req["owner_type"] == "Employee":
                    e_row = conn.execute("SELECT (first_name || ' ' || last_name) FROM employee_profiles WHERE id = ?;", (req["owner_id"],)).fetchone()
                    if e_row: recipient_name = e_row[0]

                # Generate Certificate
                gen_data = CertificateGenerateCreate(
                    template_id=req["template_id"],
                    owner_type=req["owner_type"],
                    owner_id=req["owner_id"],
                    recipient_name=recipient_name,
                    source_module="CertificateRequest",
                    source_record_id=req_id
                )
                generated_cert = DocumentService.generate_certificate(gen_data, current_user)

                conn.execute("""
                    UPDATE certificate_requests
                    SET status = 'Generated', reviewer_user_id = ?, review_comments = ?,
                        generated_certificate_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (user_id, data.comments or "Approved and certificate generated", generated_cert["id"], req_id))
                conn.commit()

        DocumentService._log_audit("ACTION_CERTIFICATE_REQUEST", "CertificateRequest", req_id, user_id, f"Actioned certificate request with {data.action}")
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT r.*, (u.first_name || ' ' || u.last_name) as requester_name, t.name as template_name,
                       c.certificate_number as generated_certificate_number
                FROM certificate_requests r
                LEFT JOIN users u ON r.requester_user_id = u.id
                LEFT JOIN certificate_templates t ON r.template_id = t.id
                LEFT JOIN certificates c ON r.generated_certificate_id = c.id
                WHERE r.id = ?;
            """, (req_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_certificate_requests(status_val: Optional[str] = None, current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT r.*, (u.first_name || ' ' || u.last_name) as requester_name, t.name as template_name,
                       c.certificate_number as generated_certificate_number
                FROM certificate_requests r
                LEFT JOIN users u ON r.requester_user_id = u.id
                LEFT JOIN certificate_templates t ON r.template_id = t.id
                LEFT JOIN certificates c ON r.generated_certificate_id = c.id
                WHERE 1=1
            """
            params = []
            if current_user:
                role_id = current_user.get("role_id")
                user_id = current_user.get("id")
                if role_id in (5, 11):  # Student or Parent
                    query += " AND r.requester_user_id = ?"; params.append(user_id)

            if status_val:
                query += " AND r.status = ?"; params.append(status_val)

            query += " ORDER BY r.id DESC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 11. DOCUMENT RETENTION, EXPIRY EVALUATION & DISPOSAL
    # =========================================================================

    @staticmethod
    def evaluate_document_expiries() -> Dict[str, Any]:
        today_str = date.today().isoformat()
        in_30_days_str = (date.today() + timedelta(days=30)).isoformat()

        with get_db_connection() as conn:
            # 1. Mark expired documents
            expired_res = conn.execute("""
                UPDATE documents
                SET verification_status = 'Expired', updated_at = CURRENT_TIMESTAMP
                WHERE expiry_date IS NOT NULL AND expiry_date < ? AND verification_status NOT IN ('Expired', 'Archived', 'Disposed');
            """, (today_str,))
            expired_count = expired_res.rowcount

            # 2. Query documents expiring in next 30 days
            expiring_soon = conn.execute("""
                SELECT id, document_code, title, expiry_date, owner_type, owner_id
                FROM documents
                WHERE expiry_date IS NOT NULL AND expiry_date >= ? AND expiry_date <= ?
                AND status = 'Active' AND verification_status != 'Expired';
            """, (today_str, in_30_days_str)).fetchall()

            conn.commit()

        return {
            "marked_expired": expired_count,
            "expiring_soon_count": len(expiring_soon),
            "expiring_soon_documents": [dict(r) for r in expiring_soon]
        }

    @staticmethod
    def list_retention_policies() -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT p.*, c.name as category_name
                FROM document_retention_policies p
                LEFT JOIN document_categories c ON p.category_id = c.id
                ORDER BY p.id ASC;
            """).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_retention_policy(data: DocumentRetentionPolicyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        code = data.policy_code or f"POL-{uuid.uuid4().hex[:6].upper()}"
        with get_db_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO document_retention_policies (
                    policy_code, name, category_id, retention_years, archival_action,
                    legal_hold_supported, description, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                code, data.name, data.category_id, data.retention_years,
                data.archival_action, 1 if data.legal_hold_supported else 0,
                data.description or "", 1 if data.is_active else 0
            ))
            pol_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("CREATE_RETENTION_POLICY", "DocumentRetentionPolicy", pol_id, current_user.get("id"), f"Created retention policy {code}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM document_retention_policies WHERE id = ?;", (pol_id,)).fetchone()
            return dict(row)

    @staticmethod
    def create_disposal_request(data: DocumentDisposalRequestCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        disp_code = f"DISP-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            doc = conn.execute("SELECT id, title FROM documents WHERE id = ?;", (data.document_id,)).fetchone()
            if not doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document {data.document_id} not found.")

            cursor = conn.execute("""
                INSERT INTO document_disposal_requests (
                    disposal_code, document_id, policy_id, justification,
                    requested_by_user_id, status, disposal_method
                ) VALUES (?, ?, ?, ?, ?, 'Pending', ?);
            """, (disp_code, data.document_id, data.policy_id, data.justification, user_id, data.disposal_method or "Secure_Digital_Purge"))
            disp_id = cursor.lastrowid
            conn.commit()

        DocumentService._log_audit("CREATE_DISPOSAL_REQUEST", "DocumentDisposalRequest", disp_id, user_id, f"Requested disposal for doc {data.document_id}")
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT d.*, doc.title as document_title, (u.first_name || ' ' || u.last_name) as requested_by_name
                FROM document_disposal_requests d
                LEFT JOIN documents doc ON d.document_id = doc.id
                LEFT JOIN users u ON d.requested_by_user_id = u.id
                WHERE d.id = ?;
            """, (disp_id,)).fetchone()
            return dict(row)

    @staticmethod
    def action_disposal_request(disp_id: int, data: DocumentDisposalAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        with get_db_connection() as conn:
            disp = conn.execute("SELECT * FROM document_disposal_requests WHERE id = ?;", (disp_id,)).fetchone()
            if not disp:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Disposal request {disp_id} not found.")

            # Maker-Checker Rule: Requester cannot approve their own disposal request
            if disp["requested_by_user_id"] == user_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SoD Violation: Requester cannot approve their own disposal request.")

            if data.action == "Reject":
                conn.execute("UPDATE document_disposal_requests SET status = 'Rejected' WHERE id = ?;", (disp_id,))
            elif data.action in ("Approve", "Execute"):
                conn.execute("""
                    UPDATE document_disposal_requests
                    SET status = 'Executed', approved_by_user_id = ?, executed_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (user_id, disp_id))
                # Update document master status to Disposed
                conn.execute("""
                    UPDATE documents
                    SET status = 'Disposed', verification_status = 'Archived', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (disp["document_id"],))

            conn.commit()

        DocumentService._log_audit("ACTION_DISPOSAL_REQUEST", "DocumentDisposalRequest", disp_id, user_id, f"Actioned disposal request with {data.action}")
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT d.*, doc.title as document_title, (u1.first_name || ' ' || u1.last_name) as requested_by_name, (u2.first_name || ' ' || u2.last_name) as approved_by_name
                FROM document_disposal_requests d
                LEFT JOIN documents doc ON d.document_id = doc.id
                LEFT JOIN users u1 ON d.requested_by_user_id = u1.id
                LEFT JOIN users u2 ON d.approved_by_user_id = u2.id
                WHERE d.id = ?;
            """, (disp_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_disposal_requests(current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT d.*, doc.title as document_title, (u1.first_name || ' ' || u1.last_name) as requested_by_name, (u2.first_name || ' ' || u2.last_name) as approved_by_name, p.name as policy_name
                FROM document_disposal_requests d
                LEFT JOIN documents doc ON d.document_id = doc.id
                LEFT JOIN users u1 ON d.requested_by_user_id = u1.id
                LEFT JOIN users u2 ON d.approved_by_user_id = u2.id
                LEFT JOIN document_retention_policies p ON d.policy_id = p.id
                ORDER BY d.id DESC;
            """).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 12. EXECUTIVE TELEMETRY & 18 OPERATIONAL REPORTS
    # =========================================================================

    @staticmethod
    def get_dashboard_metrics() -> Dict[str, Any]:
        with get_db_connection() as conn:
            total_docs = conn.execute("SELECT COUNT(*) FROM documents;").fetchone()[0]
            active_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE status = 'Active';").fetchone()[0]
            verified_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE verification_status = 'Verified';").fetchone()[0]
            pending_ver = conn.execute("SELECT COUNT(*) FROM documents WHERE verification_status IN ('Submitted', 'Pending_Review', 'Under_Verification');").fetchone()[0]
            rejected_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE verification_status = 'Rejected';").fetchone()[0]
            correction_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE verification_status = 'Requires_Correction';").fetchone()[0]
            expired_docs = conn.execute("SELECT COUNT(*) FROM documents WHERE verification_status = 'Expired';").fetchone()[0]

            today_str = date.today().isoformat()
            in_30_days = (date.today() + timedelta(days=30)).isoformat()
            expiring_30 = conn.execute("""
                SELECT COUNT(*) FROM documents
                WHERE expiry_date IS NOT NULL AND expiry_date >= ? AND expiry_date <= ? AND status = 'Active';
            """, (today_str, in_30_days)).fetchone()[0]

            total_certs = conn.execute("SELECT COUNT(*) FROM certificates;").fetchone()[0]
            active_certs = conn.execute("SELECT COUNT(*) FROM certificates WHERE status = 'Active';").fetchone()[0]
            revoked_certs = conn.execute("SELECT COUNT(*) FROM certificates WHERE status = 'Revoked';").fetchone()[0]
            pending_cert_reqs = conn.execute("SELECT COUNT(*) FROM certificate_requests WHERE status IN ('Submitted', 'Pending_Approval');").fetchone()[0]
            total_verif_logs = conn.execute("SELECT COUNT(*) FROM certificate_verification_logs;").fetchone()[0]

            # Category breakdown
            cat_rows = conn.execute("""
                SELECT c.name, COUNT(d.id) as doc_count
                FROM document_categories c
                LEFT JOIN documents d ON c.id = d.category_id
                GROUP BY c.id, c.name
                ORDER BY doc_count DESC;
            """).fetchall()
            cat_breakdown = [{"category": r[0], "count": r[1]} for r in cat_rows]

            # Monthly trend placeholder
            monthly_trend = [
                {"month": "2026-08", "issued": 12, "verified": 10},
                {"month": "2026-09", "issued": 28, "verified": 25},
                {"month": "2026-10", "issued": 45, "verified": 40},
                {"month": "2026-11", "issued": max(15, total_certs), "verified": max(10, verified_docs)}
            ]

            return {
                "total_documents": total_docs,
                "active_documents": active_docs,
                "verified_documents": verified_docs,
                "pending_verification": pending_ver,
                "rejected_documents": rejected_docs,
                "requires_correction": correction_docs,
                "expiring_soon_30_days": expiring_30,
                "expired_documents": expired_docs,
                "total_certificates_issued": total_certs,
                "active_certificates": active_certs,
                "revoked_certificates": revoked_certs,
                "pending_certificate_requests": pending_cert_reqs,
                "total_digital_verifications": total_verif_logs,
                "categories_breakdown": cat_breakdown,
                "monthly_issuance_trend": monthly_trend
            }

    @staticmethod
    def get_report_data(report_name: str, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        filters = filters or {}
        with get_db_connection() as conn:
            if report_name == "central_document_register":
                rows = conn.execute("""
                    SELECT d.id, d.document_code, d.title, c.name as category_name, d.owner_type, d.owner_id,
                           d.status, d.verification_status, d.sensitivity_level, d.expiry_date, d.created_at
                    FROM documents d
                    LEFT JOIN document_categories c ON d.category_id = c.id
                    ORDER BY d.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "student_document_register":
                rows = conn.execute("""
                    SELECT d.id, d.document_code, d.title, c.name as category_name, d.owner_id as student_id,
                           s.first_name || ' ' || s.last_name as student_name, d.verification_status, d.expiry_date
                    FROM documents d
                    LEFT JOIN document_categories c ON d.category_id = c.id
                    LEFT JOIN students s ON d.owner_id = s.id
                    WHERE d.owner_type = 'Student'
                    ORDER BY d.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "employee_document_register":
                rows = conn.execute("""
                    SELECT d.id, d.document_code, d.title, c.name as category_name, d.owner_id as employee_id,
                           (e.first_name || ' ' || e.last_name) as employee_name, d.verification_status, d.created_at
                    FROM documents d
                    LEFT JOIN document_categories c ON d.category_id = c.id
                    LEFT JOIN employee_profiles e ON d.owner_id = e.id
                    WHERE d.owner_type = 'Employee'
                    ORDER BY d.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "institutional_compliance_register":
                rows = conn.execute("""
                    SELECT d.id, d.document_code, d.title, c.name as category_name, d.verification_status, d.expiry_date
                    FROM documents d
                    LEFT JOIN document_categories c ON d.category_id = c.id
                    WHERE d.owner_type = 'Institutional'
                    ORDER BY d.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "vendor_contract_register":
                rows = conn.execute("""
                    SELECT d.id, d.document_code, d.title, c.name as category_name, d.owner_id as vendor_id,
                           d.verification_status, d.expiry_date
                    FROM documents d
                    LEFT JOIN document_categories c ON d.category_id = c.id
                    WHERE d.owner_type = 'Vendor'
                    ORDER BY d.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "pending_verification_report":
                rows = conn.execute("""
                    SELECT d.id, d.document_code, d.title, c.name as category_name, d.owner_type, d.owner_id,
                           d.verification_status, d.created_at
                    FROM documents d
                    LEFT JOIN document_categories c ON d.category_id = c.id
                    WHERE d.verification_status IN ('Submitted', 'Pending_Review', 'Under_Verification')
                    ORDER BY d.created_at ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "document_verification_turnaround":
                rows = conn.execute("""
                    SELECT v.verification_code, d.document_code, d.title, (u.first_name || ' ' || u.last_name) as verifier_name,
                           v.status as outcome, d.created_at as submitted_at, v.verified_at
                    FROM document_verifications v
                    JOIN documents d ON v.document_id = d.id
                    LEFT JOIN users u ON v.verifier_user_id = u.id
                    ORDER BY v.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "document_rejection_summary":
                rows = conn.execute("""
                    SELECT d.document_code, d.title, d.owner_type, d.owner_id, v.rejection_reason,
                           v.verified_at, (u.first_name || ' ' || u.last_name) as rejected_by
                    FROM document_verifications v
                    JOIN documents d ON v.document_id = d.id
                    LEFT JOIN users u ON v.verifier_user_id = u.id
                    WHERE v.status = 'Rejected'
                    ORDER BY v.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "document_expiry_tracker":
                rows = conn.execute("""
                    SELECT d.document_code, d.title, c.name as category_name, d.owner_type, d.owner_id,
                           d.expiry_date, d.verification_status
                    FROM documents d
                    LEFT JOIN document_categories c ON d.category_id = c.id
                    WHERE d.expiry_date IS NOT NULL
                    ORDER BY d.expiry_date ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "document_access_audit":
                rows = conn.execute("""
                    SELECT g.id, d.document_code, d.title, (u1.first_name || ' ' || u1.last_name) as granted_to_user, g.granted_to_role,
                           g.access_scope, (u2.first_name || ' ' || u2.last_name) as granted_by, g.valid_until, g.is_revoked
                    FROM document_access_grants g
                    JOIN documents d ON g.document_id = d.id
                    LEFT JOIN users u1 ON g.granted_to_user_id = u1.id
                    LEFT JOIN users u2 ON g.granted_by_user_id = u2.id
                    ORDER BY g.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "certificate_issuance_register":
                rows = conn.execute("""
                    SELECT c.id, c.certificate_number, c.certificate_type, c.recipient_name, c.owner_type,
                           c.owner_id, c.issue_date, c.expiry_date, s.name as signatory_name, c.status
                    FROM certificates c
                    LEFT JOIN certificate_signatories s ON c.signatory_id = s.id
                    ORDER BY c.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "certificate_verification_activity":
                rows = conn.execute("""
                    SELECT l.id, c.certificate_number, l.verification_code, l.verification_result,
                           l.ip_address, l.verified_at
                    FROM certificate_verification_logs l
                    LEFT JOIN certificates c ON l.certificate_id = c.id
                    ORDER BY l.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "certificate_revocation_register":
                rows = conn.execute("""
                    SELECT c.certificate_number, c.certificate_type, c.recipient_name, c.revocation_reason,
                           c.revoked_at, (u.first_name || ' ' || u.last_name) as revoked_by
                    FROM certificates c
                    LEFT JOIN users u ON c.revoked_by_user_id = u.id
                    WHERE c.status = 'Revoked'
                    ORDER BY c.revoked_at DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "certificate_request_backlog":
                rows = conn.execute("""
                    SELECT r.request_code, (u.first_name || ' ' || u.last_name) as requester_name, r.owner_type, r.owner_id,
                           t.name as template_name, r.purpose, r.status, r.requested_at
                    FROM certificate_requests r
                    LEFT JOIN users u ON r.requester_user_id = u.id
                    LEFT JOIN certificate_templates t ON r.template_id = t.id
                    WHERE r.status IN ('Submitted', 'Pending_Approval')
                    ORDER BY r.requested_at ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "signatory_authorization_report":
                rows = conn.execute("""
                    SELECT signatory_code, name, designation, department, permitted_categories,
                           valid_from, valid_until, is_active
                    FROM certificate_signatories
                    ORDER BY id ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "document_retention_schedule":
                rows = conn.execute("""
                    SELECT p.policy_code, p.name as policy_name, c.name as category_name, p.retention_years,
                           p.archival_action, p.legal_hold_supported, p.is_active
                    FROM document_retention_policies p
                    LEFT JOIN document_categories c ON p.category_id = c.id
                    ORDER BY p.id ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "document_disposal_audit":
                rows = conn.execute("""
                    SELECT d.disposal_code, doc.document_code, doc.title, (u1.first_name || ' ' || u1.last_name) as requested_by,
                           (u2.first_name || ' ' || u2.last_name) as approved_by, d.status, d.disposal_method, d.executed_at
                    FROM document_disposal_requests d
                    JOIN documents doc ON d.document_id = doc.id
                    LEFT JOIN users u1 ON d.requested_by_user_id = u1.id
                    LEFT JOIN users u2 ON d.approved_by_user_id = u2.id
                    ORDER BY d.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "maker_checker_sod_compliance_audit":
                rows = conn.execute("""
                    SELECT a.approval_code, d.document_code, d.title, d.sensitivity_level,
                           (u_creator.first_name || ' ' || u_creator.last_name) as creator_name, (u_approver.first_name || ' ' || u_approver.last_name) as approver_name,
                           a.action, a.action_at,
                           CASE WHEN d.created_by_user_id = a.action_by_user_id THEN 'ALERT: Creator Equals Approver' ELSE 'COMPLIANT: Distinct Roles' END as sod_compliance_status
                    FROM document_approvals a
                    JOIN documents d ON a.document_id = d.id
                    LEFT JOIN users u_creator ON d.created_by_user_id = u_creator.id
                    LEFT JOIN users u_approver ON a.action_by_user_id = u_approver.id
                    WHERE a.action != 'Pending'
                    ORDER BY a.action_at DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            else:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown report name '{report_name}'.")
