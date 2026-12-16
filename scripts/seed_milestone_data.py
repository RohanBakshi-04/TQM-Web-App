"""Repeatable, Idempotent 32-Stakeholder Milestone Test Data Seeder (HMS).

Populates >= 20 interconnected, realistic, CHECK- and FK-valid records across every
operational section and subsection using the existing 621 stakeholder accounts
(student_01..20, superadmin_01, and *_01..20 staff/guardian roles) without modifying
user credentials or duplicating existing records.

Usage:
    python scripts/seed_milestone_data.py [--db path/to/db] [--reset]
"""

import argparse
import os
import sqlite3
import sys
from datetime import datetime, timedelta
from typing import Any, Dict, List

DEFAULT_DB = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "hostel_web.db")
)

# Operational tables that can be safely reset without removing 621 users or core hierarchy
OPERATIONAL_RESET_TABLES = [
    "no_dues_clearances", "no_dues_requests", "sla_escalation_logs",
    "grievance_action_taken_reports", "grievance_witness_statements",
    "grievance_hearings", "grievance_cases", "anti_ragging_complaints",
    "disciplinary_actions", "disciplinary_incidents", "student_welfare_records",
    "warden_shift_handovers", "room_inspections",
    "sports_equipment_issuances", "sports_facility_bookings", "sports_equipment",
    "transport_requisitions", "transport_routes", "campus_vehicles",
    "laundry_processing_batches", "laundry_batches", "linen_inventory_logs",
    "room_turnaround_logs", "housekeeping_cleaning_logs",
    "maintenance_parts_consumed", "work_orders", "maintenance_tasks",
    "maintenance_requests", "room_asset_audits", "preventive_maintenance_schedules",
    "medicine_dispensations", "sick_leave_certificates", "clinic_consultations",
    "clinic_opd_visits", "student_medical_profiles",
    "purchase_order_items", "purchase_orders", "inventory_transactions",
    "kitchen_hygiene_audits", "kitchen_ration_requisition_items",
    "kitchen_ration_requisitions", "kitchen_production_logs",
    "mess_rebates", "meal_attendance", "mess_subscriptions", "mess_menus",
    "refunds", "payments", "fee_waiver_requests", "cashier_shifts",
    "bank_challans", "invoice_items", "invoices", "student_fee_assignments",
    "fee_structures",
    "security_alerts", "emergency_broadcasts", "emergency_sos_alarms",
    "visitor_blacklist", "night_patrol_logs", "security_incidents",
    "gate_entry_logs", "visitor_passes", "visitor_logs", "visitors",
    "outpasses", "leave_requests", "attendance_corrections", "attendance",
    "accommodation_waitlist", "room_reservations", "room_transfers",
    "room_allocations", "admission_applications", "registration_requests",
    "complaints", "announcements", "notifications", "audit_logs",
    "governance_policies",
]


def _role_users(conn: sqlite3.Connection, role_name: str) -> List[int]:
    rows = conn.execute(
        """
        SELECT u.id FROM users u
        JOIN user_roles ur ON ur.user_id = u.id
        JOIN roles r ON r.id = ur.role_id
        WHERE r.name = ?
        ORDER BY u.id;
        """,
        (role_name,),
    ).fetchall()
    return [int(r[0]) for r in rows]


def _pick(lst: List[Any], idx: int, fallback: Any = None) -> Any:
    if not lst:
        return fallback
    return lst[idx % len(lst)]


def _backfill_staff_specializations(conn: sqlite3.Connection) -> None:
    """Populate remaining role-specific specializations from loaded staff roles."""
    spec_defaults = {
        "procurement_manager": "Hostel Supplies, Ration, Electrical & Maintenance Vendors",
        "cctv_operator": "Campus Perimeter, Gates & Common Corridor Surveillance Zone",
        "electrician": "LT Panel, Room Wiring & Certified Electrical Safety",
        "plumber": "Water Supply Lines, Sanitary & Drainage Pipefitting",
        "carpenter": "Modular Furniture, Doors, Locks & Timber Fixtures",
        "maintenance_staff": "Multi-Trade Preventive & Corrective Hostel Maintenance",
    }
    for role_key, default_spec in spec_defaults.items():
        uids = _role_users(conn, role_key)
        for idx, uid in enumerate(uids, start=1):
            conn.execute(
                """
                UPDATE staff_profiles
                SET specialization = COALESCE(NULLIF(specialization, ''), ?)
                WHERE user_id = ?;
                """,
                (f"{default_spec} (Zone {((idx - 1) % 4) + 1})", uid),
            )


def _ensure_hostel4_infrastructure(conn: sqlite3.Connection) -> None:
    """Ensure Hostel #4 (Dr. A.P.J. Abdul Kalam Hostel) has building, floor, 10 rooms, 20 beds."""
    h4 = conn.execute("SELECT id, campus_id FROM hostels WHERE id = 4;").fetchone()
    if not h4:
        return
    bld = conn.execute("SELECT id FROM buildings WHERE hostel_id = 4 LIMIT 1;").fetchone()
    if bld:
        bld_id = int(bld[0])
    else:
        cur = conn.execute(
            """
            INSERT INTO buildings (hostel_id, campus_id, name, code, total_floors, is_active, condition_rating)
            VALUES (4, ?, 'Kalam Science Block', 'BLK-K1', 2, 1, 'Excellent');
            """,
            (h4["campus_id"],),
        )
        bld_id = cur.lastrowid

    fl = conn.execute("SELECT id FROM floors WHERE building_id = ? LIMIT 1;", (bld_id,)).fetchone()
    if fl:
        fl_id = int(fl[0])
    else:
        cur = conn.execute(
            "INSERT INTO floors (building_id, floor_number, floor_name, is_active) VALUES (?, 1, 'First Floor', 1);",
            (bld_id,),
        )
        fl_id = cur.lastrowid

    existing_rooms = conn.execute("SELECT COUNT(*) FROM rooms WHERE floor_id = ?;", (fl_id,)).fetchone()[0]
    if existing_rooms == 0:
        for r_idx in range(1, 11):
            rnum = f"K-{100 + r_idx}"
            rcur = conn.execute(
                """
                INSERT INTO rooms (floor_id, room_number, room_type, capacity, base_fee, status, is_active, condition_rating)
                VALUES (?, ?, 'Double', 2, 6200.0, 'Available', 1, 'Excellent');
                """,
                (fl_id, rnum),
            )
            rid = rcur.lastrowid
            for b_char in ("A", "B"):
                conn.execute(
                    """
                    INSERT INTO beds (room_id, bed_number, status, is_active, monthly_rate, bed_category, bed_condition)
                    VALUES (?, ?, 'Available', 1, 6200.0, 'Single_Cot', 'Excellent');
                    """,
                    (rid, f"{rnum}-{b_char}"),
                )


