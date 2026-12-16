# HMS Parent / Guardian Self-Service Portal Documentation
**Module 4.11 / Phase 26 — Student & Parent/Guardian Self-Service Portals**
**Hostel Management System (HMS) Enterprise Edition v2.4.0**

---

## 1. Executive Summary & Architecture
The **Parent / Guardian Portal** provides verified parents and institutional guardians with real-time, privacy-preserving oversight of their enrolled wards. It eliminates communication opacity while respecting statutory student privacy boundaries and preventing unauthorized institutional access.

---

## 2. Onboarding, KYC Verification & Linking Workflow

```
[Parent Registers Account]
            │
            ▼
[Specifies Ward Roll No / Email] ──► (Validates student exists in DB)
            │
            ▼
[Submits Govt KYC ID Proof] ──────► [guardian_verifications (Pending)]
            │
            ▼
[Admin Review & ID Verification]
   ├── If Rejected: Account marked 'Suspended', rejection reason communicated
   └── If Verified:
            │
            ▼
[Account & Relationship Activated] ──► Syncs with parent_student_links
            │
            ▼
[Default Access Scopes Initialized] (Attendance: ON, Fees: ON, Room: ON, Medical: OFF)
```

---

## 3. Granular Access Consent Scopes

Every student-guardian relationship is governed by an explicit `guardian_access_scopes` policy matrix:

| Access Scope | Default State | Data Exclusively Exposed When Active |
|---|:---:|---|
| `scope_basic_profile` | **Active (1)** | Ward name, enrollment roll number, branch, academic year, semester, contact details. |
| `scope_hostel_room` | **Active (1)** | Hostel name, building name, floor number, room number, bed number. |
| `scope_attendance` | **Active (1)** | Daily roll-call status, total present, total absent, approved leave days, compliance percentage. |
| `scope_fee_finances` | **Active (1)** | Invoice summaries, total billed amount, paid amounts, outstanding fee balances. |
| `scope_leave_outpass` | **Active (1)** | Approved leave requests, emergency destination, expected return timestamps. |
| `scope_transport` | **Active (1)** | Designated bus route, pickup stop, service name. |
| `scope_announcements` | **Active (1)** | Official hostel circulars, exam notices, and institutional advisories. |
| `scope_documents` | **Active (1)** | Verified institutional bonafide letters and fee receipts. |
| `scope_medical_summary`| **Restricted (0)**| Clinic visits, OPD prescriptions, diagnosis. **Strictly hidden unless explicit parental medical consent is recorded.** |

When a scope is revoked by an administrator or student, the API automatically masks the respective section with `scope_restricted: true`, preventing any unauthorized data leakage.

---

## 4. Multi-Student Selector & Revalidation
For parents with multiple children enrolled in the institution:
- The dashboard provides an interactive **Linked Ward Selector**.
- Every ward switch sends an explicit `student_id` query parameter to `GET /api/v1/portal/guardian/dashboard?student_id={id}`.
- The server dynamically revalidates that the active authenticated guardian possesses an `Active` relationship with the requested student.
- Records belonging to different wards are never merged or cached cross-session.

---

## 5. Guardian Communication & Inquiry Portal
Parents can submit formal inquiries and service communications directly to hostel departments via `guardian_requests`:
- **Inquiry Categories**: `Contact_Update`, `Information_Clarification`, `Appointment_Request`, `Hostel_Inquiry`, `Fee_Inquiry`, `Leave_Communication`, `Transport_Inquiry`, `General_Query`.
- **Target Departments**: `Warden`, `Accounts`, `Administration`, `Transport`, `Chief_Warden`.
- **Resolution Flow**: Inquiries enter `Submitted` $\rightarrow$ Staff updates to `Under_Review` or `Responded` with official institutional text $\rightarrow$ Marked `Resolved`.
- **Integrity**: Guardians cannot bypass institutional workflows or approve their own requests.
