import unittest
import os
import sys
import uuid
from datetime import date
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app

class TestOperationalFunctionsAffirmativePart7(unittest.TestCase):
    """Affirmative tests for Medical, Transport, Sports, Disciplinary, and Governance functions."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.tokens = {}

    def get_token(self, username):
        if username not in self.tokens:
            res = self.client.post("/api/v1/auth/login", json={
                "username_or_email": username,
                "password": "Password123!"
            })
            if res.status_code == 200:
                self.tokens[username] = res.json()["access_token"]
            else:
                raise ValueError(f"Login failed for {username}: {res.status_code} {res.text}")
        return self.tokens[username]

    def get_headers(self, username):
        return {"Authorization": f"Bearer {self.get_token(username)}"}

    # 1. FN-PG-06: Parent Reviews Ward Health Consultation Records (GET /api/v1/medical/profiles/{id})
    def test_fn_pg_06_parent_review_health_records(self):
        h = self.get_headers("parent")
        res = self.client.get("/api/v1/medical/profiles/1", headers=h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["student_id"], 1)

    # 2. FN-MD-04: Medical Officer Maintains Health & Allergy Profiles (POST /api/v1/medical/profiles)
    def test_fn_md_04_maintain_student_medical_profile(self):
        h = self.get_headers("medical_officer")
        payload = {
            "student_id": 1,
            "blood_group": "O+",
            "known_allergies": "Sulfa drugs, Dust mites",
            "chronic_conditions": "None",
            "emergency_contact_name": "Rajiv Bakshi",
            "emergency_contact_phone": "+919876543210",
            "dietary_restrictions": "Vegetarian",
            "insurance_policy_no": "STAR-2026-MED-001"
        }
        res = self.client.post("/api/v1/medical/profiles", json=payload, headers=h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["blood_group"], "O+")

    # 3. FN-MD-06: Medical Officer Coordinates Emergency Dispatch (POST /api/v1/security/emergency/sos)
    def test_fn_md_06_emergency_ambulance_dispatch(self):
        h = self.get_headers("medical_officer")
        payload = {
            "alarm_type": "Medical_Emergency",
            "specific_location": "Hostel Infirmary Clinic Room 2",
            "description": "Urgent ambulance dispatch: student experiencing severe acute respiratory distress."
        }
        res = self.client.post("/api/v1/security/emergency/sos", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertTrue(data["alarm_code"].startswith("SOS-"))

    # 4. FN-MD-07: Medical Officer Audits Infirmary OPD Visits & Dispensations (GET /api/v1/medical/opd-visits)
    def test_fn_md_07_audit_infirmary_records(self):
        h = self.get_headers("medical_officer")
        res = self.client.get("/api/v1/medical/opd-visits", headers=h)
        self.assertEqual(res.status_code, 200)
        visits = res.json()
        self.assertIsInstance(visits, list)

    # 5. FN-TR-05: Transport Supervisor Coordinates Transit Dispatch (POST /api/v1/facility/transport/requisitions)
    def test_fn_tr_05_coordinate_transit_requisition(self):
        h = self.get_headers("transport_supervisor")
        payload = {
            "requester_id": 1,
            "purpose_or_event": "Patient Dedicated Emergency Transit",
            "destination": "District Civil Hospital Emergency Ward",
            "travel_date": str(date.today()),
            "departure_time": "10:00",
            "estimated_return_time": "12:00",
            "passenger_count": 2
        }
        res = self.client.post("/api/v1/facility/transport/requisitions", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertTrue(data["requisition_code"].startswith("TREQ-"))

    # 6. FN-TR-06: Transport Supervisor Monitors GPS Routes (GET /api/v1/facility/transport/routes)
    def test_fn_tr_06_monitor_transport_routes(self):
        h = self.get_headers("transport_supervisor")
        res = self.client.get("/api/v1/facility/transport/routes", headers=h)
        self.assertEqual(res.status_code, 200)
        routes = res.json()
        self.assertIsInstance(routes, list)

    # 7. FN-SP-06: Sports Coordinator Books Athletic Tournament Court (POST /api/v1/facility/sports/bookings)
    def test_fn_sp_06_organize_tournament_booking(self):
        h = self.get_headers("sports_coordinator")
        slot_hour = (hash(uuid.uuid4().hex) % 10) + 10  # 10 to 19
        payload = {
            "facility_name": "Football_Field",
            "student_id": 1,
            "booking_date": "2026-12-10",
            "start_slot": f"{slot_hour:02d}:00",
            "end_slot": f"{slot_hour+1:02d}:00",
            "player_count": 22
        }
        res = self.client.post("/api/v1/facility/sports/bookings", json=payload, headers=h)
        self.assertIn(res.status_code, [201, 409])
        if res.status_code == 201:
            data = res.json()
            self.assertTrue(data["booking_code"].startswith("SFB-"))

    # 8. FN-IA-02: Institutional Admin Adjudicates Disciplinary Appeal (POST /api/v1/discipline/actions/{id}/appeal-decision)
    def test_fn_ia_02_adjudicate_disciplinary_appeal(self):
        # 1. Create incident and action
        h_warden = self.get_headers("warden")
        inc_res = self.client.post("/api/v1/discipline/incidents", json={
            "student_id": 1,
            "hostel_id": 1,
            "severity": "Medium",
            "category": "Curfew Breach",
            "incident_date": str(date.today()),
            "title": f"Late entry curfew infraction {uuid.uuid4().hex[:6]}",
            "description": "Student entered 45 minutes past curfew without outpass authorization.",
            "location": "Hostel Gate B"
        }, headers=h_warden)
        self.assertEqual(inc_res.status_code, 201)
        inc_id = inc_res.json()["id"]

        act_res = self.client.post("/api/v1/discipline/actions", json={
            "incident_id": inc_id,
            "student_id": 1,
            "action_type": "Monetary Fine",
            "title": "Curfew Violation Penalty",
            "description": "Standard monetary fine for unauthorized late return",
            "penalty_amount": 500.0
        }, headers=h_warden)
        self.assertEqual(act_res.status_code, 201)
        act_id = act_res.json()["id"]

        # 2. Student appeals
        h_student = self.get_headers("rohan")
        self.client.post(f"/api/v1/discipline/actions/{act_id}/appeal", json={
            "appeal_reason": "Medical emergency delay with prescription slip submitted."
        }, headers=h_student)

        # 3. Institutional Admin rules on appeal
        h_ia = self.get_headers("institutional_admin")
        res = self.client.post(f"/api/v1/discipline/actions/{act_id}/appeal-decision", json={
            "appeal_decision": "Upheld",
            "appeal_remarks": "Appellate Authority verified medical justification and waived fine."
        }, headers=h_ia)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["appeal_status"], "Upheld")

    # 9. FN-IA-03: Institutional Admin Oversees Anti-Ragging Investigation (POST /api/v1/welfare/anti-ragging/{id}/investigate)
    def test_fn_ia_03_oversee_anti_ragging_verdict(self):
        # 1. File anonymous complaint
        c_res = self.client.post("/api/v1/welfare/anti-ragging", json={
            "is_anonymous": True,
            "accused_description": "Senior resident block corridor grouping",
            "incident_date": str(date.today()),
            "incident_location": "Block C Quadrangle",
            "details": "Verbal intimidation reported by first year residents.",
            "severity": "High"
        })
        case_id = c_res.json()["id"]

        # 2. Institutional Admin investigates and enforces verdict
        h_ia = self.get_headers("institutional_admin")
        payload = {
            "status": "Action_Enforced",
            "findings_report": "Anti-ragging squad concluded inquiry with zero tolerance warning.",
            "action_taken_summary": "Disciplinary probation issued to identified students."
        }
        res = self.client.post(f"/api/v1/welfare/anti-ragging/{case_id}/investigate", json=payload, headers=h_ia)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "Action_Enforced")

    # 10. FN-IA-04: Institutional Admin Enforces Department SLA Timers (POST /api/v1/departments/{id}/sla)
    def test_fn_ia_04_enforce_department_sla_timers(self):
        h_ia = self.get_headers("institutional_admin")
        payload = {
            "priority": "Urgent",
            "response_time_hours": 2,
            "resolution_time_hours": 12,
            "escalation_contact_user_id": 1
        }
        res = self.client.post("/api/v1/departments/1/sla", json=payload, headers=h_ia)
        self.assertEqual(res.status_code, 200)
        policy = res.json()
        self.assertEqual(policy["priority"], "Urgent")
        self.assertEqual(policy["resolution_time_hours"], 12)

    # 11. FN-GO-01: Grievance Officer Schedules Hearing (POST /api/v1/workflow/grievances/hearings)
    def test_fn_go_01_triage_grievance_hearing(self):
        # 1. Create a grievance
        h_student = self.get_headers("rohan")
        g_res = self.client.post("/api/v1/workflow/grievances", json={
            "complainant_id": 1,
            "hostel_id": 1,
            "category": "Facility_Neglect",
            "subject": f"Library AC cooling malfunction {uuid.uuid4().hex[:6]}",
            "description": "Temperature in reading room exceeds 32C during study hours.",
            "is_anonymous": False
        }, headers=h_student)
        self.assertEqual(g_res.status_code, 201)
        grievance_id = g_res.json()["id"]

        # 2. Grievance Officer schedules hearing
        h_go = self.get_headers("grievance_officer")
        h_payload = {
            "grievance_id": grievance_id,
            "hearing_date": "2026-11-28",
            "hearing_time": "14:00",
            "venue_or_meeting_link": "Grievance Redressal Committee Room",
            "committee_members_summary": "Warden, Grievance Officer, Student Rep",
            "hearing_notes": "Preliminary investigation hearing scheduled"
        }
        res = self.client.post("/api/v1/workflow/grievances/hearings", json=h_payload, headers=h_go)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["grievance_id"], grievance_id)

    # 12. FN-GO-04: Grievance Officer Publishes Action Taken Report (POST /api/v1/workflow/grievances/atr)
    def test_fn_go_04_publish_action_taken_report(self):
        # 1. Create a grievance
        h_student = self.get_headers("rohan")
        g_res = self.client.post("/api/v1/workflow/grievances", json={
            "complainant_id": 1,
            "hostel_id": 1,
            "category": "Mess_Food",
            "subject": f"Catering hygiene review {uuid.uuid4().hex[:6]}",
            "description": "Inspection requested for kitchen dish washing unit hygiene.",
            "is_anonymous": False
        }, headers=h_student)
        self.assertEqual(g_res.status_code, 201)
        grievance_id = g_res.json()["id"]

        # 2. Grievance Officer publishes ATR
        h_go = self.get_headers("grievance_officer")
        atr_payload = {
            "grievance_id": grievance_id,
            "investigation_findings": "Hygiene inspection completed. Steam sanitization machine repaired and validated.",
            "disciplinary_verdict": "Warning",
            "action_summary": "Vendor issued corrective action notice; daily hygiene logs mandated."
        }
        res = self.client.post("/api/v1/workflow/grievances/atr", json=atr_payload, headers=h_go)
        self.assertEqual(res.status_code, 201)
        atr = res.json()
        self.assertTrue(atr["report_code"].startswith("ATR-"))

if __name__ == "__main__":
    unittest.main()
