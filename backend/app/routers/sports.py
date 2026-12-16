"""Sports, Recreation & Facility Booking Management Router.

Milestone: Module 4.13 — Sports, Recreation & Facility Booking Management (Phase 28)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Scheduling, Concurrency-Safe Reservations & Closed-Loop Equipment Control
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.sports_dto import (
    SportsFacilityCreate, SportsFacilityUpdate,
    SportsActivityCreate,
    FacilityClosureCreate,
    SportsFacilityBookingCreate, SportsFacilityBookingAction,
    FacilityCheckinCreate, FacilityCheckoutCreate,
    SportsEquipmentCreate, SportsEquipmentIssuanceCreate, SportsEquipmentReturnAction,
    SportsClubCreate, SportsMembershipCreate,
    SportsTeamCreate, SportsTeamMemberCreate,
    SportsTournamentCreate, TournamentTeamRegistrationCreate,
    TournamentMatchCreate, TournamentMatchScoreUpdate,
    FacilityInspectionCreate
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.sports_service import SportsService

router = APIRouter(prefix="/api/v1/sports", tags=["Sports, Recreation & Facility Booking Management"])


# =============================================================================
# 1. SPORTS FACILITIES MASTER
# =============================================================================

@router.get("/facilities", response_model=List[Dict[str, Any]])
def list_facilities(
    category: Optional[str] = Query(None, description="Outdoor, Indoor, Recreational"),
    facility_type: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    campus_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    is_active: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List sports & recreational facilities."""
    return SportsService.list_facilities(
        category=category,
        facility_type=facility_type,
        status_filter=status_filter,
        campus_id=campus_id,
        hostel_id=hostel_id,
        is_active=is_active,
        limit=limit,
        offset=offset
    )