def seed_milestone_data(db_path: str = DEFAULT_DB, reset: bool = False) -> Dict[str, int]:
    """Seed >= 20 realistic interconnected records across all HMS modules."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found: {db_path}")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    today = datetime.now()
    today_s = today.strftime("%Y-%m-%d")
    yesterday_s = (today - timedelta(days=1)).strftime("%Y-%m-%d")

    try:
        if reset:
            conn.execute("PRAGMA foreign_keys = OFF;")
            for tbl in OPERATIONAL_RESET_TABLES:
                try:
                    conn.execute(f"DELETE FROM [{tbl}];")
                except sqlite3.OperationalError:
                    pass
            conn.execute("UPDATE beds SET status = 'Available';")
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON;")

        _backfill_staff_specializations(conn)
        _ensure_hostel4_infrastructure(conn)

        # Load core stakeholders
        students = conn.execute(
            "SELECT id, student_id, user_id, first_name, last_name, email, phone, gender, branch, academic_year FROM students ORDER BY id;"
        ).fetchall()
        assert len(students) >= 20, f"Expected >= 20 students, found {len(students)}"

        sa_uid = _role_users(conn, "super_admin")[0]
        wardens = _role_users(conn, "warden")
        asst_wardens = _role_users(conn, "assistant_warden")
        hostel_admins = _role_users(conn, "hostel_admin")
        allotment_officers = _role_users(conn, "hostel_allotment_officer")
        admission_officers = _role_users(conn, "admission_officer")
        clerks = _role_users(conn, "hostel_clerk")
        accountants = _role_users(conn, "accountant")
        cashiers = _role_users(conn, "cashier")
        mess_managers = _role_users(conn, "mess_manager")
        head_chefs = _role_users(conn, "head_chef")
        inv_managers = _role_users(conn, "inventory_manager")
        proc_managers = _role_users(conn, "procurement_manager")
        med_officers = _role_users(conn, "medical_officer")
        maint_mgrs = _role_users(conn, "maintenance_manager")
        electricians = _role_users(conn, "electrician")
        plumbers = _role_users(conn, "plumber")
        carpenters = _role_users(conn, "carpenter")
        maint_staff = _role_users(conn, "maintenance_staff")
        hk_staff = _role_users(conn, "housekeeping_staff")
        laundry_staff = _role_users(conn, "laundry_staff")
        transp_sups = _role_users(conn, "transport_supervisor")
        sports_coords = _role_users(conn, "sports_coordinator")
        sec_guards = _role_users(conn, "security_guard")
        sec_sups = _role_users(conn, "security_supervisor")
        cctv_ops = _role_users(conn, "cctv_operator")
        griev_officers = _role_users(conn, "grievance_officer")
        parents = _role_users(conn, "parent_guardian")
        hc_staff_ids = [r[0] for r in conn.execute("SELECT id FROM healthcare_staff ORDER BY id;").fetchall()]
        pat_profiles = {
            r["patient_id"]: r["id"]
            for r in conn.execute("SELECT id, patient_id FROM patient_healthcare_profiles WHERE patient_type = 'Student' AND patient_id IS NOT NULL;").fetchall()
        }

        hostel_rows = conn.execute("SELECT id, name, hostel_type, campus_id FROM hostels WHERE is_active = 1 ORDER BY id;").fetchall()
        hostel_ids = [int(h["id"]) for h in hostel_rows]
        rooms_all = conn.execute(
            """
            SELECT r.id, r.room_number, r.floor_id, fl.building_id, b.hostel_id, h.hostel_type
            FROM rooms r
            JOIN floors fl ON fl.id = r.floor_id
            JOIN buildings b ON b.id = fl.building_id
            JOIN hostels h ON h.id = b.hostel_id
            ORDER BY r.id;
            """
        ).fetchall()

        boys_beds = conn.execute(
            """
            SELECT bd.id as bed_id, bd.room_id, r.floor_id, fl.building_id, bl.hostel_id
            FROM beds bd
            JOIN rooms r ON r.id = bd.room_id
            JOIN floors fl ON fl.id = r.floor_id
            JOIN buildings bl ON bl.id = fl.building_id
            JOIN hostels h ON h.id = bl.hostel_id
            WHERE h.hostel_type = 'Boys'
            ORDER BY bd.id;
            """
        ).fetchall()
        girls_beds = conn.execute(
            """
            SELECT bd.id as bed_id, bd.room_id, r.floor_id, fl.building_id, bl.hostel_id
            FROM beds bd
            JOIN rooms r ON r.id = bd.room_id
            JOIN floors fl ON fl.id = r.floor_id
            JOIN buildings bl ON bl.id = fl.building_id
            JOIN hostels h ON h.id = bl.hostel_id
            WHERE h.hostel_type = 'Girls'
            ORDER BY bd.id;
            """
        ).fetchall()

        # Map each student -> gender-matched bed (first 10 male, 10 female)
        male_idx = 0
        female_idx = 0
        stu_bed_map: Dict[int, sqlite3.Row] = {}
        for st in students[:20]:
            if st["gender"] == "Female":
                stu_bed_map[st["id"]] = girls_beds[female_idx]
                female_idx += 1
            else:
                stu_bed_map[st["id"]] = boys_beds[male_idx]
                male_idx += 1

        # 1. REGISTRATION REQUESTS HISTORY (20 Approved records linked cleanly to students/staff without toggling active status)
        for i, st in enumerate(students[:20], start=1):
            exists = conn.execute("SELECT 1 FROM registration_requests WHERE username = ? LIMIT 1;", (f"reg_demo_{i:02d}",)).fetchone()
            if not exists:
                conn.execute(
                    """
                    INSERT INTO registration_requests (
                        user_id, username, email, first_name, last_name, phone, requested_role,
                        branch, linked_student_id, hostel_id, status,
                        admin_warden_approval_status, admin_warden_approved_by, admin_warden_approved_at, admin_warden_role,
                        student_approval_status, gender
                    ) VALUES (?, ?, ?, ?, ?, ?, 'student', ?, ?, ?, 'Approved', 'Approved', ?, CURRENT_TIMESTAMP, 'warden', 'Approved', ?);
                    """,
                    (
                        st["user_id"], f"reg_demo_{i:02d}", st["email"], st["first_name"], st["last_name"],
                        f"981000{i:04d}", st["branch"], st["id"], stu_bed_map[st["id"]]["hostel_id"],
                        _pick(wardens, i - 1, sa_uid), st["gender"],
                    ),
                )

        # 2. ADMISSION APPLICATIONS (20 across realistic workflow states)
        adm_states = [
            "Submitted", "Document_Verification", "Eligibility_Review", "Shortlisted",
            "Approved", "Approved", "Waitlisted", "Rejected", "Offer_Issued", "Enrollment_Completed"
        ]
        for i, st in enumerate(students[:20], start=1):
            app_no = f"ADM-MS26-{i:04d}"
            st_status = adm_states[(i - 1) % len(adm_states)]
            conn.execute(
                """
                INSERT OR IGNORE INTO admission_applications (
                    application_number, applicant_name, email, phone, gender, branch, academic_year,
                    preferred_room_type, application_status, reviewed_by, reviewed_at, merit_score,
                    preferred_hostel_id, verification_status, decision_status, remarks,
                    institution_id, campus_id, registered_student_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, ?, ?, ?, 1, 1, ?);
                """,
                (
                    app_no, f"{st['first_name']} {st['last_name']}", st["email"], f"982000{i:04d}",
                    st["gender"], st["branch"], st["academic_year"], "Double", st_status,
                    _pick(admission_officers, i - 1, sa_uid), round(78.5 + i * 0.8, 1),
                    stu_bed_map[st["id"]]["hostel_id"],
                    "Verified" if st_status in ("Approved", "Shortlisted", "Enrollment_Completed") else "Pending",
                    "Approved" if st_status in ("Approved", "Enrollment_Completed") else "Pending",
                    f"Milestone tested admission dossier #{i}", st["id"] if st_status == "Enrollment_Completed" else None,
                ),
            )

        # 3. ROOM ALLOCATIONS (20 Active across all 20 students), TRANSFERS (20), RESERVATIONS (20), WAITLIST (20)
        alloc_ids: List[int] = []
        for i, st in enumerate(students[:20], start=1):
            bed = stu_bed_map[st["id"]]
            cur_al = conn.execute(
                "SELECT id FROM room_allocations WHERE student_id = ? AND allocation_status = 'Active' LIMIT 1;",
                (st["id"],),
            ).fetchone()
            if cur_al:
                alloc_ids.append(int(cur_al[0]))
            else:
                acur = conn.execute(
                    """
                    INSERT INTO room_allocations (
                        student_id, bed_id, room_id, start_date, fee_status, allocation_status,
                        remarks, allocated_by, approval_status, checkin_date
                    ) VALUES (?, ?, ?, ?, ?, 'Active', ?, ?, 'Approved', ?);
                    """,
                    (
                        st["id"], bed["bed_id"], bed["room_id"], "2026-08-01",
                        "Paid" if i % 2 == 0 else "Pending",
                        f"SEED20 allocation #{i} ({st['student_id']})",
                        _pick(allotment_officers, i - 1, sa_uid), "2026-08-02",
                    ),
                )
                alloc_ids.append(acur.lastrowid)
            conn.execute("UPDATE beds SET status = 'Occupied' WHERE id = ?;", (bed["bed_id"],))

        # Alternate spare beds for transfers & reservations
        boys_spare = boys_beds[10:]
        girls_spare = girls_beds[10:]
        trf_statuses = ["Pending", "Approved", "Rejected"]
        for i, st in enumerate(students[:20], start=1):
            tcode = f"TRF-MS26-{i:04d}"
            exists = conn.execute("SELECT 1 FROM room_transfers WHERE transfer_code = ?;", (tcode,)).fetchone()
            if not exists:
                target_pool = girls_spare if st["gender"] == "Female" else boys_spare
                to_bed = target_pool[(i - 1) % len(target_pool)]
                conn.execute(
                    """
                    INSERT INTO room_transfers (
                        allocation_id, student_id, from_bed_id, to_bed_id, reason, status,
                        reviewed_by, remarks, transfer_code, transfer_type, priority,
                        requested_effective_date, destination_hostel_id, destination_room_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Room Change', 2, ?, ?, ?);
                    """,
                    (
                        alloc_ids[i - 1], st["id"], stu_bed_map[st["id"]]["bed_id"], to_bed["bed_id"],
                        f"Study proximity transfer request #{i}", trf_statuses[(i - 1) % 3],
                        _pick(allotment_officers, i - 1, sa_uid), "Verified transfer request",
                        tcode, today_s, to_bed["hostel_id"], to_bed["room_id"],
                    ),
                )

        res_cats = ["New Admission", "Returning Student", "Temporary", "Priority", "General"]
        res_stats = ["Pending Approval", "Approved", "Confirmed", "Draft"]
        for i, st in enumerate(students[:20], start=1):
            rcode = f"RES-MS26-{i:04d}"
            target_pool = girls_spare if st["gender"] == "Female" else boys_spare
            rb = target_pool[(i - 1) % len(target_pool)]
            conn.execute(
                """
                INSERT OR IGNORE INTO room_reservations (
                    reservation_code, student_id, institution_id, campus_id, hostel_id,
                    building_id, floor_id, room_id, bed_id, reservation_category,
                    start_date, end_date, expiration_date, status, priority, created_by_user_id, notes
                ) VALUES (?, ?, 1, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    rcode, st["id"], rb["hostel_id"], rb["building_id"], rb["floor_id"],
                    rb["room_id"], rb["bed_id"], res_cats[(i - 1) % len(res_cats)],
                    today_s, (today + timedelta(days=90)).strftime("%Y-%m-%d"),
                    (today + timedelta(days=7)).strftime("%Y-%m-%d"),
                    res_stats[(i - 1) % len(res_stats)], ((i - 1) % 5) + 1,
                    _pick(allotment_officers, i - 1, sa_uid), f"Semester reservation #{i}",
                ),
            )

        for i, st in enumerate(students[:20], start=1):
            wcode = f"WL-MS26-{i:04d}"
            conn.execute(
                """
                INSERT OR IGNORE INTO accommodation_waitlist (
                    waitlist_code, student_id, institution_id, campus_id, hostel_id,
                    preferred_room_type, priority, request_date, position, status, decision_notes
                ) VALUES (?, ?, 1, 1, ?, 'Single', ?, ?, ?, ?, ?);
                """,
                (
                    wcode, st["id"], stu_bed_map[st["id"]]["hostel_id"], ((i - 1) % 5) + 1,
                    yesterday_s, i, "Active", f"Single room upgrade waitlist #{i}",
                ),
            )

        # 4. ATTENDANCE (40 rows across today & yesterday) + ATTENDANCE_CORRECTIONS (20 rows)
        att_statuses = ["Present", "Present", "Present", "Absent", "Late"]
        att_ids: List[int] = []
        for d_idx, dt in enumerate((today_s, yesterday_s)):
            for i, st in enumerate(students[:20], start=1):
                st_val = "On_Leave" if (d_idx == 1 and i <= 2) else att_statuses[(i + d_idx) % len(att_statuses)]
                conn.execute(
                    """
                    INSERT OR IGNORE INTO attendance (student_id, date, status, marked_by, remarks, session, verification_method)
                    VALUES (?, ?, ?, ?, ?, 'Night Roll-Call', 'manual');
                    """,
                    (st["id"], dt, st_val, _pick(wardens, i - 1, sa_uid), f"Roll call verified #{i}"),
                )
                row_a = conn.execute("SELECT id FROM attendance WHERE student_id = ? AND date = ?;", (st["id"], dt)).fetchone()
                if row_a and d_idx == 1:
                    att_ids.append(int(row_a[0]))

        for i, aid in enumerate(att_ids[:20], start=1):
            exists = conn.execute("SELECT 1 FROM attendance_corrections WHERE attendance_id = ?;", (aid,)).fetchone()
            if not exists:
                conn.execute(
                    """
                    INSERT INTO attendance_corrections (attendance_id, student_id, previous_status, new_status, reason, corrected_by)
                    VALUES (?, ?, 'Absent', 'Present', ?, ?);
                    """,
                    (aid, students[i - 1]["id"], f"Biometric sync verification #{i}", _pick(wardens, i - 1, sa_uid)),
                )

        # 5. LEAVE REQUESTS (40) & OUTPASSES (20 Issued/Departed/Returned + 20 Overdue = 40)
        leave_types = ["Home Leave", "Personal Leave", "Medical Leave", "Emergency Leave", "Other"]
        leave_ids: List[int] = []
        for i in range(1, 41):
            st = students[(i - 1) % 20]
            p_uid = _pick(parents, (i - 1) % 20, sa_uid)
            w_uid = _pick(wardens, (i - 1) % 20, sa_uid)
            if i <= 20:
                l_stat = "Approved"
                s_dt = (today + timedelta(days=i)).strftime("%Y-%m-%d")
                e_dt = (today + timedelta(days=i + 2)).strftime("%Y-%m-%d")
            elif i <= 32:
                l_stat = "Approved"  # feeds overdue outpasses!
                s_dt = (today - timedelta(days=4)).strftime("%Y-%m-%d")
                e_dt = (today - timedelta(days=1)).strftime("%Y-%m-%d")
            elif i <= 36:
                l_stat = "Submitted"
                s_dt = (today + timedelta(days=10)).strftime("%Y-%m-%d")
                e_dt = (today + timedelta(days=12)).strftime("%Y-%m-%d")
            else:
                l_stat = "Rejected"
                s_dt = (today + timedelta(days=15)).strftime("%Y-%m-%d")
                e_dt = (today + timedelta(days=16)).strftime("%Y-%m-%d")
            marker = f"MS26-LV-{i:04d}"
            existing = conn.execute("SELECT id FROM leave_requests WHERE remarks = ?;", (marker,)).fetchone()
            if existing:
                leave_ids.append(int(existing[0]))
            else:
                lcur = conn.execute(
                    """
                    INSERT INTO leave_requests (
                        student_id, leave_type, start_date, end_date, reason, destination,
                        emergency_contact, status, approved_by, remarks,
                        parent_consent_status, parent_consent_by, parent_consent_at, chief_warden_approved_by
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Parent_Approved', ?, CURRENT_TIMESTAMP, ?);
                    """,
                    (
                        st["id"], leave_types[(i - 1) % len(leave_types)], s_dt, e_dt,
                        f"Milestone leave workflow case #{i}", "Bareilly / Lucknow",
                        f"981100{i:04d}", l_stat, w_uid if l_stat in ("Approved", "Rejected") else None,
                        marker, p_uid, w_uid if l_stat == "Approved" else None,
                    ),
                )
                leave_ids.append(lcur.lastrowid)

        # Outpasses: 20 standard (Issued/Departed/Returned) + 20 Overdue (Departed + expected_return_time < now + actual_return_time IS NULL)
        op_statuses_front = ["Issued", "Departed", "Returned"]
        for i in range(1, 41):
            st = students[(i - 1) % 20]
            op_no = f"OP-MS26-{i:04d}"
            is_overdue = i > 20
            op_st = "Departed" if is_overdue else op_statuses_front[(i - 1) % 3]
            if is_overdue:
                # Overdue query checks op.status = 'Departed' AND actual_return_time IS NULL AND expected_return_time < now
                exp_exit = (today - timedelta(days=4)).strftime("%Y-%m-%d 09:00:00")
                exp_ret = (today - timedelta(days=1)).strftime("%Y-%m-%d 20:00:00")
            else:
                exp_exit = (today + timedelta(days=i)).strftime("%Y-%m-%d 09:00:00")
                exp_ret = (today + timedelta(days=i + 2)).strftime("%Y-%m-%d 20:00:00")
            conn.execute(
                """
                INSERT OR IGNORE INTO outpasses (
                    outpass_number, leave_request_id, student_id, status,
                    expected_exit_time, expected_return_time,
                    actual_exit_time, actual_return_time, exit_verified_by, is_curfew_violation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    op_no, leave_ids[i - 1], st["id"], op_st, exp_exit, exp_ret,
                    yesterday_s + " 10:15:00" if (is_overdue or op_st in ("Departed", "Returned")) else None,
                    today_s + " 18:00:00" if (not is_overdue and op_st == "Returned") else None,
                    _pick(sec_guards, i - 1, sa_uid), 1 if is_overdue else 0,
                ),
            )

        # 6. VISITORS (40), VISITOR_LOGS (20 Checked_In + 20 Checked_Out), VISITOR_PASSES (20), GATE_ENTRIES (20), INCIDENTS (20), PATROLS (20), BLACKLIST (20), SOS (20), BROADCASTS (20), SECURITY_ALERTS (20)
        visitor_ids: List[int] = []
        for i in range(1, 41):
            vname = f"Visitor Person {i:02d}"
            id_no = f"MS26ID{i:04d}"
            row_v = conn.execute("SELECT id FROM visitors WHERE id_proof_number = ?;", (id_no,)).fetchone()
            if row_v:
                visitor_ids.append(int(row_v[0]))
            else:
                vcur = conn.execute(
                    "INSERT INTO visitors (name, phone, id_proof_type, id_proof_number, address) VALUES (?, ?, 'Aadhaar', ?, 'Main Road, Bareilly');",
                    (vname, f"983000{i:04d}", id_no),
                )
                visitor_ids.append(vcur.lastrowid)

        for i in range(1, 41):
            st = students[(i - 1) % 20]
            pno = f"VP-MS26-{i:04d}"
            is_active = i <= 20
            conn.execute(
                """
                INSERT OR IGNORE INTO visitor_logs (
                    pass_number, visitor_id, student_id, hostel_id, room_id,
                    check_in_time, check_out_time, expected_exit_time,
                    purpose, approval_status, status, approved_by, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Approved', ?, ?, ?);
                """,
                (
                    pno, visitor_ids[i - 1], st["id"], stu_bed_map[st["id"]]["hostel_id"],
                    stu_bed_map[st["id"]]["room_id"],
                    today_s + " 10:00:00",
                    None if is_active else today_s + " 16:30:00",
                    today_s + " 19:00:00",
                    "Parent / Guardian Visit" if i % 2 == 0 else "Academic Document Handover",
                    "Checked_In" if is_active else "Checked_Out",
                    _pick(sec_guards, i - 1, sa_uid), f"Verified gate visit #{i}",
                ),
            )
            if i <= 20:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO visitor_passes (
                        pass_number, qr_token, visitor_id, host_type, host_id, hostel_id,
                        valid_from, valid_until, pass_status, approved_by_user_id
                    ) VALUES (?, ?, ?, 'Student', ?, ?, ?, ?, 'Checked_In', ?);
                    """,
                    (
                        f"QRP-MS26-{i:04d}", f"QRTOK-MS26-{i:04d}", visitor_ids[i - 1],
                        st["id"], stu_bed_map[st["id"]]["hostel_id"],
                        today_s + " 08:00:00", today_s + " 20:00:00", _pick(sec_sups, i - 1, sa_uid),
                    ),
                )

        ge_types = ["Vehicle", "Delivery", "Staff", "Student_Gate", "Contractor", "Visitor"]
        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO gate_entry_logs (
                    entry_number, entry_type, driver_or_person_name, contact_phone, vehicle_number,
                    company_or_agency, purpose, destination_hostel_id, gate_number, status, security_guard_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Main Gate', ?, ?);
                """,
                (
                    f"GE-MS26-{i:04d}", ge_types[(i - 1) % len(ge_types)],
                    f"Carrier Operator {i:02d}", f"984000{i:04d}", f"UP25AB{1000 + i}",
                    "Campus Logistics" if i % 2 == 0 else "University Transport",
                    f"Routine supply & gate verification #{i}", _pick(hostel_ids, i - 1, 1),
                    "Inside" if i <= 10 else "Exited", _pick(sec_guards, i - 1, sa_uid),
                ),
            )

        sec_cats = ["Trespass", "Curfew_Breach", "Unauthorized_Access", "Noise_Disturbance", "Fire_Hazard"]
        sec_sevs = ["Low", "Medium", "High", "Critical"]
        sec_stats = ["Submitted", "Under_Investigation", "Resolved", "Closed"]
        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO security_incidents (
                    incident_number, incident_category, title, description, location_hostel_id,
                    specific_location, incident_time, severity, reported_by_user_id,
                    status, investigating_officer_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    f"INC-MS26-{i:04d}", sec_cats[(i - 1) % len(sec_cats)],
                    f"Security Incident Case #{i}", f"Logged patrol/CCTV alert event #{i}",
                    _pick(hostel_ids, i - 1, 1), f"Perimeter Gate Sector {((i - 1) % 4) + 1}",
                    today_s + " 02:15:00", sec_sevs[(i - 1) % len(sec_sevs)],
                    _pick(sec_guards, i - 1, sa_uid), sec_stats[(i - 1) % len(sec_stats)],
                    _pick(sec_sups, i - 1, sa_uid),
                ),
            )

        shifts = ["Night_1", "Night_2", "Day_Patrol"]
        for i in range(1, 21):
            if not conn.execute("SELECT 1 FROM night_patrol_logs WHERE checkpoint_name = ?;", (f"Checkpoint CP-{i:02d}",)).fetchone():
                conn.execute(
                    """
                    INSERT INTO night_patrol_logs (patrol_date, shift, route_name, checkpoint_name, security_guard_id, status, observations)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        today_s, shifts[(i - 1) % 3], f"Perimeter Loop {((i - 1) % 4) + 1}",
                        f"Checkpoint CP-{i:02d}", _pick(sec_guards, i - 1, sa_uid),
                        "Normal" if i <= 17 else "Incident_Observed", f"Checkpoint scan verified #{i}",
                    ),
                )

        for i in range(1, 21):
            if not conn.execute("SELECT 1 FROM visitor_blacklist WHERE id_proof_number = ?;", (f"BANID-{i:04d}",)).fetchone():
                conn.execute(
                    """
                    INSERT INTO visitor_blacklist (visitor_name, phone, id_proof_number, reason_for_ban, banned_by_user_id, is_active)
                    VALUES (?, ?, ?, ?, ?, 1);
                    """,
                    (
                        f"Restricted Visitor {i:02d}", f"985000{i:04d}", f"BANID-{i:04d}",
                        f"Unauthorized after-hours campus entry attempt #{i}", _pick(sec_sups, i - 1, sa_uid),
                    ),
                )

        sos_types = ["Medical_Emergency", "Fire_Smoke", "Security_Threat", "Other"]
        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO emergency_sos_alarms (
                    alarm_code, alarm_type, location_hostel_id, specific_location,
                    triggered_by_user_id, status, response_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    f"SOS-MS26-{i:04d}", sos_types[(i - 1) % len(sos_types)],
                    _pick(hostel_ids, i - 1, 1), f"Wing {((i - 1) % 4) + 1} Sensor Point {i}",
                    _pick(cctv_ops, i - 1, sa_uid), "Dispatched" if i <= 10 else "Resolved",
                    f"Rapid response drill & verification #{i}",
                ),
            )

        b_sevs = ["Advisory", "Urgent", "Critical"]
        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO emergency_broadcasts (
                    broadcast_code, title, message, severity, target_scope,
                    target_hostel_id, broadcast_channels, issued_by_user_id, is_active
                ) VALUES (?, ?, ?, ?, 'Campus_Wide', ?, 'In-App,Web-Push', ?, 1);
                """,
                (
                    f"BRD-MS26-{i:04d}", f"Campus Safety & Curfew Advisory #{i}",
                    f"Institutional broadcast notice #{i}: All hostels please follow standard gate protocols.",
                    b_sevs[(i - 1) % 3], _pick(hostel_ids, i - 1, 1), _pick(sec_sups, i - 1, sa_uid),
                ),
            )

        dev_cats = ["CCTV_Camera", "Access_Controller", "RFID_NFC_Reader", "Turnstile_Gate"]
        for i in range(1, 13):
            conn.execute(
                """
                INSERT OR IGNORE INTO security_devices (
                    device_identifier, device_name, device_category, manufacturer, model, serial_number,
                    campus_id, hostel_id, location_description, network_host, network_port,
                    integration_protocol, status, firmware_version, installation_date, is_active
                ) VALUES (?, ?, ?, 'Hikvision / Matrix', 'HMS-SEC-2026', ?, 1, ?, ?, ?, 8000, 'ONVIF', 'Online', 'v4.2.1', ?, 1);
                """,
                (
                    f"DEV-MS26-{i:02d}", f"Campus Security Node #{i:02d}",
                    dev_cats[(i - 1) % len(dev_cats)], f"SN-MS26-{i:04d}",
                    _pick(hostel_ids, i - 1, 1), f"Perimeter Checkpoint Sector {i}",
                    f"10.10.20.{50 + i}", yesterday_s,
                ),
            )

        sa_types = ["Forced_Door", "Device_Offline", "Camera_Dropout", "Curfew_Egress_Breach"]
        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO security_alerts (
                    alert_reference, alert_type, severity, message, status
                ) VALUES (?, ?, ?, ?, ?);
                """,
                (
                    f"SAL-MS26-{i:04d}", sa_types[(i - 1) % len(sa_types)],
                    "Medium" if i % 2 == 0 else "High",
                    f"Automated surveillance sensor event #{i}", "Active" if i <= 12 else "Resolved",
                ),
            )

        # 7. FINANCE (20 Fee Structures, 20 Invoices + Items + Assignments, 20 Challans, 20 Shifts, 20 Waivers, 20 Payments, 20 Refunds)
        fs_ids: List[int] = []
        room_types = ["Single", "Double", "Triple", "Dormitory", "All"]
        for i in range(1, 21):
            code = f"FS-MS26-{i:04d}"
            row_fs = conn.execute("SELECT id FROM fee_structures WHERE code = ?;", (code,)).fetchone()
            if row_fs:
                fs_ids.append(int(row_fs[0]))
            else:
                amt = 12000.0 + (i * 500)
                fcur = conn.execute(
                    """
                    INSERT INTO fee_structures (
                        name, fee_category, hostel_id, room_type, academic_year, semester,
                        amount, amount_paise, payment_frequency, is_mandatory, late_fine_amount,
                        description, is_active, code, institution_id, campus_id, created_by_user_id
                    ) VALUES (?, 'Hostel Accommodation Fee', ?, ?, '2026-27', 'Odd', ?, ?, 'Semester', 1, 500.0, ?, 1, ?, 1, 1, ?);
                    """,
                    (
                        f"Hostel Term Fee Plan #{i}", _pick(hostel_ids, i - 1, 1),
                        room_types[(i - 1) % len(room_types)], amt, int(amt * 100),
                        f"Milestone fee component #{i}", code, _pick(accountants, i - 1, sa_uid),
                    ),
                )
                fs_ids.append(fcur.lastrowid)

        inv_ids: List[int] = []
        inv_statuses = ["Paid", "Paid", "Partially_Paid", "Issued", "Overdue"]
        for i, st in enumerate(students[:20], start=1):
            ino = f"INV-MS26-{i:04d}"
            row_i = conn.execute("SELECT id FROM invoices WHERE invoice_number = ?;", (ino,)).fetchone()
            if row_i:
                inv_ids.append(int(row_i[0]))
            else:
                tot = 15000.0
                ist = inv_statuses[(i - 1) % len(inv_statuses)]
                paid = tot if ist == "Paid" else (6000.0 if ist == "Partially_Paid" else 0.0)
                icur = conn.execute(
                    """
                    INSERT INTO invoices (
                        invoice_number, student_id, fee_structure_id, issue_date, due_date,
                        total_amount, total_amount_paise, paid_amount, paid_amount_paise,
                        status, remarks, institution_id, campus_id, academic_year, semester
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, '2026-27', 'Odd');
                    """,
                    (
                        ino, st["id"], fs_ids[i - 1], yesterday_s,
                        (today + timedelta(days=15)).strftime("%Y-%m-%d"),
                        tot, int(tot * 100), paid, int(paid * 100), ist,
                        f"Hostel & Mess Term Invoice #{i}",
                    ),
                )
                iid = icur.lastrowid
                inv_ids.append(iid)
                conn.execute(
                    "INSERT INTO invoice_items (invoice_id, title, amount, amount_paise) VALUES (?, ?, ?, ?);",
                    (iid, f"Room & Facilities Charge #{i}", tot, int(tot * 100)),
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO student_fee_assignments (
                        assignment_code, student_id, fee_structure_id, academic_year, semester, assigned_by_user_id
                    ) VALUES (?, ?, ?, '2026-27', 'Odd', ?);
                    """,
                    (f"SFA-MS26-{i:04d}", st["id"], fs_ids[i - 1], _pick(accountants, i - 1, sa_uid)),
                )

        ch_stats = ["Generated", "Submitted_At_Bank", "Verified_Paid"]
        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO bank_challans (
                    challan_number, invoice_id, student_id, amount_paise, generated_date,
                    expiry_date, status, verified_by
                ) VALUES (?, ?, ?, 1500000, ?, ?, ?, ?);
                """,
                (
                    f"CHL-MS26-{i:04d}", inv_ids[i - 1], st["id"], yesterday_s,
                    (today + timedelta(days=10)).strftime("%Y-%m-%d"),
                    ch_stats[(i - 1) % 3], _pick(accountants, i - 1, sa_uid) if i % 3 == 0 else None,
                ),
            )

        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO cashier_shifts (
                    shift_number, cashier_id, shift_date, opening_balance_paise,
                    cash_collected_paise, closing_balance_paise, actual_cash_counted_paise,
                    status, notes
                ) VALUES (?, ?, ?, 500000, 1200000, 1700000, 1700000, ?, ?);
                """,
                (
                    f"CSH-MS26-{i:04d}", _pick(cashiers, i - 1, sa_uid), today_s,
                    "Open" if i == 1 else ("Closed" if i <= 10 else "Reconciled"),
                    f"Counter shift #{i} verified",
                ),
            )

        w_cats = ["Merit_Scholarship", "Financial_Hardship", "Sports_Quota", "Special_Concession"]
        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO fee_waiver_requests (
                    waiver_code, invoice_id, student_id, requested_by, requested_amount_paise,
                    waiver_category, justification, status, approved_by
                ) VALUES (?, ?, ?, ?, 250000, ?, ?, ?, ?);
                """,
                (
                    f"WAV-MS26-{i:04d}", inv_ids[i - 1], st["id"], st["user_id"],
                    w_cats[(i - 1) % len(w_cats)], f"Scholarship / waiver application #{i}",
                    "Pending" if i <= 10 else "Approved", _pick(accountants, i - 1, sa_uid) if i > 10 else None,
                ),
            )

        pay_ids: List[int] = []
        pmethods = ["UPI", "Cash", "Net_Banking", "Debit_Card"]
        for i, st in enumerate(students[:20], start=1):
            pref = f"PAY-MS26-{i:04d}"
            row_p = conn.execute("SELECT id FROM payments WHERE payment_reference = ?;", (pref,)).fetchone()
            if row_p:
                pay_ids.append(int(row_p[0]))
            else:
                pcur = conn.execute(
                    """
                    INSERT INTO payments (
                        payment_reference, invoice_id, student_id, amount, amount_paise,
                        payment_method, payment_date, transaction_id, receipt_number, status,
                        notes, recorded_by
                    ) VALUES (?, ?, ?, 6000.0, 600000, ?, ?, ?, ?, 'Completed', ?, ?);
                    """,
                    (
                        pref, inv_ids[i - 1], st["id"], pmethods[(i - 1) % len(pmethods)],
                        today_s, f"TXN-MS26-{i:05d}", f"RCPT-MS26-{i:04d}",
                        f"Milestone payment #{i}", _pick(cashiers, i - 1, sa_uid),
                    ),
                )
                pay_ids.append(pcur.lastrowid)

        rf_stats = ["Requested", "Under_Review", "Approved", "Processed"]
        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO refunds (
                    refund_reference, payment_id, invoice_id, student_id, amount, amount_paise,
                    reason, status, requested_by, approved_by
                ) VALUES (?, ?, ?, ?, 1500.0, 150000, ?, ?, ?, ?);
                """,
                (
                    f"RFD-MS26-{i:04d}", pay_ids[i - 1], inv_ids[i - 1], st["id"],
                    f"Excess mess/security deposit refund #{i}", rf_stats[(i - 1) % len(rf_stats)],
                    st["user_id"], _pick(accountants, i - 1, sa_uid) if i % 4 in (2, 3) else None,
                ),
            )

        # 8. MESS & KITCHEN (21 Menus, 20 Subscriptions, 20 Meal Attendance, 20 Rebates, 20 Production Logs, 20 Requisitions, 20 Hygiene Audits)
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        meals = ["Breakfast", "Lunch", "Dinner"]
        menu_items = {
            "Breakfast": "Poha, Aloo Paratha, Boiled Eggs, Bread Butter, Tea & Coffee",
            "Lunch": "Dal Makhani, Jeera Rice, Paneer Masala, Phulka, Curd & Salad",
            "Dinner": "Tawa Roti, Mix Veg, Dal Tadka, Rice, Sweet Kheer",
        }
        if conn.execute("SELECT COUNT(*) FROM mess_menus;").fetchone()[0] < 21:
            for d_i, day in enumerate(days):
                for m_i, mtype in enumerate(meals):
                    conn.execute(
                        """
                        INSERT INTO mess_menus (
                            hostel_id, menu_date, day_of_week, meal_type, title, items_description,
                            is_special, status, created_by
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Published', ?);
                        """,
                        (
                            _pick(hostel_ids, d_i, 1), today_s, day, mtype, f"{day} {mtype}",
                            menu_items[mtype], 1 if d_i == 6 and m_i == 1 else 0,
                            _pick(mess_managers, d_i, sa_uid),
                        ),
                    )

        sub_ids: List[int] = []
        diets = ["Regular", "Vegetarian", "Jain", "Special"]
        for i, st in enumerate(students[:20], start=1):
            sref = f"MSUB-MS26-{i:04d}"
            row_s = conn.execute("SELECT id FROM mess_subscriptions WHERE subscription_reference = ?;", (sref,)).fetchone()
            if row_s:
                sub_ids.append(int(row_s[0]))
            else:
                scur = conn.execute(
                    """
                    INSERT INTO mess_subscriptions (
                        subscription_reference, student_id, hostel_id, plan_type, diet_type,
                        start_date, end_date, monthly_fee, total_fee, status, approved_by
                    ) VALUES (?, ?, ?, 'Semester', ?, '2026-08-01', '2026-12-31', 3500.0, 17500.0, 'Active', ?);
                    """,
                    (
                        sref, st["id"], stu_bed_map[st["id"]]["hostel_id"],
                        diets[(i - 1) % len(diets)], _pick(mess_managers, i - 1, sa_uid),
                    ),
                )
                sub_ids.append(scur.lastrowid)

        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO meal_attendance (
                    student_id, subscription_id, hostel_id, date, meal_type, verification_method, status, marked_by
                ) VALUES (?, ?, ?, ?, ?, 'QR_Scan', 'Present', ?);
                """,
                (
                    st["id"], sub_ids[i - 1], stu_bed_map[st["id"]]["hostel_id"],
                    today_s, meals[(i - 1) % 3], _pick(mess_managers, i - 1, sa_uid),
                ),
            )

        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO mess_rebates (
                    rebate_reference, student_id, subscription_id, leave_id, start_date, end_date,
                    total_days, daily_rebate_rate_paise, total_rebate_paise, reason, status, requested_by, approved_by
                ) VALUES (?, ?, ?, ?, ?, ?, 4, 11000, 44000, ?, ?, ?, ?);
                """,
                (
                    f"MRB-MS26-{i:04d}", st["id"], sub_ids[i - 1], leave_ids[i - 1],
                    yesterday_s, today_s, f"Leave rebate adjustment #{i}",
                    "Requested" if i <= 10 else "Approved", st["user_id"],
                    _pick(mess_managers, i - 1, sa_uid) if i > 10 else None,
                ),
            )

        for i in range(1, 21):
            pdate = (today - timedelta(days=i - 1)).strftime("%Y-%m-%d")
            hid = _pick(hostel_ids, i - 1, 1)
            mt = meals[(i - 1) % 3]
            conn.execute(
                """
                INSERT OR IGNORE INTO kitchen_production_logs (
                    production_date, hostel_id, meal_type, expected_headcount,
                    actual_portions_prepared, actual_portions_served, leftover_portions,
                    food_waste_kg, cooking_start_time, cooking_end_time, head_chef_id, supervisor_notes
                ) VALUES (?, ?, ?, 180, 185, 176, 9, 2.5, '06:30', '11:30', ?, ?);
                """,
                (pdate, hid, mt, _pick(head_chefs, i - 1, sa_uid), f"Kitchen batch log #{i}"),
            )

        inv_items = conn.execute("SELECT id, unit, unit_price FROM inventory_items ORDER BY id;").fetchall()
        for i in range(1, 21):
            rno = f"KREQ-MS26-{i:04d}"
            row_r = conn.execute("SELECT id FROM kitchen_ration_requisitions WHERE requisition_number = ?;", (rno,)).fetchone()
            if not row_r:
                rcur = conn.execute(
                    """
                    INSERT INTO kitchen_ration_requisitions (
                        requisition_number, hostel_id, requisition_date, meal_type, status, requested_by, approved_by, remarks
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        rno, _pick(hostel_ids, i - 1, 1), today_s, meals[(i - 1) % 3],
                        "Submitted" if i <= 10 else "Issued",
                        _pick(head_chefs, i - 1, sa_uid), _pick(mess_managers, i - 1, sa_uid) if i > 10 else None,
                        f"Daily kitchen ration demand #{i}",
                    ),
                )
                req_id = rcur.lastrowid
                it = _pick(inv_items, i - 1)
                if it:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO kitchen_ration_requisition_items (
                            requisition_id, item_id, requested_quantity, issued_quantity, unit, status
                        ) VALUES (?, ?, 25.0, ?, ?, ?);
                        """,
                        (req_id, it["id"], 25.0 if i > 10 else 0.0, it["unit"], "Issued" if i > 10 else "Pending"),
                    )

        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO kitchen_hygiene_audits (
                    audit_reference, hostel_id, audit_date, refrigerator_temp_c, deep_freezer_temp_c,
                    hot_holding_temp_c, food_sanitation_rating, personal_hygiene_rating,
                    pest_control_status, water_testing_status, compliance_score, audited_by
                ) VALUES (?, ?, ?, 3.8, -18.5, 68.0, 5, 5, 'Compliant', 'Potable', 96.5, ?);
                """,
                (f"HYG-MS26-{i:04d}", _pick(hostel_ids, i - 1, 1), today_s, _pick(mess_managers, i - 1, sa_uid)),
            )

        # 9. INVENTORY & PROCUREMENT (20 Categories, 24+ Items, 20 Inward + 20 Outward Txns, 20 Suppliers, 20 POs)
        extra_cats = ["Sanitation Chemicals", "Linen & Bedding", "Sports Consumables", "Kitchen Utensils", "Medical Consumables", "Safety & CCTV Hardware"]
        for c_i, cname in enumerate(extra_cats, start=1):
            conn.execute(
                "INSERT OR IGNORE INTO inventory_categories (name, description, code, is_active) VALUES (?, ?, ?, 1);",
                (cname, f"{cname} inventory category", f"CAT-MS{c_i:02d}"),
            )

        sup_ids = [r[0] for r in conn.execute("SELECT id FROM suppliers ORDER BY id;").fetchall()]
        for i in range(1, 21):
            if len(sup_ids) >= 20:
                break
            sname = f"Apex Institutional Suppliers {i:02d}"
            row_sp = conn.execute("SELECT id FROM suppliers WHERE name = ?;", (sname,)).fetchone()
            if not row_sp:
                scur = conn.execute(
                    """
                    INSERT INTO suppliers (name, contact_person, phone, email, address, category, vendor_code, onboarding_status, verified_by_user_id)
                    VALUES (?, ?, ?, ?, 'Industrial Area, Bareilly', 'General Supplies', ?, 'Active', ?);
                    """,
                    (sname, f"Vendor Rep {i:02d}", f"986000{i:04d}", f"vendor{i:02d}@hms.example.test", f"VND-MS-{i:03d}", _pick(proc_managers, i - 1, sa_uid)),
                )
                sup_ids.append(scur.lastrowid)

        for i in range(1, 21):
            it = _pick(inv_items, i - 1)
            sup_id = _pick(sup_ids, i - 1, 1)
            conn.execute(
                """
                INSERT OR IGNORE INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount,
                    supplier_id, purchase_date, source_location, target_location, performed_by, notes
                ) VALUES (?, ?, 'Stock_In', 20, ?, ?, ?, ?, 'Vendor Dock', 'Central Store', ?, ?);
                """,
                (
                    f"TX-IN-MS26-{i:04d}", it["id"], it["unit_price"], round(it["unit_price"] * 20, 2),
                    sup_id, today_s, _pick(inv_managers, i - 1, sa_uid), f"Inward goods receipt #{i}",
                ),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount,
                    department_destination, purpose, issued_to_user, source_location, target_location, performed_by, notes
                ) VALUES (?, ?, 'Stock_Out', 5, ?, ?, 'Maintenance & Hostel', 'Routine issue', ?, 'Central Store', 'Hostel Wing', ?, ?);
                """,
                (
                    f"TX-OUT-MS26-{i:04d}", it["id"], it["unit_price"], round(it["unit_price"] * 5, 2),
                    _pick(maint_staff, i - 1, sa_uid), _pick(inv_managers, i - 1, sa_uid), f"Outward store issue #{i}",
                ),
            )

        po_stats = ["Draft", "Submitted", "Approved", "Ordered", "Completed"]
        for i in range(1, 21):
            pono = f"PO-MS26-{i:04d}"
            row_po = conn.execute("SELECT id FROM purchase_orders WHERE po_number = ?;", (pono,)).fetchone()
            if not row_po:
                it = _pick(inv_items, i - 1)
                up_p = max(10000, int(it["unit_price"] * 100))
                pocur = conn.execute(
                    """
                    INSERT INTO purchase_orders (
                        po_number, supplier_id, hostel_id, order_date, expected_delivery_date,
                        total_amount_paise, status, created_by, approved_by, delivery_address
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Central Hostel Store');
                    """,
                    (
                        pono, _pick(sup_ids, i - 1, 1), _pick(hostel_ids, i - 1, 1),
                        yesterday_s, (today + timedelta(days=5)).strftime("%Y-%m-%d"),
                        up_p * 10, po_stats[(i - 1) % len(po_stats)],
                        _pick(proc_managers, i - 1, sa_uid), _pick(hostel_admins, i - 1, sa_uid),
                    ),
                )
                po_id = pocur.lastrowid
                conn.execute(
                    """
                    INSERT OR IGNORE INTO purchase_order_items (po_id, item_id, ordered_quantity, unit_price_paise, total_paise, unit)
                    VALUES (?, ?, 10, ?, ?, ?);
                    """,
                    (po_id, it["id"], up_p, up_p * 10, it["unit"]),
                )

        # 10. MEDICAL & HEALTHCARE (20 Profiles, 20 OPD Visits, 20 Consultations, 20 Sick Leave Certs, 20 Medicines/Batches, 20 Dispensations)
        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO student_medical_profiles (
                    student_id, blood_group, known_allergies, chronic_conditions,
                    emergency_contact_name, emergency_contact_phone
                ) VALUES (?, 'O+', 'None', 'None', ?, ?);
                """,
                (st["id"], f"Guardian of {st['first_name']}", f"987000{i:04d}"),
            )

        opd_ids: List[int] = []
        symptoms_list = ["Mild fever & headache", "Seasonal cold & cough", "Sports ankle sprain", "Gastric discomfort", "Dehydration"]
        for i, st in enumerate(students[:20], start=1):
            vno = f"OPD-MS26-{i:04d}"
            row_o = conn.execute("SELECT id FROM clinic_opd_visits WHERE visit_number = ?;", (vno,)).fetchone()
            if row_o:
                opd_ids.append(int(row_o[0]))
            else:
                ocur = conn.execute(
                    """
                    INSERT INTO clinic_opd_visits (
                        visit_number, student_id, visit_date, vitals_bp, vitals_pulse, vitals_temp_f, vitals_spo2,
                        symptoms, diagnosis, prescription, doctor_notes, requires_bed_rest, bed_rest_days, medical_officer_id
                    ) VALUES (?, ?, ?, '118/78', 74, 98.9, 99, ?, 'Acute viral / mild strain', 'Paracetamol 500mg SOS', 'Hydration advised', 1, 2, ?);
                    """,
                    (vno, st["id"], today_s, symptoms_list[(i - 1) % len(symptoms_list)], _pick(med_officers, i - 1, sa_uid)),
                )
                opd_ids.append(ocur.lastrowid)

        for i, st in enumerate(students[:20], start=1):
            pid = pat_profiles.get(st["id"])
            did = _pick(hc_staff_ids, i - 1)
            if pid and did:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO clinic_consultations (
                        consultation_number, opd_visit_id, clinic_id, patient_profile_id, doctor_id,
                        chief_complaints, provisional_diagnosis, final_diagnosis, status
                    ) VALUES (?, ?, 1, ?, ?, ?, 'Viral upper respiratory', 'Recovered / Stable', 'Completed');
                    """,
                    (f"CON-MS26-{i:04d}", opd_ids[i - 1], pid, did, symptoms_list[(i - 1) % len(symptoms_list)]),
                )

        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO sick_leave_certificates (
                    certificate_number, opd_visit_id, student_id, leave_request_id,
                    recommended_start_date, recommended_end_date, diagnosis_summary, issued_by_user_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'Recommended 2 days hostel rest', ?, 'Issued');
                """,
                (
                    f"SLC-MS26-{i:04d}", opd_ids[i - 1], st["id"], leave_ids[i - 1],
                    today_s, (today + timedelta(days=2)).strftime("%Y-%m-%d"), _pick(med_officers, i - 1, sa_uid),
                ),
            )

        extra_meds = [
            ("MED-MS01", "Cetirizine 10mg", "Cetzine", "Antihistamine", "Tablet", "10mg"),
            ("MED-MS02", "Ibuprofen 400mg", "Brufen", "Analgesic", "Tablet", "400mg"),
            ("MED-MS03", "Azithromycin 500mg", "Azithral", "Antibiotic", "Tablet", "500mg"),
            ("MED-MS04", "Pantoprazole 40mg", "Pan-40", "Antacid", "Tablet", "40mg"),
            ("MED-MS05", "ORS Sachet", "Electral", "General", "Powder", "21.8g"),
            ("MED-MS06", "Diclofenac Gel", "Voveran", "Analgesic", "Ointment", "30g"),
            ("MED-MS07", "Cough Syrup", "Benadryl", "Antihistamine", "Syrup", "100ml"),
            ("MED-MS08", "Sterile Gauze Roll", "MedGauze", "First_Aid", "Bandage", "10cm"),
            ("MED-MS09", "Chlorhexidine Solution", "Savlon", "First_Aid", "Other", "100ml"),
            ("MED-MS10", "Ondansetron 4mg", "Emeset", "General", "Tablet", "4mg"),
        ]
        for mcode, gname, bname, mcat, dform, strength in extra_meds:
            conn.execute(
                """
                INSERT OR IGNORE INTO pharmacy_medicines (
                    medicine_code, generic_name, brand_name, category, dosage_form, strength,
                    manufacturer, unit_price_paise, reorder_threshold, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, 'HMS Pharma Partner', 1500, 50, 1);
                """,
                (mcode, gname, bname, mcat, dform, strength),
            )

        med_ids = [r[0] for r in conn.execute("SELECT id FROM pharmacy_medicines ORDER BY id;").fetchall()]
        for i, mid in enumerate(med_ids[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO pharmacy_batches (
                    medicine_id, batch_number, mfg_date, expiry_date, initial_quantity,
                    current_stock, purchase_cost_paise, mrp_paise, status, received_date
                ) VALUES (?, ?, '2026-01-15', '2028-01-15', 200, 180, 1200, 1500, 'Active', ?);
                """,
                (mid, f"BTH-MS26-{i:04d}", yesterday_s),
            )
        batch_rows = conn.execute("SELECT id, medicine_id FROM pharmacy_batches ORDER BY id;").fetchall()
        for i, st in enumerate(students[:20], start=1):
            pid = pat_profiles.get(st["id"])
            br = _pick(batch_rows, i - 1)
            did = _pick(hc_staff_ids, i - 1)
            if pid and br:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO medicine_dispensations (
                        dispensation_code, opd_visit_id, patient_profile_id, medicine_id,
                        batch_id, quantity, unit_price_paise, total_price_paise, dispensed_by_staff_id
                    ) VALUES (?, ?, ?, ?, ?, 2, 1500, 3000, ?);
                    """,
                    (f"DSP-MS26-{i:04d}", opd_ids[i - 1], pid, br["medicine_id"], br["id"], did),
                )

        # 11. FACILITY OPERATIONS — ALL 7 SUBSECTIONS (>= 20 IN EACH)
        pm_cats = ["Electrical", "Plumbing", "HVAC", "Carpentry", "Fire_Safety", "Civil", "General"]
        pm_freqs = ["Weekly", "Biweekly", "Monthly", "Quarterly"]
        pm_titles = [
            "Main LT Panel & Breaker Inspection", "Overhead Water Tank Valve Check",
            "Corridor Exhaust & HVAC Filter Service", "Room Door Hinges & Lock Lubrication",
            "Fire Extinguisher Pressure Gauge Audit", "Roof Terrace Waterproofing Inspection",
            "Solar Water Heater Descaling Check", "Emergency Exit Sign Battery Test",
            "Pump Room Motor Alignment Check", "Hostel Wing Staircase Handrail Check",
        ]
        for i in range(1, 21):
            spec_uid = _pick(electricians if i % 4 == 1 else (plumbers if i % 4 == 2 else (carpenters if i % 4 == 3 else maint_staff)), i - 1, sa_uid)
            conn.execute(
                """
                INSERT OR IGNORE INTO preventive_maintenance_schedules (
                    schedule_code, title, category, frequency, hostel_id,
                    last_run_date, next_due_date, assigned_specialist_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active');
                """,
                (
                    f"PM-MS26-{i:04d}", f"{pm_titles[(i - 1) % len(pm_titles)]} #{i}",
                    pm_cats[(i - 1) % len(pm_cats)], pm_freqs[(i - 1) % len(pm_freqs)],
                    _pick(hostel_ids, i - 1, 1), yesterday_s,
                    (today + timedelta(days=i + 3)).strftime("%Y-%m-%d"), spec_uid,
                ),
            )

        ratings = ["Excellent", "Good", "Good", "Requires_Maintenance"]
        for i in range(1, 21):
            rm = _pick(rooms_all, i - 1)
            conn.execute(
                """
                INSERT OR IGNORE INTO room_asset_audits (
                    audit_code, room_id, audited_by, audit_date,
                    fan_condition, lights_condition, switches_condition, furniture_condition, plumbing_condition,
                    overall_rating, repair_job_created, notes
                ) VALUES (?, ?, ?, ?, 'Good', 'Good', 'Good', 'Good', 'Good', ?, ?, ?);
                """,
                (
                    f"AUD-MS26-{i:04d}", rm["id"], _pick(maint_mgrs, i - 1, sa_uid), today_s,
                    ratings[(i - 1) % len(ratings)], 1 if i % 4 == 0 else 0,
                    f"Room {rm['room_number']} physical fixture audit #{i}",
                ),
            )

        # Complaints (20), Maintenance Requests (20), Maintenance Tasks (20), Work Orders (20), Parts Consumed (20)
        comp_cats = ["Electrical", "Plumbing", "Carpentry", "Cleanliness", "Furniture", "Water Supply"]
        comp_ids: List[int] = []
        for i, st in enumerate(students[:20], start=1):
            cid_code = f"CMP-MS26-{i:04d}"
            row_c = conn.execute("SELECT id FROM complaints WHERE complaint_id = ?;", (cid_code,)).fetchone()
            if row_c:
                comp_ids.append(int(row_c[0]))
            else:
                rm_id = stu_bed_map[st["id"]]["room_id"]
                b_id = stu_bed_map[st["id"]]["bed_id"]
                ccur = conn.execute(
                    """
                    INSERT INTO complaints (
                        complaint_id, student_id, room_id, bed_id, category, title, description,
                        severity, status, assigned_to
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Medium', ?, ?);
                    """,
                    (
                        cid_code, st["id"], rm_id, b_id, comp_cats[(i - 1) % len(comp_cats)],
                        f"Hostel Facility Ticket #{i}", f"Reported fixture issue in student room #{i}",
                        "Assigned" if i <= 10 else "Resolved", _pick(maint_staff, i - 1, sa_uid),
                    ),
                )
                comp_ids.append(ccur.lastrowid)

        mr_stats = ["Submitted", "Assigned" if False else "Under_Review", "Approved", "In_Progress", "Resolved"]
        mreq_ids: List[int] = []
        for i, st in enumerate(students[:20], start=1):
            mr_no = f"MREQ-MS26-{i:04d}"
            row_mr = conn.execute("SELECT id FROM maintenance_requests WHERE request_number = ?;", (mr_no,)).fetchone()
            if row_mr:
                mreq_ids.append(int(row_mr[0]))
            else:
                rm = stu_bed_map[st["id"]]
                cat_idx = ((i - 1) % 4) + 1
                tech = _pick(electricians if cat_idx == 1 else (plumbers if cat_idx == 2 else carpenters), i - 1, sa_uid)
                mrcur = conn.execute(
                    """
                    INSERT INTO maintenance_requests (
                        request_number, title, description, category_id, category_name,
                        request_type, priority, severity, campus_id, hostel_id, building_id, floor_id, room_id, bed_id,
                        requested_by_user_id, submission_date, status, assigned_technician_id
                    ) VALUES (?, ?, ?, ?, ?, 'Corrective', 'Medium', 'Minor_Repair', 1, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        mr_no, f"Facility Repair Request #{i}", f"Detailed repair description #{i}",
                        cat_idx, ["Electrical", "Plumbing", "HVAC", "Carpentry"][cat_idx - 1],
                        rm["hostel_id"], rm["building_id"], rm["floor_id"], rm["room_id"], rm["bed_id"],
                        st["user_id"], today_s, mr_stats[(i - 1) % len(mr_stats)], tech,
                    ),
                )
                mreq_ids.append(mrcur.lastrowid)

        mt_ids: List[int] = []
        mt_stats = ["Assigned", "In Progress", "Completed", "Verified"]
        for i in range(1, 21):
            tcode = f"MTASK-MS26-{i:04d}"
            row_t = conn.execute("SELECT id FROM maintenance_tasks WHERE task_code = ?;", (tcode,)).fetchone()
            if row_t:
                mt_ids.append(int(row_t[0]))
            else:
                st = students[i - 1]
                rm = stu_bed_map[st["id"]]
                tcur = conn.execute(
                    """
                    INSERT INTO maintenance_tasks (
                        task_code, complaint_id, room_id, building_id, bed_id, category, title,
                        description, priority, status, assigned_to, scheduled_date, estimated_cost
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Medium', ?, ?, ?, 450.0);
                    """,
                    (
                        tcode, comp_ids[i - 1], rm["room_id"], rm["building_id"], rm["bed_id"],
                        comp_cats[(i - 1) % len(comp_cats)], f"Work Task #{i}",
                        f"Technician field execution task #{i}", mt_stats[(i - 1) % len(mt_stats)],
                        _pick(maint_staff, i - 1, sa_uid), today_s,
                    ),
                )
                mt_ids.append(tcur.lastrowid)

            conn.execute(
                """
                INSERT OR IGNORE INTO work_orders (
                    work_order_number, maintenance_request_id, campus_id, hostel_id, building_id, room_id,
                    work_type, category, priority, title, description, assigned_technician_id,
                    status, created_by_user_id
                ) VALUES (?, ?, 1, ?, ?, ?, 'Corrective', 'Electrical', 'Medium', ?, ?, ?, 'Assigned', ?);
                """,
                (
                    f"WO-MS26-{i:04d}", mreq_ids[i - 1], stu_bed_map[students[i - 1]["id"]]["hostel_id"],
                    stu_bed_map[students[i - 1]["id"]]["building_id"], stu_bed_map[students[i - 1]["id"]]["room_id"],
                    f"Work Order #{i}", f"Assigned maintenance order #{i}", _pick(electricians, i - 1, sa_uid),
                    _pick(maint_mgrs, i - 1, sa_uid),
                ),
            )

        spare_ids = [r[0] for r in conn.execute("SELECT id FROM spare_parts_inventory ORDER BY id;").fetchall()]
        if conn.execute("SELECT COUNT(*) FROM maintenance_parts_consumed;").fetchone()[0] < 20 and spare_ids:
            for i in range(1, 21):
                conn.execute(
                    """
                    INSERT INTO maintenance_parts_consumed (task_id, part_id, quantity, unit_cost_paise, total_cost_paise, recorded_by)
                    VALUES (?, ?, 2, 12000, 24000, ?);
                    """,
                    (mt_ids[i - 1], _pick(spare_ids, i - 1), _pick(maint_staff, i - 1, sa_uid)),
                )

        # Housekeeping (20) & Turnaround (20)
        hk_areas = ["Student_Room", "Washroom", "Corridor", "Common_Room", "Mess_Dining"]
        hk_stats = ["Scheduled", "In_Progress", "Completed", "Inspected"]
        for i in range(1, 21):
            rm = _pick(rooms_all, i - 1)
            conn.execute(
                """
                INSERT OR IGNORE INTO housekeeping_cleaning_logs (
                    log_code, hostel_id, area_type, room_id, area_name, assigned_cleaner_id,
                    cleaning_date, cleaning_shift, status, cleanliness_rating, supervisor_id, inspection_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Morning', ?, 5, ?, ?);
                """,
                (
                    f"HK-MS26-{i:04d}", rm["hostel_id"], hk_areas[(i - 1) % len(hk_areas)], rm["id"],
                    f"Wing Sector {rm['room_number']}", _pick(hk_staff, i - 1, sa_uid), today_s,
                    hk_stats[(i - 1) % len(hk_stats)], _pick(wardens, i - 1, sa_uid),
                    f"Sanitation log round #{i}",
                ),
            )
            if conn.execute("SELECT COUNT(*) FROM room_turnaround_logs WHERE room_id = ?;", (rm["id"],)).fetchone()[0] == 0:
                conn.execute(
                    """
                    INSERT INTO room_turnaround_logs (room_id, turnaround_stage, is_sanitized, readiness_date, certified_by)
                    VALUES (?, ?, 1, ?, ?);
                    """,
                    (
                        rm["id"], "Ready_For_Allocation" if i % 2 == 0 else "Inspected",
                        today_s, _pick(hk_staff, i - 1, sa_uid),
                    ),
                )

        # Laundry (20 batches, 20 processing_batches, 20 linen inventory)
        lb_stats = ["Received", "In_Washing", "Drying", "Ironing", "Ready_For_Pickup", "Delivered"]
        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO laundry_batches (
                    batch_number, student_id, hostel_id, piece_count, weight_kg,
                    special_care_items, status, intake_staff_id
                ) VALUES (?, ?, ?, ?, ?, '1 Jacket / Delicate', ?, ?);
                """,
                (
                    f"LND-MS26-{i:04d}", st["id"], stu_bed_map[st["id"]]["hostel_id"],
                    5 + (i % 6), round(2.2 + i * 0.25, 2), lb_stats[(i - 1) % len(lb_stats)],
                    _pick(laundry_staff, i - 1, sa_uid),
                ),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO laundry_processing_batches (
                    batch_code, batch_name, service_category, current_station, status,
                    total_items_count, total_weight_kg, assigned_staff_id, created_by_user_id
                ) VALUES (?, ?, 'Standard Wash & Iron', 'Washing', 'In_Processing', ?, ?, ?, ?);
                """,
                (
                    f"LPB-MS26-{i:04d}", f"Wash Batch #{i}", 10 + i, round(4.5 + i * 0.3, 1),
                    _pick(laundry_staff, i - 1, sa_uid), _pick(laundry_staff, i - 1, sa_uid),
                ),
            )

        linen_types = ["Bedsheet", "Pillow_Cover", "Blanket", "Curtain", "Mattress_Protector"]
        if conn.execute("SELECT COUNT(*) FROM linen_inventory_logs;").fetchone()[0] < 20:
            for i in range(1, 21):
                conn.execute(
                    """
                    INSERT INTO linen_inventory_logs (
                        hostel_id, linen_type, total_stock, issued_to_students, in_laundry,
                        condemned_damaged, last_audited_by
                    ) VALUES (?, ?, ?, ?, ?, 2, ?);
                    """,
                    (
                        _pick(hostel_ids, i - 1, 1), linen_types[(i - 1) % len(linen_types)],
                        150 + i * 5, 80 + i, 15 + (i % 8), _pick(laundry_staff, i - 1, sa_uid),
                    ),
                )

        # Transport (20 vehicles, 20 routes, 20 requisitions)
        v_types = ["Bus", "Mini_Bus", "Van", "Electric_Shuttle", "Ambulance"]
        veh_ids: List[int] = []
        for i in range(1, 21):
            vnum = f"UP25-HMS-{2600 + i}"
            row_v = conn.execute("SELECT id FROM campus_vehicles WHERE vehicle_number = ?;", (vnum,)).fetchone()
            if row_v:
                veh_ids.append(int(row_v[0]))
            else:
                vcur = conn.execute(
                    """
                    INSERT INTO campus_vehicles (
                        vehicle_number, vehicle_model, vehicle_type, seating_capacity, fuel_type,
                        assigned_driver_id, status, odometer_reading_km, fitness_expiry_date, insurance_expiry_date
                    ) VALUES (?, ?, ?, ?, 'Electric', ?, ?, ?, '2027-12-31', '2027-12-31');
                    """,
                    (
                        vnum, f"Campus Transit Model {i:02d}", v_types[(i - 1) % len(v_types)],
                        20 if i % 2 == 0 else 40, _pick(transp_sups, i - 1, sa_uid),
                        "Available" if i <= 12 else "On_Route", 12000.0 + i * 420,
                    ),
                )
                veh_ids.append(vcur.lastrowid)

        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO transport_routes (
                    route_code, route_name, origin, destination, scheduled_departure,
                    frequency, assigned_vehicle_id, is_active
                ) VALUES (?, ?, 'North Campus Gate', ?, ?, 'Daily', ?, 1);
                """,
                (
                    f"RTE-MS26-{i:04d}", f"Campus Shuttle Loop #{i}",
                    f"Academic Block / Hostel Sector {((i - 1) % 4) + 1}",
                    f"{7 + (i % 12):02d}:00", veh_ids[i - 1],
                ),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO transport_requisitions (
                    requisition_code, requested_by, purpose_or_event, destination, travel_date,
                    departure_time, estimated_return_time, passenger_count, assigned_vehicle_id, status, approved_by
                ) VALUES (?, ?, ?, 'City Hospital / Academic Expo', ?, '09:00', '16:00', ?, ?, ?, ?);
                """,
                (
                    f"TREQ-MS26-{i:04d}", students[i - 1]["user_id"],
                    f"Student Field Visit / Wellness Trip #{i}", today_s, 15 + i,
                    veh_ids[i - 1], "Submitted" if i <= 10 else "Approved",
                    _pick(transp_sups, i - 1, sa_uid) if i > 10 else None,
                ),
            )

        # Sports (20 equipment, 20 issuances, 20 facility bookings)
        sp_cats = ["Cricket", "Badminton", "Football", "Table_Tennis", "Gym_Weights", "Basketball", "Volleyball"]
        fac_names = ["Cricket_Ground", "Football_Field", "Badminton_Court_A", "Badminton_Court_B", "Table_Tennis_Arena", "Gymnasium_Floor", "Basketball_Court"]
        eq_ids: List[int] = []
        for i in range(1, 21):
            ecode = f"EQP-MS26-{i:04d}"
            row_e = conn.execute("SELECT id FROM sports_equipment WHERE equipment_code = ?;", (ecode,)).fetchone()
            if row_e:
                eq_ids.append(int(row_e[0]))
            else:
                scur = conn.execute(
                    """
                    INSERT INTO sports_equipment (
                        equipment_code, name, sport_category, total_quantity, available_quantity,
                        condition_status, is_active
                    ) VALUES (?, ?, ?, 15, 11, 'Good', 1);
                    """,
                    (ecode, f"{sp_cats[(i - 1) % len(sp_cats)].replace('_', ' ')} Kit #{i}", sp_cats[(i - 1) % len(sp_cats)]),
                )
                eq_ids.append(scur.lastrowid)

        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO sports_equipment_issuances (
                    issue_code, equipment_id, student_id, quantity, expected_return_at,
                    returned_at, issued_by, status
                ) VALUES (?, ?, ?, 1, ?, ?, ?, ?);
                """,
                (
                    f"ISS-MS26-{i:04d}", eq_ids[i - 1], st["id"], today_s + " 20:00:00",
                    today_s + " 19:00:00" if i > 10 else None, _pick(sports_coords, i - 1, sa_uid),
                    "Issued" if i <= 10 else "Returned",
                ),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO sports_facility_bookings (
                    booking_code, facility_name, student_id, booking_date, start_slot, end_slot,
                    player_count, status, purpose
                ) VALUES (?, ?, ?, ?, '17:00', '18:30', ?, ?, ?);
                """,
                (
                    f"SBK-MS26-{i:04d}", fac_names[(i - 1) % len(fac_names)], st["id"], today_s,
                    4 + (i % 6), "Confirmed" if i <= 15 else "Completed", f"Evening practice slot #{i}",
                ),
            )

        # 12. GRIEVANCES, HEARINGS, WITNESSES, ATR, 8-DEPT NO DUES, SLA ESCALATIONS, ANTI-RAGGING, DISCIPLINE
        g_cats = ["Academic_Hostel", "Mess_Food", "Ragging_Harassment", "Fee_Dispute", "Facility_Neglect", "Security_Safety"]
        g_stats = ["Open", "Under_Investigation", "Hearing_Scheduled", "ATR_Filed", "Resolved", "Closed"]
        grv_ids: List[int] = []
        for i, st in enumerate(students[:20], start=1):
            gcode = f"GRV-MS26-{i:04d}"
            row_g = conn.execute("SELECT id FROM grievance_cases WHERE grievance_code = ?;", (gcode,)).fetchone()
            if row_g:
                grv_ids.append(int(row_g[0]))
            else:
                gcur = conn.execute(
                    """
                    INSERT INTO grievance_cases (
                        grievance_code, complainant_type, student_id, category, subject, description,
                        priority, current_tier, status, assigned_officer_id, sla_deadline
                    ) VALUES (?, 'Student', ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        gcode, st["id"], g_cats[(i - 1) % len(g_cats)],
                        f"Resident Grievance Case #{i}",
                        f"Formal complaint submission #{i} requiring committee review and resolution.",
                        "High" if i % 3 == 0 else "Medium",
                        "Tier_1_Warden" if i <= 12 else "Tier_2_Dean_DSW",
                        g_stats[(i - 1) % len(g_stats)],
                        _pick(griev_officers, i - 1, sa_uid),
                        (today + timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S"),
                    ),
                )
                grv_ids.append(gcur.lastrowid)

        for i in range(1, 21):
            gid = grv_ids[i - 1]
            if conn.execute("SELECT COUNT(*) FROM grievance_hearings WHERE grievance_id = ?;", (gid,)).fetchone()[0] == 0:
                conn.execute(
                    """
                    INSERT INTO grievance_hearings (
                        grievance_id, hearing_date, hearing_time, venue_or_meeting_link,
                        committee_members_summary, hearing_notes, conducted_by
                    ) VALUES (?, ?, '14:30', 'Committee Room A', 'Grievance Officer + Chief Warden', ?, ?);
                    """,
                    (gid, today_s, f"Hearing session convened for case #{i}", _pick(griev_officers, i - 1, sa_uid)),
                )
            if conn.execute("SELECT COUNT(*) FROM grievance_witness_statements WHERE grievance_id = ?;", (gid,)).fetchone()[0] == 0:
                conn.execute(
                    """
                    INSERT INTO grievance_witness_statements (
                        grievance_id, witness_name, witness_role, statement_text, recorded_by
                    ) VALUES (?, ?, 'Resident Student', ?, ?);
                    """,
                    (
                        gid, f"{students[(i) % 20]['first_name']} {students[(i) % 20]['last_name']}",
                        f"Verified witness deposition confirming timeline for case #{i}.",
                        _pick(griev_officers, i - 1, sa_uid),
                    ),
                )
            conn.execute(
                """
                INSERT OR IGNORE INTO grievance_action_taken_reports (
                    report_code, grievance_id, investigation_findings, disciplinary_verdict,
                    fine_amount_paise, action_summary, approved_by_authority
                ) VALUES (?, ?, ?, 'Mutual_Resolution', 0, ?, ?);
                """,
                (
                    f"ATR-MS26-{i:04d}", gid, f"Committee verified evidence for grievance #{i}.",
                    f"Action Taken Report executed and closed for case #{i}.",
                    _pick(griev_officers, i - 1, sa_uid),
                ),
            )

        depts_8 = ["Library", "Mess", "Hostel", "Sports", "Finance", "Laboratory", "Transport", "Warden"]
        nd_reasons = ["Graduation", "Semester_Break", "Hostel_Vacation", "Room_Transfer"]
        for i, st in enumerate(students[:20], start=1):
            nd_code = f"ND-MS26-{i:04d}"
            row_nd = conn.execute("SELECT id FROM no_dues_requests WHERE request_code = ?;", (nd_code,)).fetchone()
            if not row_nd:
                ndcur = conn.execute(
                    """
                    INSERT INTO no_dues_requests (request_code, student_id, academic_year, reason, overall_status)
                    VALUES (?, ?, '2026-27', ?, ?);
                    """,
                    (nd_code, st["id"], nd_reasons[(i - 1) % len(nd_reasons)], "Approved" if i <= 8 else "Pending_Approvals"),
                )
                nd_id = ndcur.lastrowid
                for d_idx, dname in enumerate(depts_8):
                    d_stat = "Cleared" if (i <= 8 or d_idx < 4) else "Pending"
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO no_dues_clearances (
                            request_id, department_name, status, dues_amount_paise, clearance_remarks, cleared_by_user_id
                        ) VALUES (?, ?, ?, 0, ?, ?);
                        """,
                        (
                            nd_id, dname, d_stat,
                            f"{dname} clearance verified" if d_stat == "Cleared" else "Awaiting sign-off",
                            sa_uid if d_stat == "Cleared" else None,
                        ),
                    )

        if conn.execute("SELECT COUNT(*) FROM sla_escalation_logs;").fetchone()[0] < 20:
            for i in range(1, 21):
                conn.execute(
                    """
                    INSERT INTO sla_escalation_logs (
                        entity_type, entity_id, previous_tier, escalated_to_tier, trigger_reason, acknowledged_by_user_id
                    ) VALUES ('Grievance', ?, 'Tier_1_Warden', 'Tier_2_Dean_DSW', 'SLA_Breached_Timer', ?);
                    """,
                    (grv_ids[i - 1], _pick(griev_officers, i - 1, sa_uid)),
                )

        for i, st in enumerate(students[:20], start=1):
            conn.execute(
                """
                INSERT OR IGNORE INTO anti_ragging_complaints (
                    case_number, complainant_student_id, accused_description, incident_date,
                    incident_location, details, severity, status, assigned_committee_head_id
                ) VALUES (?, ?, 'Unidentified Corridor Group', ?, 'Hostel Block Corridor', ?, 'High', ?, ?);
                """,
                (
                    f"ARC-MS26-{i:04d}", st["id"], yesterday_s,
                    f"Preventive anti-ragging helpline drill case #{i}",
                    "Closed" if i > 10 else "Investigation_Underway", _pick(griev_officers, i - 1, sa_uid),
                ),
            )
            di_code = f"DSC-MS26-{i:04d}"
            row_d = conn.execute("SELECT id FROM disciplinary_incidents WHERE incident_number = ?;", (di_code,)).fetchone()
            if not row_d:
                dcur = conn.execute(
                    """
                    INSERT INTO disciplinary_incidents (
                        incident_number, student_id, reported_by, category, severity, title,
                        description, incident_date, location, status, investigating_officer_id
                    ) VALUES (?, ?, ?, 'Curfew Breach', 'Low', ?, ?, ?, 'Hostel Main Gate', ?, ?);
                    """,
                    (
                        di_code, st["id"], _pick(wardens, i - 1, sa_uid), f"Late Entry Warning #{i}",
                        f"Student returned 20 minutes past curfew on {yesterday_s}", yesterday_s,
                        "Action_Taken" if i > 10 else "Under_Investigation", _pick(wardens, i - 1, sa_uid),
                    ),
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO disciplinary_actions (
                        action_number, incident_id, student_id, action_type, description, issued_by
                    ) VALUES (?, ?, ?, 'Verbal Warning', 'Counseled on campus curfew timings', ?);
                    """,
                    (f"DAC-MS26-{i:04d}", dcur.lastrowid, st["id"], _pick(wardens, i - 1, sa_uid)),
                )

        # 13. WARDEN HANDOVERS, INSPECTIONS, WELFARE, ANNOUNCEMENTS, GOVERNANCE, NOTIFICATIONS, AUDIT LOGS
        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO warden_shift_handovers (
                    handover_number, hostel_id, outgoing_warden_id, incoming_warden_id,
                    shift_name, shift_date, present_students_count, absent_students_count,
                    on_leave_students_count, active_outpasses_count, overdue_curfew_count,
                    notes_and_instructions, status
                ) VALUES (?, ?, ?, ?, 'Night', ?, 18, 1, 1, 5, 1, ?, ?);
                """,
                (
                    f"HND-MS26-{i:04d}", _pick(hostel_ids, i - 1, 1),
                    _pick(wardens, i - 1, sa_uid), _pick(asst_wardens, i - 1, sa_uid),
                    today_s, f"Night shift handover log #{i}", "Acknowledged" if i > 8 else "Pending_Ack",
                ),
            )
            rm = _pick(rooms_all, i - 1)
            conn.execute(
                """
                INSERT OR IGNORE INTO room_inspections (
                    inspection_number, room_id, hostel_id, inspected_by, inspection_date,
                    cleanliness_score, safety_compliance_score, action_required, status
                ) VALUES (?, ?, ?, ?, ?, 5, 5, 'None - Compliant', 'Completed');
                """,
                (f"RINS-MS26-{i:04d}", rm["id"], rm["hostel_id"], _pick(wardens, i - 1, sa_uid), today_s),
            )
            st = students[i - 1]
            conn.execute(
                """
                INSERT OR IGNORE INTO student_welfare_records (
                    record_number, student_id, recorded_by, category, summary,
                    referral_to, confidentiality_level, status
                ) VALUES (?, ?, ?, 'Routine Welfare Check', ?, 'Warden', 'Confidential', 'Closed');
                """,
                (f"WLF-MS26-{i:04d}", st["id"], _pick(wardens, i - 1, sa_uid), f"Semester check-in with {st['first_name']} #{i}"),
            )

        if conn.execute("SELECT COUNT(*) FROM announcements;").fetchone()[0] < 20:
            for i in range(1, 21):
                conn.execute(
                    """
                    INSERT INTO announcements (
                        title, content, category, priority, target_audience, target_hostel_id,
                        status, created_by, published_by, is_active
                    ) VALUES (?, ?, 'Hostel Notice', ?, 'All Users', ?, 'Published', ?, ?, 1);
                    """,
                    (
                        f"Institutional Hostel Circular #{i:02d}",
                        f"Official notice #{i}: Please review mess timings, quiet hours, and digital outpass procedures.",
                        "High" if i % 4 == 0 else "Normal", _pick(hostel_ids, i - 1, 1),
                        _pick(hostel_admins, i - 1, sa_uid), sa_uid,
                    ),
                )

        if conn.execute("SELECT COUNT(*) FROM notifications;").fetchone()[0] < 20:
            for i, st in enumerate(students[:20], start=1):
                conn.execute(
                    """
                    INSERT INTO notifications (user_id, title, message, notification_type, is_read, category)
                    VALUES (?, ?, ?, 'info', 0, 'hostel_ops');
                    """,
                    (st["user_id"], f"Hostel Update #{i}", f"Room, fee & attendance telemetry synced for {st['student_id']}."),
                )

        if conn.execute("SELECT COUNT(*) FROM audit_logs;").fetchone()[0] < 20:
            for i in range(1, 21):
                conn.execute(
                    """
                    INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, ip_address, latency_ms)
                    VALUES (?, 'superadmin_01', 'MILESTONE_RECORD_VERIFIED', 'hms_module', ?, ?, '127.0.0.1', 1.2);
                    """,
                    (sa_uid, f"REC-{i:04d}", f"Verified multi-stakeholder record integrity batch #{i}"),
                )

        pol_cats = ["Hostel_Standards", "Residential_Life", "Security_Admin", "Financial_Admin", "Mess_Admin", "Emergency_Procedures"]
        for i in range(1, 21):
            conn.execute(
                """
                INSERT OR IGNORE INTO governance_policies (
                    policy_code, title, category, description, content, scope_type, status, author_user_id
                ) VALUES (?, ?, ?, ?, ?, 'institution', 'Active', ?);
                """,
                (
                    f"POL-MS26-{i:04d}", f"Institutional Hostel Standard Policy #{i}",
                    pol_cats[(i - 1) % len(pol_cats)],
                    f"Standard operating policy #{i} for campus governance.",
                    f"Clause 1.{i}: All stakeholders comply with transparent institutional procedures.",
                    sa_uid,
                ),
            )

        conn.commit()
    finally:
        pass

    fk_errs = conn.execute("PRAGMA foreign_key_check;").fetchall()
    integ = conn.execute("PRAGMA integrity_check;").fetchone()[0]
    summary = {
        "fk_errors": len(fk_errs),
        "integrity_check": integ,
        "users": conn.execute("SELECT COUNT(*) FROM users;").fetchone()[0],
        "students": conn.execute("SELECT COUNT(*) FROM students;").fetchone()[0],
        "allocations": conn.execute("SELECT COUNT(*) FROM room_allocations WHERE allocation_status='Active';").fetchone()[0],
        "available_beds": conn.execute("SELECT COUNT(*) FROM beds WHERE status='Available';").fetchone()[0],
        "pm_schedules": conn.execute("SELECT COUNT(*) FROM preventive_maintenance_schedules;").fetchone()[0],
        "asset_audits": conn.execute("SELECT COUNT(*) FROM room_asset_audits;").fetchone()[0],
        "grievances": conn.execute("SELECT COUNT(*) FROM grievance_cases;").fetchone()[0],
        "no_dues": conn.execute("SELECT COUNT(*) FROM no_dues_requests;").fetchone()[0],
        "invoices": conn.execute("SELECT COUNT(*) FROM invoices;").fetchone()[0],
        "payments": conn.execute("SELECT COUNT(*) FROM payments;").fetchone()[0],
    }
    conn.close()
    assert len(fk_errs) == 0, f"FK errors: {[dict(x) for x in fk_errs[:10]]}"
    assert integ == "ok", f"Integrity check failed: {integ}"
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=DEFAULT_DB)
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    res = seed_milestone_data(args.db, reset=args.reset)
    print("Seed Summary:", res)
