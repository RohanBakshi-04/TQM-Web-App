"""REST API Router for Multi-Institution, Multi-Campus & Multi-Hostel Management.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 Zero Defects - Multi-Tenant Isolation & Hierarchical Data Integrity.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from backend.app.database.connection import get_db_connection
from backend.app.models.multi_tenant_dto import (
    CampusCreateExt,
    CampusResponseExt,
    CampusUpdateExt,
    ComparativeAnalyticsResponse,
    HierarchyNodeResponse,
    HostelCreateExt,
    HostelResponseExt,
    InstitutionCreate,
    InstitutionResponseExt,
    InstitutionStatusUpdate,
    InstitutionUpdateExt,
    InstitutionalDocumentCreate,
    InstitutionalDocumentResponse,
    InstitutionalTransferCreate,
    InstitutionalTransferResponse,
    InstitutionalTransferReview,
    LifecycleReadinessCheckResponse,
)
from backend.app.services.auth_dependencies import get_current_user, require_permissions
from backend.app.services.multi_tenant_service import MultiTenantService

tenancy_router = APIRouter(prefix="/api/v1/tenancy", tags=["Multi-Institution & Campus Governance"])


# =============================================================
# 1. TENANT CONTEXT RESOLUTION
# =============================================================

@tenancy_router.get("/context", summary="Resolve Authenticated User Tenant Context")
def get_user_tenant_context(
    x_institution_id: Optional[int] = Header(None, alias="X-Institution-ID"),
    x_campus_id: Optional[int] = Header(None, alias="X-Campus-ID"),
    x_hostel_id: Optional[int] = Header(None, alias="X-Hostel-ID"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Resolve active tenant operational boundary, validating that user has access to requested scopes."""
    try:
        return MultiTenantService.resolve_tenant_context(
            conn=conn,
            user=current_user,
            requested_institution_id=x_institution_id,
            requested_campus_id=x_campus_id,
            requested_hostel_id=x_hostel_id,
        )
    finally:
        conn.close()


# =============================================================
# 2. MULTI-INSTITUTION MANAGEMENT
# =============================================================

