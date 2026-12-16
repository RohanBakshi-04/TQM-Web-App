"""Sports, Recreation and Facility Booking Management DTOs.

Milestone: Module 4.13 — Sports, Recreation & Facility Booking Management (Phase 28)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Scheduling, Concurrency-Safe Reservations & Closed-Loop Equipment Control
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# 1. SPORTS & RECREATIONAL FACILITIES
# =============================================================================

class SportsFacilityCreate(BaseModel):
    facility_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    category: str = Field(..., description="Outdoor, Indoor, Recreational")
    facility_type: str = Field(..., min_length=3, max_length=100)
    campus_id: Optional[int] = Field(None, gt=0)
    hostel_id: Optional[int] = Field(None, gt=0)
    building_id: Optional[int] = Field(None, gt=0)
    room_id: Optional[int] = Field(None, gt=0)
    location_description: Optional[str] = Field("", max_length=255)
    capacity: int = Field(20, gt=0)
    operating_hours: str = Field("06:00 - 22:00", max_length=100)
    booking_policy: Optional[str] = Field("Advance booking allowed up to 7 days, max 2 hours per session.", max_length=500)
    hourly_rate_paise: int = Field(0, ge=0)
    requires_supervision: bool = Field(False)
    rules_and_regulations: Optional[str] = Field("", max_length=1000)
    accessibility_info: Optional[str] = Field("Wheelchair accessible ground floor entry.", max_length=255)
    status: str = Field("Available", description="Available, Partially_Available, Reserved, Occupied, Under_Maintenance, Temporarily_Closed, Restricted")
    is_active: bool = Field(True)


class SportsFacilityUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    facility_type: Optional[str] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    location_description: Optional[str] = None
    capacity: Optional[int] = None
    operating_hours: Optional[str] = None
    booking_policy: Optional[str] = None
    hourly_rate_paise: Optional[int] = None
    requires_supervision: Optional[bool] = None
    rules_and_regulations: Optional[str] = None
    accessibility_info: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None


class SportsFacilityResponse(BaseModel):
    id: int
    facility_code: str
    name: str
    category: str
    facility_type: str
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    building_id: Optional[int] = None
    room_id: Optional[int] = None
    location_description: Optional[str] = ""
    capacity: int
    operating_hours: str
    booking_policy: Optional[str] = ""
    hourly_rate_paise: int
    requires_supervision: bool
    rules_and_regulations: Optional[str] = ""
    accessibility_info: Optional[str] = ""
    status: str
    is_active: bool
    created_at: str
    updated_at: str


# =============================================================================
# 2. SPORTS ACTIVITIES
# =============================================================================

class SportsActivityCreate(BaseModel):
    activity_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    category: str = Field("Competitive_Sport", description="Competitive_Sport, Recreation, Fitness_Training, Esports_Indoor_Game, Workshop_Coaching")
    required_facility_type: str = Field(..., min_length=3, max_length=100)
    min_participants: int = Field(1, ge=1)
    max_participants: int = Field(22, ge=1)
    expected_duration_minutes: int = Field(60, gt=0)
    required_equipment: Optional[str] = Field("", max_length=500)
    applicable_user_categories: str = Field("All", max_length=100)
    supervision_required: bool = Field(False)
    booking_rules: Optional[str] = Field("", max_length=500)
    is_active: bool = Field(True)


class SportsActivityUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    required_facility_type: Optional[str] = None
    min_participants: Optional[int] = None
    max_participants: Optional[int] = None
    expected_duration_minutes: Optional[int] = None
    required_equipment: Optional[str] = None
    applicable_user_categories: Optional[str] = None
    supervision_required: Optional[bool] = None
    booking_rules: Optional[str] = None
    is_active: Optional[bool] = None


class SportsActivityResponse(BaseModel):
    id: int
    activity_code: str
    name: str
    category: str
    required_facility_type: str
    min_participants: int
    max_participants: int
    expected_duration_minutes: int
    required_equipment: Optional[str] = ""
    applicable_user_categories: str
    supervision_required: bool
    booking_rules: Optional[str] = ""
    is_active: bool
    created_at: str
    updated_at: str


# =============================================================================
# 3. FACILITY OPERATING SCHEDULES & CLOSURES
# =============================================================================

class FacilityOperatingScheduleCreate(BaseModel):
    facility_id: int = Field(..., gt=0)
    day_of_week: int = Field(..., ge=0, le=6, description="0=Monday, 6=Sunday")
    open_time: str = Field("06:00", description="HH:MM")
    close_time: str = Field("22:00", description="HH:MM")
    slot_duration_minutes: int = Field(60, gt=0)
    is_operational: bool = Field(True)


class FacilityOperatingScheduleResponse(BaseModel):
    id: int
    facility_id: int
    day_of_week: int
    open_time: str
    close_time: str
    slot_duration_minutes: int
    is_operational: bool
    created_at: str


class FacilityClosureCreate(BaseModel):
    facility_id: int = Field(..., gt=0)
    closure_code: Optional[str] = None
    closure_type: str = Field("Maintenance", description="Maintenance, Holiday, Tournament, Institutional_Event, Weather_Rain, Emergency_Repair, Other")
    title: str = Field(..., min_length=3, max_length=150)
    reason: str = Field(..., min_length=3, max_length=500)
    start_time: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    end_time: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    maintenance_task_id: Optional[int] = Field(None, gt=0)


class FacilityClosureResponse(BaseModel):
    id: int
    facility_id: int
    closure_code: str
    closure_type: str
    title: str
    reason: str
    start_time: str
    end_time: str
    maintenance_task_id: Optional[int] = None
    blocked_by_user_id: Optional[int] = None
    created_at: str


class SlotAvailabilityItem(BaseModel):
    start_slot: str
    end_slot: str
    is_available: bool
    status: str
    reason: Optional[str] = None


class FacilityAvailabilityResponse(BaseModel):
    facility_id: int
    facility_name: str
    date: str
    day_of_week: int
    operating_hours: str
    is_open: bool
    slots: List[SlotAvailabilityItem] = Field(default_factory=list)


# =============================================================================
# 4. FACILITY BOOKINGS & RESERVATIONS
# =============================================================================

class SportsFacilityBookingCreate(BaseModel):
    facility_id: Optional[int] = Field(None, gt=0)
    facility_name: Optional[str] = None
    activity_id: Optional[int] = Field(None, gt=0)
    student_id: Optional[int] = Field(None, gt=0)
    employee_id: Optional[int] = Field(None, gt=0)
    booking_date: str = Field(..., description="YYYY-MM-DD")
    start_slot: str = Field(..., description="HH:MM e.g. 10:00")
    end_slot: str = Field(..., description="HH:MM e.g. 11:00")
    player_count: int = Field(1, ge=1)
    purpose: Optional[str] = Field("Recreational match", max_length=255)
    special_requirements: Optional[str] = Field("", max_length=255)


class SportsFacilityBookingAction(BaseModel):
    status: str = Field(..., description="Approved, Rejected, Cancelled, Confirmed, Checked_In, Completed, No_Show")
    remarks: Optional[str] = Field("", max_length=255)


class SportsFacilityBookingResponse(BaseModel):
    id: int
    booking_code: str
    facility_id: Optional[int] = None
    facility_name: str
    activity_id: Optional[int] = None
    student_id: Optional[int] = None
    employee_id: Optional[int] = None
    user_id: Optional[int] = None
    booking_date: str
    start_slot: str
    end_slot: str
    player_count: int
    purpose: Optional[str] = ""
    special_requirements: Optional[str] = ""
    status: str
    approved_by_user_id: Optional[int] = None
    approval_notes: Optional[str] = ""
    rejection_reason: Optional[str] = ""
    cancelled_reason: Optional[str] = ""
    total_amount_paise: int
    payment_status: str
    created_at: str
    updated_at: Optional[str] = None
    student_name: Optional[str] = None


# =============================================================================
# 5. FACILITY CHECK-IN & CHECKOUT
# =============================================================================

class FacilityCheckinCreate(BaseModel):
    booking_id: int = Field(..., gt=0)
    participant_count: int = Field(1, ge=1)
    verification_method: str = Field("Manual", description="Manual, QR_Code, Staff_Verified")
    remarks: Optional[str] = Field("", max_length=255)


class FacilityCheckoutCreate(BaseModel):
    remarks: Optional[str] = Field("", max_length=255)


class FacilityCheckinResponse(BaseModel):
    id: int
    booking_id: int
    user_id: int
    actual_checkin_time: str
    actual_checkout_time: Optional[str] = None
    participant_count: int
    verification_method: str
    verified_by_staff_id: Optional[int] = None
    remarks: Optional[str] = ""


# =============================================================================
# 6. SPORTS EQUIPMENT & ISSUANCE / RETURN
# =============================================================================

class SportsEquipmentCreate(BaseModel):
    equipment_code: Optional[str] = None
    name: str = Field(..., min_length=2, max_length=150)
    sport_category: str = Field(..., min_length=2, max_length=100)
    facility_id: Optional[int] = Field(None, gt=0)
    asset_id: Optional[int] = Field(None, gt=0)
    inventory_item_id: Optional[int] = Field(None, gt=0)
    total_quantity: int = Field(..., ge=0)
    available_quantity: int = Field(..., ge=0)
    condition_status: str = Field("Good", description="Good, Fair, Damaged, Under_Repair, Decommissioned")
    unit_cost_paise: int = Field(0, ge=0)
    hourly_rental_paise: int = Field(0, ge=0)
    manufacturer: Optional[str] = Field("", max_length=150)


class SportsEquipmentUpdate(BaseModel):
    name: Optional[str] = None
    sport_category: Optional[str] = None
    total_quantity: Optional[int] = None
    available_quantity: Optional[int] = None
    condition_status: Optional[str] = None
    unit_cost_paise: Optional[int] = None
    hourly_rental_paise: Optional[int] = None
    is_active: Optional[bool] = None


class SportsEquipmentResponse(BaseModel):
    id: int
    equipment_code: str
    name: str
    sport_category: str
    facility_id: Optional[int] = None
    asset_id: Optional[int] = None
    inventory_item_id: Optional[int] = None
    total_quantity: int
    available_quantity: int
    condition_status: str
    unit_cost_paise: int
    hourly_rental_paise: int
    manufacturer: Optional[str] = ""
    is_active: bool
    created_at: str
    updated_at: Optional[str] = None


class SportsEquipmentIssuanceCreate(BaseModel):
    equipment_id: int = Field(..., gt=0)
    student_id: Optional[int] = Field(None, gt=0)
    employee_id: Optional[int] = Field(None, gt=0)
    booking_id: Optional[int] = Field(None, gt=0)
    quantity: int = Field(1, gt=0)
    expected_return_at: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    condition_at_issue: str = Field("Good", description="Good, Fair")


class SportsEquipmentReturnAction(BaseModel):
    return_condition: str = Field("Good", description="Good, Fair, Damaged, Lost")
    damage_notes: Optional[str] = Field("", max_length=500)
    penalty_fine_paise: int = Field(0, ge=0)


class SportsEquipmentIssuanceResponse(BaseModel):
    id: int
    issue_code: str
    equipment_id: int
    equipment_name: Optional[str] = None
    student_id: Optional[int] = None
    employee_id: Optional[int] = None
    booking_id: Optional[int] = None
    quantity: int
    issued_at: str
    expected_return_at: str
    returned_at: Optional[str] = None
    condition_at_issue: str
    return_condition: Optional[str] = None
    damage_notes: Optional[str] = ""
    penalty_fine_paise: int
    issued_by: int
    verified_by_staff_id: Optional[int] = None
    status: str


# =============================================================================
# 7. SPORTS CLUBS & MEMBERSHIPS
# =============================================================================

class SportsClubCreate(BaseModel):
    club_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    sport_category: str = Field(..., min_length=2, max_length=100)
    faculty_advisor_id: Optional[int] = Field(None, gt=0)
    president_student_id: Optional[int] = Field(None, gt=0)
    description: Optional[str] = Field("", max_length=1000)
    membership_fee_paise: int = Field(0, ge=0)


class SportsClubUpdate(BaseModel):
    name: Optional[str] = None
    sport_category: Optional[str] = None
    faculty_advisor_id: Optional[int] = None
    president_student_id: Optional[int] = None
    description: Optional[str] = None
    membership_fee_paise: Optional[int] = None
    status: Optional[str] = None


class SportsClubResponse(BaseModel):
    id: int
    club_code: str
    name: str
    sport_category: str
    faculty_advisor_id: Optional[int] = None
    president_student_id: Optional[int] = None
    description: Optional[str] = ""
    membership_fee_paise: int
    status: str
    member_count: Optional[int] = 0
    created_at: str
    updated_at: str


class SportsMembershipCreate(BaseModel):
    club_id: int = Field(..., gt=0)
    user_id: Optional[int] = Field(None, gt=0)
    student_id: Optional[int] = Field(None, gt=0)
    employee_id: Optional[int] = Field(None, gt=0)
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: str = Field(..., description="YYYY-MM-DD")
    membership_fee_paid_paise: int = Field(0, ge=0)


class SportsMembershipAction(BaseModel):
    status: str = Field(..., description="Active, Suspended, Expired, Cancelled")


class SportsMembershipResponse(BaseModel):
    id: int
    membership_number: str
    club_id: int
    club_name: Optional[str] = None
    user_id: int
    student_id: Optional[int] = None
    employee_id: Optional[int] = None
    start_date: str
    end_date: str
    status: str
    membership_fee_paid_paise: int
    approved_by_user_id: Optional[int] = None
    created_at: str
    updated_at: str
    member_name: Optional[str] = None


# =============================================================================
# 8. SPORTS TEAMS & ROSTERS
# =============================================================================

class SportsTeamCreate(BaseModel):
    team_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    sport_type: str = Field(..., min_length=2, max_length=100)
    category: str = Field("Inter_Hostel", description="Inter_Hostel, Institutional, Intramural, Club")
    hostel_id: Optional[int] = Field(None, gt=0)
    captain_student_id: Optional[int] = Field(None, gt=0)
    coach_employee_id: Optional[int] = Field(None, gt=0)


class SportsTeamUpdate(BaseModel):
    name: Optional[str] = None
    sport_type: Optional[str] = None
    category: Optional[str] = None
    hostel_id: Optional[int] = None
    captain_student_id: Optional[int] = None
    coach_employee_id: Optional[int] = None
    status: Optional[str] = None


class SportsTeamMemberCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    jersey_number: Optional[int] = Field(None, ge=1, le=99)
    position_name: Optional[str] = Field("Player", max_length=100)
    role: str = Field("Player", description="Captain, Vice_Captain, Player, Substitute, Reserve")


class SportsTeamMemberResponse(BaseModel):
    id: int
    team_id: int
    student_id: int
    student_name: Optional[str] = None
    jersey_number: Optional[int] = None
    position_name: Optional[str] = "Player"
    role: str
    status: str
    joined_date: str


class SportsTeamResponse(BaseModel):
    id: int
    team_code: str
    name: str
    sport_type: str
    category: str
    hostel_id: Optional[int] = None
    captain_student_id: Optional[int] = None
    captain_name: Optional[str] = None
    coach_employee_id: Optional[int] = None
    status: str
    created_at: str
    updated_at: str
    members: List[SportsTeamMemberResponse] = Field(default_factory=list)


# =============================================================================
# 9. SPORTS TOURNAMENTS & MATCHES
# =============================================================================

class SportsTournamentCreate(BaseModel):
    tournament_code: str = Field(..., min_length=3, max_length=50)
    title: str = Field(..., min_length=3, max_length=150)
    sport_type: str = Field(..., min_length=2, max_length=100)
    format: str = Field("Knockout", description="Knockout, League, Round_Robin, Custom")
    venue_facility_id: Optional[int] = Field(None, gt=0)
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: str = Field(..., description="YYYY-MM-DD")
    registration_deadline: str = Field(..., description="YYYY-MM-DD")
    max_teams: int = Field(8, ge=2, le=64)
    entry_fee_paise: int = Field(0, ge=0)
    rules_summary: Optional[str] = Field("", max_length=1000)


class SportsTournamentUpdate(BaseModel):
    title: Optional[str] = None
    format: Optional[str] = None
    venue_facility_id: Optional[int] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    registration_deadline: Optional[str] = None
    max_teams: Optional[int] = None
    status: Optional[str] = None
    winner_team_id: Optional[int] = None
    runner_up_team_id: Optional[int] = None
    rules_summary: Optional[str] = None


class TournamentTeamRegistrationCreate(BaseModel):
    team_id: int = Field(..., gt=0)


class TournamentTeamRegistrationResponse(BaseModel):
    id: int
    tournament_id: int
    team_id: int
    team_name: Optional[str] = None
    status: str
    registered_at: str


class TournamentMatchCreate(BaseModel):
    tournament_id: int = Field(..., gt=0)
    round_name: str = Field("Round 1", max_length=100)
    match_date: str = Field(..., description="YYYY-MM-DD")
    match_time: str = Field("16:00", description="HH:MM")
    venue_facility_id: Optional[int] = Field(None, gt=0)
    team1_id: int = Field(..., gt=0)
    team2_id: int = Field(..., gt=0)
    referee_name: Optional[str] = Field("", max_length=100)


class TournamentMatchScoreUpdate(BaseModel):
    score_team1: str = Field(..., min_length=1, max_length=50)
    score_team2: str = Field(..., min_length=1, max_length=50)
    winner_team_id: Optional[int] = Field(None, gt=0)
    match_status: str = Field("Completed", description="Scheduled, In_Progress, Completed, Postponed, Cancelled, Walkover")
    match_notes: Optional[str] = Field("", max_length=500)


class TournamentMatchResponse(BaseModel):
    id: int
    match_code: str
    tournament_id: int
    round_name: str
    match_date: str
    match_time: str
    venue_facility_id: Optional[int] = None
    venue_name: Optional[str] = None
    team1_id: int
    team1_name: Optional[str] = None
    team2_id: int
    team2_name: Optional[str] = None
    score_team1: Optional[str] = ""
    score_team2: Optional[str] = ""
    winner_team_id: Optional[int] = None
    winner_team_name: Optional[str] = None
    match_status: str
    referee_name: Optional[str] = ""
    verified_by_user_id: Optional[int] = None
    match_notes: Optional[str] = ""
    created_at: str
    updated_at: str


class SportsTournamentResponse(BaseModel):
    id: int
    tournament_code: str
    title: str
    sport_type: str
    format: str
    venue_facility_id: Optional[int] = None
    venue_name: Optional[str] = None
    start_date: str
    end_date: str
    registration_deadline: str
    max_teams: int
    status: str
    winner_team_id: Optional[int] = None
    runner_up_team_id: Optional[int] = None
    entry_fee_paise: int
    rules_summary: Optional[str] = ""
    created_by_user_id: Optional[int] = None
    created_at: str
    updated_at: str
    registered_teams: List[TournamentTeamRegistrationResponse] = Field(default_factory=list)
    matches: List[TournamentMatchResponse] = Field(default_factory=list)


# =============================================================================
# 10. FACILITY INSPECTIONS
# =============================================================================

class FacilityInspectionCreate(BaseModel):
    facility_id: int = Field(..., gt=0)
    inspection_date: str = Field(..., description="YYYY-MM-DD")
    cleanliness_rating: int = Field(..., ge=1, le=5)
    equipment_condition_rating: int = Field(..., ge=1, le=5)
    surface_condition_rating: int = Field(..., ge=1, le=5)
    defects_observed: Optional[str] = Field("", max_length=1000)
    maintenance_task_id: Optional[int] = Field(None, gt=0)
    closure_recommended: bool = Field(False)
    action_taken: Optional[str] = Field("", max_length=500)


class FacilityInspectionResponse(BaseModel):
    id: int
    inspection_code: str
    facility_id: int
    facility_name: Optional[str] = None
    inspector_user_id: int
    inspector_name: Optional[str] = None
    inspection_date: str
    cleanliness_rating: int
    equipment_condition_rating: int
    surface_condition_rating: int
    defects_observed: Optional[str] = ""
    maintenance_task_id: Optional[int] = None
    closure_recommended: bool
    action_taken: Optional[str] = ""
    created_at: str


# =============================================================================
# 11. DASHBOARD METRICS
# =============================================================================

class SportsDashboardMetricsResponse(BaseModel):
    total_facilities: int
    available_facilities: int
    partially_available_facilities: int
    facilities_under_maintenance: int
    today_bookings_count: int
    upcoming_bookings_count: int
    pending_approvals_count: int
    active_sports_clubs: int
    total_active_members: int
    total_teams_registered: int
    active_tournaments_count: int
    total_equipment_items: int
    available_equipment_count: int
    outstanding_issuances_count: int
