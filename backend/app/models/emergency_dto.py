"""Pydantic Data Transfer Objects for Emergency Response, Disaster Recovery & Evacuation Management.

Milestone: Module 4.20 — Emergency Response, Disaster Recovery & Evacuation Management (Phase 35)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Life Safety Invariants, Sub-10ms Gate Integration & Accountability Transparency
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date


class EmergencyReportCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200, description="Brief emergency title")
    category: str = Field(..., description="Fire_Safety, Medical, Natural_Disaster, Security, Infrastructure, Other")
    sub_type: str = Field(..., min_length=2, description="Specific hazard type (e.g. Fire, Gas_Leak, Cardiac_Arrest)")
    severity: Optional[str] = Field("High", description="Informational, Low, Moderate, High, Critical")
    priority: Optional[str] = Field("Priority_1", description="Priority_1, Priority_2, Priority_3")
    location_hostel_id: Optional[int] = Field(None, description="Hostel ID if applicable")
    building_name: Optional[str] = Field(None, description="Building name (e.g. Block A)")
    floor_number: Optional[str] = Field(None, description="Floor (e.g. Ground Floor, Floor 3)")
    specific_location: str = Field(..., min_length=2, description="Specific physical location")
    evacuation_required: Optional[bool] = Field(False, description="Whether immediate evacuation is initiated")
    initial_assessment_notes: Optional[str] = Field(None, description="Initial observation remarks")
    related_security_incident_id: Optional[int] = Field(None, description="Linked security incident ID if any")
    related_medical_incident_id: Optional[int] = Field(None, description="Linked medical emergency ID if any")


class EmergencyActivationRequest(BaseModel):
    incident_commander_id: int = Field(..., description="User ID of designated Incident Commander")
    severity: Optional[str] = Field(None, description="Updated severity level")
    activation_notes: Optional[str] = Field(None, description="Formal activation directives")
    evacuation_required: Optional[bool] = Field(False, description="Confirm or initiate evacuation")


class EmergencyStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="Reported, Under_Assessment, Activated, Response_in_Progress, Evacuation_in_Progress, Under_Control, Recovery_in_Progress, Resolved, Closed")
    notes: str = Field(..., min_length=3, description="Operational situation update")


class EmergencyResponseTeamAssign(BaseModel):
    role_type: str = Field(..., description="Incident_Commander, Emergency_Coordinator, Chief_Warden, Security_Lead, Medical_Lead, Fire_Safety_Lead, Evacuation_Marshal, Communications_Officer")
    user_id: int = Field(..., description="User ID of response personnel")
    contact_number: Optional[str] = Field(None, description="On-duty emergency contact number")


class EmergencyBroadcastCreate(BaseModel):
    title: str = Field(..., min_length=3, description="Alert broadcast headline")
    message: str = Field(..., min_length=5, description="Clear instructions for occupants")
    severity: Optional[str] = Field("Urgent", description="Informational, Warning, Urgent, Critical")
    target_scope: Optional[str] = Field("Campus_Wide", description="Campus_Wide, Hostel_Specific, Building_Specific")
    target_hostel_id: Optional[int] = Field(None, description="Hostel ID if hostel-specific")
    broadcast_channels: Optional[str] = Field("In-App,Web-Push,SMS", description="Channels used")
    emergency_id: Optional[int] = Field(None, description="Associated emergency ID")


class EvacuationPlanCreate(BaseModel):
    plan_code: str = Field(..., min_length=3, description="Unique plan code (e.g. EVAC-H1-BLK-A)")
    title: str = Field(..., min_length=3, description="Evacuation plan title")
    location_hostel_id: Optional[int] = Field(None, description="Hostel ID")
    building_name: Optional[str] = Field(None, description="Building name")
    floor_number: Optional[str] = Field(None, description="Floor designation")
    evacuation_procedure: str = Field(..., min_length=10, description="Step-by-step egress procedure")
    primary_route: str = Field(..., min_length=5, description="Primary safe egress path")
    alternative_route: str = Field(..., min_length=5, description="Secondary/alternative egress route")
    emergency_exits: str = Field(..., min_length=3, description="List of designated emergency exits")
    assembly_point_id: Optional[int] = Field(None, description="Linked assembly point ID")
    special_assistance_notes: Optional[str] = Field(None, description="Arrangements for persons with disabilities")
    designated_marshals: Optional[str] = Field(None, description="Assigned floor wardens/marshals")
    effective_date: date = Field(..., description="Date plan takes effect")
    review_date: Optional[date] = Field(None, description="Scheduled review date")
    approval_authority: Optional[str] = Field(None, description="Safety authority sign-off")


class AssemblyPointCreate(BaseModel):
    point_code: str = Field(..., min_length=3, description="Unique assembly code (e.g. AP-NORTH-01)")
    name: str = Field(..., min_length=3, description="Assembly area name")
    location_hostel_id: Optional[int] = Field(None, description="Hostel ID")
    specific_location: str = Field(..., min_length=3, description="Open area coordinates/description")
    capacity: Optional[int] = Field(200, ge=10, description="Maximum occupant safe capacity")
    is_accessible: Optional[bool] = Field(True, description="Wheelchair and stretcher accessible")
    remarks: Optional[str] = Field(None, description="Assembly area facilities notes")


class EvacuationInitiateRequest(BaseModel):
    plan_id: Optional[int] = Field(None, description="Evacuation plan reference")
    building_name: str = Field(..., min_length=2, description="Target building")
    floor_number: str = Field(..., description="Target floor or 'All Floors'")
    marshal_user_id: Optional[int] = Field(None, description="Marshal leading evacuation")


class EvacuationProgressUpdate(BaseModel):
    status: str = Field(..., description="Not_Started, Initiated, In_Progress, Partially_Completed, Awaiting_Verification, Completed, Blocked, Suspended")
    blocked_route_notes: Optional[str] = Field(None, description="Details of any blocked stairs/doors")


class AccountabilityRollCallVerify(BaseModel):
    person_type: str = Field(..., description="Student, Employee, Visitor, Contractor, Delivery")
    person_id: Optional[int] = Field(None, description="Entity primary key if known")
    person_name: str = Field(..., min_length=2, description="Name of person verified")
    accountability_status: str = Field(..., description="Expected, Present_Verified, Absent_Confirmed_Safe, Missing_Unaccounted, Requires_Assistance")
    assembly_point_id: Optional[int] = Field(None, description="Assembly point ID where accounted for")
    verification_method: Optional[str] = Field("Manual_RollCall", description="Manual_RollCall, QR_Scan, Assistance_Team, Self_Report")
    remarks: Optional[str] = Field(None, description="Accountability notes")


class AssistanceRegistryCreate(BaseModel):
    person_type: str = Field("Student", description="Student, Employee, Visitor")
    person_id: Optional[int] = Field(None, description="ID if registered")
    person_name: str = Field(..., min_length=2, description="Name of person needing assistance")
    hostel_id: Optional[int] = Field(None, description="Hostel ID")
    room_number: Optional[str] = Field(None, description="Room or cubicle")
    assistance_category: str = Field(..., description="Mobility_Limitation, Visual_Auditory, Temporary_Injury, Medical_LifeSupport, Other")
    designated_assistance_officer_id: Optional[int] = Field(None, description="Assigned buddy or evacuation warden")
    evacuation_plan_notes: Optional[str] = Field(None, description="Special gear or chair needed")


class SafetyEquipmentCreate(BaseModel):
    equipment_code: str = Field(..., min_length=3, description="Asset tag or safety code (e.g. FE-CO2-014)")
    equipment_category: str = Field(..., description="Fire_Extinguisher, Fire_Alarm_Panel, Smoke_Detector, Emergency_Lighting, Fire_Hose_Reel, First_Aid_Kit, Evacuation_Chair, Signage, Rescue_Tool")
    location_hostel_id: Optional[int] = Field(None, description="Hostel ID")
    specific_location: str = Field(..., min_length=3, description="Corridor, stairwell, or room")
    condition: Optional[str] = Field("Operational", description="Operational, Degraded, Defective, Expired, Missing")
    next_inspection_due_date: date = Field(..., description="Mandatory next inspection due date")
    responsible_department: Optional[str] = Field("Facilities", description="Responsible team")


class EquipmentInspectionLog(BaseModel):
    condition: str = Field(..., description="Operational, Degraded, Defective, Expired, Missing")
    defect_notes: Optional[str] = Field(None, description="Observed pressure drops, nozzle cracks, etc.")
    next_inspection_due_date: date = Field(..., description="Next scheduled inspection date")


class EmergencyDrillSchedule(BaseModel):
    drill_code: str = Field(..., min_length=3, description="Drill code (e.g. DRL-2026-FIRE-01)")
    drill_type: str = Field(..., description="Fire_Evacuation, Earthquake_Duck_Cover, Medical_Mass_Casualty, Night_Curfew_Evacuation, Chemical_Spill, Equipment_Inspection")
    title: str = Field(..., min_length=3, description="Drill descriptive title")
    location_hostel_id: Optional[int] = Field(None, description="Hostel ID")
    scheduled_date: date = Field(..., description="Planned date of drill")
    target_evacuation_time_seconds: Optional[int] = Field(180, description="Target clearance duration in seconds")


class EmergencyDrillComplete(BaseModel):
    evacuation_time_seconds: int = Field(..., ge=1, description="Actual timed evacuation duration")
    total_participants: int = Field(..., ge=1, description="Number of participating residents and staff")
    observations: str = Field(..., min_length=10, description="Drill performance observations")
    identified_bottlenecks: Optional[str] = Field(None, description="Congestion points or delays noticed")
    corrective_actions_json: Optional[str] = Field(None, description="Remediation steps identified")
    drill_status: Optional[str] = Field("Completed", description="Completed or Needs_Re_Drill")


class DisasterRecoveryPlanCreate(BaseModel):
    service_name: str = Field(..., min_length=3, description="Critical service name")
    criticality_tier: str = Field(..., description="Mission_Critical, Business_Critical, Operational, Non_Critical")
    rto_minutes: int = Field(..., ge=1, description="Recovery Time Objective in minutes")
    rpo_minutes: int = Field(..., ge=0, description="Recovery Point Objective in minutes")
    primary_system: str = Field(..., min_length=3, description="Primary hosting/technology stack")
    failover_procedure: str = Field(..., min_length=10, description="Step-by-step failover instructions")
    alternative_manual_procedure: str = Field(..., min_length=10, description="Paper/offline business continuity method")
    responsible_team: str = Field(..., min_length=2, description="Designated recovery engineering team")


class DisasterRecoveryTestExecute(BaseModel):
    test_code: str = Field(..., min_length=3, description="Test audit code (e.g. DRT-2026-Q4-01)")
    plan_id: int = Field(..., description="Disaster recovery plan ID")
    test_type: str = Field(..., description="Backup_Verification, Table_Restore_Audit, Failover_Simulation, Cold_Standby_DryRun")
    test_environment: Optional[str] = Field("Controlled_Sandbox", description="Target test environment")
    rto_achieved_minutes: Optional[int] = Field(None, description="Actual measured recovery time")
    rpo_achieved_minutes: Optional[int] = Field(None, description="Actual measured data loss window")
    data_integrity_verified: Optional[bool] = Field(True, description="Database integrity check result")
    observations: Optional[str] = Field(None, description="Recovery test audit remarks")


class EmergencyClosureRequest(BaseModel):
    closure_notes: str = Field(..., min_length=10, description="Formal incident commander debrief notes")
    damage_assessment_summary: Optional[str] = Field(None, description="Observed structural or asset damage")
    structural_inspection_status: Optional[str] = Field("Certified_Safe", description="Not_Required, Pending, Certified_Safe, Restricted")
    financial_impact_estimate: Optional[float] = Field(0.0, description="Estimated monetary repair cost")