@router.get("/facilities/{facility_id}")
def get_facility(
    facility_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve details for a specific sports facility."""
    return SportsService.get_facility(facility_id)


@router.post("/facilities", status_code=status.HTTP_201_CREATED)
def create_facility(
    payload: SportsFacilityCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden"))
) -> Dict[str, Any]:
    """Register a new sports facility."""
    return SportsService.create_facility(payload, current_user)


@router.put("/facilities/{facility_id}")
def update_facility(
    facility_id: int,
    payload: SportsFacilityUpdate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden"))
) -> Dict[str, Any]:
    """Update details of a sports facility."""
    return SportsService.update_facility(facility_id, payload, current_user)


# =============================================================================
# 2. SPORTS ACTIVITIES
# =============================================================================

@router.get("/activities", response_model=List[Dict[str, Any]])
def list_activities(
    category: Optional[str] = Query(None),
    required_facility_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List sports activities."""
    return SportsService.list_activities(
        category=category,
        required_facility_type=required_facility_type,
        limit=limit,
        offset=offset
    )


@router.get("/activities/{activity_id}")
def get_activity(
    activity_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get activity by ID."""
    return SportsService.get_activity(activity_id)


@router.post("/activities", status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: SportsActivityCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator"))
) -> Dict[str, Any]:
    """Create a new sports activity."""
    return SportsService.create_activity(payload, current_user)


# =============================================================================
# 3. SCHEDULES, AVAILABILITY & CLOSURES
# =============================================================================

@router.get("/facilities/{facility_id}/schedules")
def list_operating_schedules(
    facility_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Get operating schedules for a facility across days of the week."""
    return SportsService.list_operating_schedules(facility_id)


@router.get("/facilities/{facility_id}/availability")
def get_facility_availability(
    facility_id: int,
    target_date: str = Query(..., description="Date formatted as YYYY-MM-DD"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Check hourly slot availability and closure status for a target date."""
    return SportsService.calculate_facility_availability(facility_id, target_date)


@router.post("/closures", status_code=status.HTTP_201_CREATED)
def create_facility_closure(
    payload: FacilityClosureCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden", "maintenance_supervisor"))
) -> Dict[str, Any]:
    """Schedule a maintenance, weather, or event closure for a facility."""
    return SportsService.create_facility_closure(payload, current_user)


# =============================================================================
# 4. FACILITY BOOKINGS
# =============================================================================

@router.post("/bookings", status_code=status.HTTP_201_CREATED)
def book_facility(
    payload: SportsFacilityBookingCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Book a facility slot. Performs concurrency-safe overlap checking and closure verification."""
    return SportsService.book_facility(payload, current_user)


@router.get("/bookings", response_model=List[Dict[str, Any]])
def list_bookings(
    facility_id: Optional[int] = Query(None),
    facility_name: Optional[str] = Query(None),
    student_id: Optional[int] = Query(None),
    booking_date: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List facility bookings with multi-parameter filtering."""
    return SportsService.list_bookings(
        facility_id=facility_id,
        facility_name=facility_name,
        student_id=student_id,
        booking_date=booking_date,
        status_filter=status_filter,
        limit=limit,
        offset=offset
    )


@router.get("/bookings/{booking_id}")
def get_booking(
    booking_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve details for a specific booking."""
    return SportsService.get_booking(booking_id)


@router.put("/bookings/{booking_id}/action")
def action_booking(
    booking_id: int,
    payload: SportsFacilityBookingAction,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Approve, Reject, Cancel, or Complete a facility booking."""
    return SportsService.action_booking(booking_id, payload, current_user)


# =============================================================================
# 5. FACILITY CHECK-IN & CHECK-OUT
# =============================================================================

@router.post("/checkin", status_code=status.HTTP_201_CREATED)
def checkin_facility(
    payload: FacilityCheckinCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Check in to a booked facility (QR code or manual entry)."""
    return SportsService.checkin_facility(payload, current_user)


@router.post("/checkout/{checkin_id}")
def checkout_facility(
    checkin_id: int,
    payload: FacilityCheckoutCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Check out of a sports facility."""
    return SportsService.checkout_facility(checkin_id, payload, current_user)


# =============================================================================
# 6. EQUIPMENT CATALOG & ISSUANCE/RETURN
# =============================================================================

@router.get("/equipment", response_model=List[Dict[str, Any]])
def list_equipment(
    sport_category: Optional[str] = Query(None),
    condition_status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List sports equipment items in stock."""
    return SportsService.list_equipment(
        sport_category=sport_category,
        condition_status=condition_status,
        limit=limit,
        offset=offset
    )


@router.get("/equipment/{equipment_id}")
def get_equipment(
    equipment_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single equipment item."""
    return SportsService.get_equipment(equipment_id)


@router.post("/equipment", status_code=status.HTTP_201_CREATED)
def create_equipment(
    payload: SportsEquipmentCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden"))
) -> Dict[str, Any]:
    """Register new sports equipment."""
    return SportsService.create_equipment(payload, current_user)


@router.post("/issuances", status_code=status.HTTP_201_CREATED)
def issue_equipment(
    payload: SportsEquipmentIssuanceCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden"))
) -> Dict[str, Any]:
    """Issue sports equipment to a student/member."""
    return SportsService.issue_equipment(payload, current_user)


@router.post("/issuances/{issuance_id}/return")
def return_equipment(
    issuance_id: int,
    payload: SportsEquipmentReturnAction,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Return issued equipment with condition inspection. Enforces SOD: student cannot verify returns."""
    return SportsService.return_equipment(issuance_id, payload, current_user)


@router.get("/issuances", response_model=List[Dict[str, Any]])
def list_issuances(
    student_id: Optional[int] = Query(None),
    equipment_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List equipment issuances and checkout logs."""
    return SportsService.list_issuances(
        student_id=student_id,
        equipment_id=equipment_id,
        status_filter=status_filter
    )


# =============================================================================
# 7. SPORTS CLUBS & MEMBERSHIPS
# =============================================================================

@router.get("/clubs", response_model=List[Dict[str, Any]])
def list_clubs(
    sport_category: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List student sports clubs."""
    return SportsService.list_clubs(
        sport_category=sport_category,
        status_filter=status_filter
    )


@router.get("/clubs/{club_id}")
def get_club(
    club_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get club details with leadership info."""
    return SportsService.get_club(club_id)


@router.post("/clubs", status_code=status.HTTP_201_CREATED)
def create_club(
    payload: SportsClubCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden"))
) -> Dict[str, Any]:
    """Register a new sports club."""
    return SportsService.create_club(payload, current_user)


@router.post("/memberships", status_code=status.HTTP_201_CREATED)
def enroll_membership(
    payload: SportsMembershipCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Enroll a user/student in a sports club."""
    return SportsService.enroll_membership(payload, current_user)


@router.get("/memberships", response_model=List[Dict[str, Any]])
def list_memberships(
    club_id: Optional[int] = Query(None),
    user_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List club memberships."""
    return SportsService.list_memberships(
        club_id=club_id,
        user_id=user_id,
        status_filter=status_filter
    )


# =============================================================================
# 8. SPORTS TEAMS & ROSTERS
# =============================================================================

@router.get("/teams", response_model=List[Dict[str, Any]])
def list_teams(
    sport_type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List sports teams."""
    return SportsService.list_teams(
        sport_type=sport_type,
        category=category,
        hostel_id=hostel_id
    )


@router.get("/teams/{team_id}")
def get_team(
    team_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get team details and player roster."""
    return SportsService.get_team(team_id)


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_team(
    payload: SportsTeamCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Create a new sports team."""
    return SportsService.create_team(payload, current_user)


@router.post("/teams/{team_id}/members", status_code=status.HTTP_201_CREATED)
def add_team_member(
    team_id: int,
    payload: SportsTeamMemberCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Add a player to a team roster."""
    return SportsService.add_team_member(team_id, payload, current_user)


# =============================================================================
# 9. TOURNAMENTS & MATCH SCHEDULING
# =============================================================================

@router.get("/tournaments", response_model=List[Dict[str, Any]])
def list_tournaments(
    sport_type: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List sports tournaments."""
    return SportsService.list_tournaments(
        sport_type=sport_type,
        status_filter=status_filter
    )


@router.get("/tournaments/{tournament_id}")
def get_tournament(
    tournament_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get tournament details, registered teams, and match fixtures."""
    return SportsService.get_tournament(tournament_id)


@router.post("/tournaments", status_code=status.HTTP_201_CREATED)
def create_tournament(
    payload: SportsTournamentCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden"))
) -> Dict[str, Any]:
    """Create a new tournament."""
    return SportsService.create_tournament(payload, current_user)


@router.post("/tournaments/{tournament_id}/register", status_code=status.HTTP_201_CREATED)
def register_tournament_team(
    tournament_id: int,
    payload: TournamentTeamRegistrationCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Register a team for a tournament."""
    return SportsService.register_tournament_team(tournament_id, payload, current_user)


@router.post("/matches", status_code=status.HTTP_201_CREATED)
def create_tournament_match(
    payload: TournamentMatchCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator"))
) -> Dict[str, Any]:
    """Create a match fixture within a tournament."""
    return SportsService.create_tournament_match(payload, current_user)


@router.put("/matches/{match_id}/score")
def update_match_score(
    match_id: int,
    payload: TournamentMatchScoreUpdate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator"))
) -> Dict[str, Any]:
    """Record match score, outcome, and declare winner."""
    return SportsService.update_match_score(match_id, payload, current_user)


# =============================================================================
# 10. FACILITY INSPECTIONS
# =============================================================================

@router.post("/inspections", status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: FacilityInspectionCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden", "maintenance_supervisor"))
) -> Dict[str, Any]:
    """Submit a facility inspection log. Auto-creates closure if closure_recommended is True."""
    return SportsService.create_inspection(payload, current_user)


@router.get("/inspections", response_model=List[Dict[str, Any]])
def list_inspections(
    facility_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List facility inspection records."""
    return SportsService.list_inspections(
        facility_id=facility_id,
        limit=limit,
        offset=offset
    )


# =============================================================================
# 11. DASHBOARDS & OPERATIONAL REPORTS
# =============================================================================

@router.get("/dashboard/metrics")
def get_sports_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get operational dashboard metrics for sports and recreational facilities."""
    return SportsService.get_sports_dashboard_metrics()


@router.get("/reports/{report_name}")
def get_sports_report(
    report_name: str,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "sports_coordinator", "warden"))
) -> List[Dict[str, Any]]:
    """Generate one of the 20 sports & facility operational reports."""
    return SportsService.get_sports_report_data(report_name)