@tenancy_router.get("/institutions", response_model=List[InstitutionResponseExt], summary="List All Educational Institutions")
def list_institutions(
    status: Optional[str] = Query(None, description="Filter by status (Active, Suspended, Archived)"),
    search: Optional[str] = Query(None, description="Search by name, code, or legal name"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Retrieve all institutions with real-time aggregated campus, hostel, bed, and occupancy statistics."""
    try:
        return MultiTenantService.list_institutions(conn, status_filter=status, search=search)
    finally:
        conn.close()


@tenancy_router.get("/institutions/{institution_id}", response_model=InstitutionResponseExt, summary="Get Institution Profile by ID")
def get_institution_by_id(
    institution_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Fetch complete institutional details and metrics."""
    try:
        # Enforce tenant isolation: user must have access to requested institution
        MultiTenantService.resolve_tenant_context(conn, current_user, requested_institution_id=institution_id)
        return MultiTenantService.get_institution_by_id(conn, institution_id)
    finally:
        conn.close()


@tenancy_router.post("/institutions", response_model=InstitutionResponseExt, status_code=status.HTTP_201_CREATED, summary="Onboard / Register New Institution")
def create_institution(
    payload: InstitutionCreate,
    current_user: Dict[str, Any] = Depends(require_permissions("institution:create", "admin:access")),
    conn=Depends(get_db_connection),
):
    """Onboard a new educational institution with Poka-Yoke code validation."""
    try:
        return MultiTenantService.create_institution(conn, payload, current_user["id"])
    finally:
        conn.close()


@tenancy_router.put("/institutions/{institution_id}", response_model=InstitutionResponseExt, summary="Update Institution Profile")
def update_institution(
    institution_id: int,
    payload: InstitutionUpdateExt,
    current_user: Dict[str, Any] = Depends(require_permissions("institution:update", "admin:access")),
    conn=Depends(get_db_connection),
):
    """Update institutional parameters and branding."""
    try:
        MultiTenantService.resolve_tenant_context(conn, current_user, requested_institution_id=institution_id)
        return MultiTenantService.update_institution(conn, institution_id, payload, current_user["id"])
    finally:
        conn.close()


@tenancy_router.patch("/institutions/{institution_id}/status", response_model=InstitutionResponseExt, summary="Update Institution Lifecycle Status")
def update_institution_status(
    institution_id: int,
    payload: InstitutionStatusUpdate,
    current_user: Dict[str, Any] = Depends(require_permissions("institution:status", "admin:access")),
    conn=Depends(get_db_connection),
):
    """Activate, suspend, or archive an institution with automated pre-flight readiness checks."""
    try:
        return MultiTenantService.update_institution_status(conn, institution_id, payload, current_user["id"])
    finally:
        conn.close()


@tenancy_router.get("/institutions/{institution_id}/readiness", response_model=LifecycleReadinessCheckResponse, summary="Pre-Flight Deactivation Readiness Check")
def check_institution_readiness(
    institution_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Audit active students, room allocations, unpaid dues, and open grievances before suspension."""
    try:
        return MultiTenantService.check_lifecycle_readiness(conn, "institution", institution_id)
    finally:
        conn.close()


# =============================================================
# 3. MULTI-CAMPUS MANAGEMENT
# =============================================================

@tenancy_router.get("/campuses", response_model=List[CampusResponseExt], summary="List Campuses Scoped to Institution")
def list_campuses(
    institution_id: Optional[int] = Query(None, description="Filter by parent institution ID"),
    operating_status: Optional[str] = Query(None, description="Active, Inactive, Maintenance"),
    search: Optional[str] = Query(None, description="Search campus name or code"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Retrieve campuses with capacity rollups and active administrator metadata."""
    try:
        return MultiTenantService.list_campuses(conn, institution_id=institution_id, operating_status=operating_status, search=search)
    finally:
        conn.close()


@tenancy_router.get("/campuses/{campus_id}", response_model=CampusResponseExt, summary="Get Campus Profile by ID")
def get_campus_by_id(
    campus_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Fetch single campus with full capacity metrics."""
    try:
        MultiTenantService.resolve_tenant_context(conn, current_user, requested_campus_id=campus_id)
        return MultiTenantService.get_campus_by_id(conn, campus_id)
    finally:
        conn.close()


@tenancy_router.post("/campuses", response_model=CampusResponseExt, status_code=status.HTTP_201_CREATED, summary="Create New Campus under Institution")
def create_campus(
    payload: CampusCreateExt,
    current_user: Dict[str, Any] = Depends(require_permissions("campus:create", "admin:access")),
    conn=Depends(get_db_connection),
):
    """Create new campus explicitly linked to an existing institution."""
    try:
        MultiTenantService.resolve_tenant_context(conn, current_user, requested_institution_id=payload.institution_id)
        return MultiTenantService.create_campus(conn, payload, current_user["id"])
    finally:
        conn.close()


# =============================================================
# 4. MULTI-HOSTEL MANAGEMENT
# =============================================================

@tenancy_router.get("/hostels", response_model=List[HostelResponseExt], summary="List Hostels with Tenancy Scopes")
def list_hostels(
    institution_id: Optional[int] = Query(None, description="Parent institution ID"),
    campus_id: Optional[int] = Query(None, description="Parent campus ID"),
    category: Optional[str] = Query(None, description="Hostel category (General, Executive, AC)"),
    hostel_type: Optional[str] = Query(None, description="Boys, Girls, Co-Ed, Staff, Guest"),
    search: Optional[str] = Query(None, description="Search hostel name or code"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """List hostels with verified parent institution and campus links."""
    try:
        return MultiTenantService.list_hostels(
            conn,
            institution_id=institution_id,
            campus_id=campus_id,
            category=category,
            hostel_type=hostel_type,
            search=search,
        )
    finally:
        conn.close()


@tenancy_router.get("/hostels/{hostel_id}", response_model=HostelResponseExt, summary="Get Hostel Profile by ID")
def get_hostel_by_id(
    hostel_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Fetch single hostel profile with capacity and assigned leadership."""
    try:
        MultiTenantService.resolve_tenant_context(conn, current_user, requested_hostel_id=hostel_id)
        return MultiTenantService.get_hostel_by_id(conn, hostel_id)
    finally:
        conn.close()


@tenancy_router.post("/hostels", response_model=HostelResponseExt, status_code=status.HTTP_201_CREATED, summary="Create New Hostel Facility")
def create_hostel(
    payload: HostelCreateExt,
    current_user: Dict[str, Any] = Depends(require_permissions("hostel:create", "admin:access")),
    conn=Depends(get_db_connection),
):
    """Register new residential facility with parent campus & institution validation."""
    try:
        MultiTenantService.resolve_tenant_context(conn, current_user, requested_institution_id=payload.institution_id, requested_campus_id=payload.campus_id)
        return MultiTenantService.create_hostel(conn, payload, current_user["id"])
    finally:
        conn.close()


# =============================================================
# 5. 7-TIER HIERARCHICAL INFRASTRUCTURE ENGINE
# =============================================================

@tenancy_router.get("/hierarchy", response_model=List[HierarchyNodeResponse], summary="Get Complete 7-Tier Infrastructure Tree")
def get_hierarchy_tree(
    institution_id: Optional[int] = Query(None, description="Optional institution filter"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Construct complete hierarchical infrastructure tree:
    Institution -> Campus -> Hostel -> Building -> Floor -> Room -> Bed.
    """
    try:
        if institution_id:
            MultiTenantService.resolve_tenant_context(conn, current_user, requested_institution_id=institution_id)
        return MultiTenantService.get_hierarchy_tree(conn, institution_id=institution_id)
    finally:
        conn.close()


# =============================================================
# 6. CAMPUS & HOSTEL TRANSFERS
# =============================================================

@tenancy_router.post("/transfers", response_model=InstitutionalTransferResponse, status_code=status.HTTP_201_CREATED, summary="Initiate Student or Staff Transfer")
def initiate_transfer(
    payload: InstitutionalTransferCreate,
    current_user: Dict[str, Any] = Depends(require_permissions("transfer:create", "admin:access", "warden:access")),
    conn=Depends(get_db_connection),
):
    """Initiate student or staff transfer with 10-step institutional validation."""
    try:
        return MultiTenantService.initiate_transfer(conn, payload, current_user["id"])
    finally:
        conn.close()


@tenancy_router.get("/transfers", response_model=List[InstitutionalTransferResponse], summary="List Transfers")
def list_transfers(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    transfer_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """List transfers across institutions, campuses, and hostels."""
    try:
        return MultiTenantService.list_transfers(conn, student_id=student_id, status_filter=status, transfer_type=transfer_type)
    finally:
        conn.close()


@tenancy_router.post("/transfers/{transfer_id}/review", response_model=InstitutionalTransferResponse, summary="Approve or Reject Transfer")
def review_transfer(
    transfer_id: int,
    payload: InstitutionalTransferReview,
    current_user: Dict[str, Any] = Depends(require_permissions("transfer:approve", "admin:access")),
    conn=Depends(get_db_connection),
):
    """Approve or reject transfer. Upon approval, atomically updates room allocations and student tenancy."""
    try:
        return MultiTenantService.review_transfer(conn, transfer_id, payload, current_user["id"])
    finally:
        conn.close()


# =============================================================
# 7. MULTI-INSTITUTION DOCUMENT MANAGEMENT
# =============================================================

@tenancy_router.post("/documents", response_model=InstitutionalDocumentResponse, status_code=status.HTTP_201_CREATED, summary="Upload Institutional Compliance Document")
def create_document(
    payload: InstitutionalDocumentCreate,
    current_user: Dict[str, Any] = Depends(require_permissions("document:create", "admin:access")),
    conn=Depends(get_db_connection),
):
    """Upload and version institutional compliance document (Fire safety, approvals, policies)."""
    try:
        MultiTenantService.resolve_tenant_context(conn, current_user, requested_institution_id=payload.institution_id)
        return MultiTenantService.create_document(conn, payload, current_user["id"])
    finally:
        conn.close()


@tenancy_router.get("/documents", response_model=List[InstitutionalDocumentResponse], summary="List Documents Scoped by Tenancy")
def list_documents(
    institution_id: Optional[int] = Query(None),
    campus_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    doc_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Retrieve compliance documents scoped by institution, campus, or hostel."""
    try:
        return MultiTenantService.list_documents(conn, institution_id=institution_id, campus_id=campus_id, hostel_id=hostel_id, doc_type=doc_type)
    finally:
        conn.close()


# =============================================================
# 8. CONFIGURATION INHERITANCE CASCADE
# =============================================================

@tenancy_router.get("/config/effective", summary="Resolve Effective Configuration via Inheritance Cascade")
def get_effective_config(
    scope_type: str = Query(..., description="hostel, campus, institution, global"),
    scope_id: int = Query(..., description="Entity ID for scope"),
    config_key: str = Query(..., description="Configuration key to lookup"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Resolve effective configuration traversing Hostel -> Campus -> Institution -> Global."""
    try:
        return MultiTenantService.get_effective_config(conn, scope_type=scope_type, scope_id=scope_id, config_key=config_key)
    finally:
        conn.close()


# =============================================================
# 9. COMPARATIVE ANALYTICS ENGINE
# =============================================================

@tenancy_router.get("/analytics/comparative", response_model=ComparativeAnalyticsResponse, summary="Side-by-Side Comparative Analytics")
def get_comparative_analytics(
    entity_type: str = Query(..., description="institution, campus, or hostel"),
    entity_ids: Optional[str] = Query(None, description="Comma-separated IDs (e.g. '1,2')"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    conn=Depends(get_db_connection),
):
    """Generate comparative performance matrix across capacity, occupancy, fee recovery, and complaints."""
    try:
        id_list = [int(x.strip()) for x in entity_ids.split(",") if x.strip().isdigit()] if entity_ids else None
        return MultiTenantService.get_comparative_analytics(conn, entity_type=entity_type, entity_ids=id_list)
    finally:
        conn.close()
