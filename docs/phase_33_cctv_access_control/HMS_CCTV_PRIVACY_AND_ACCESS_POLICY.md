# HMS CCTV Privacy, Surveillance Governance & Access Policy

## 1. Regulatory Context & Privacy Principles
Video surveillance across educational and residential institutions is governed by data privacy laws (DPDP Act, GDPR, FERPA, national privacy regulations).
The system enforces strict operational and architectural boundaries to uphold student and staff privacy:
1. **Surveillance in Public & Common Areas Only**: Prohibited in all private living spaces.
2. **Purpose Limitation**: Surveillance is exclusively utilized for safety, crime prevention, and emergency response.
3. **No Unrestricted Live Streaming**: Camera streams require watermarked, role-gated session tokens.
4. **Strict Auditability**: Every viewing session, PTZ pan, and export is recorded in tamper-evident audit logs.

---

## 2. Absolute Prohibited Zones (Zero Surveillance Tolerance)
The application layer strictly rejects any camera registration or relocation into private quarters:
- **Bedrooms / Dormitory Rooms**
- **Bathrooms & Washrooms**
- **Changing Rooms & Locker Rooms**
- **Medical Examination Cubicles**
- **Counseling & Private Consultation Rooms**

Any attempt to register a camera with prohibited zone labels returns HTTP `422 Unprocessable Entity` or `400 Bad Request` at the API schema validation layer.

---

## 3. Allowed Surveillance Zones
Surveillance is strictly permitted only in authorized perimeter and communal spaces:
- Main Campus Gates and Vehicle Access Checkpoints
- Hostel Building Entrances and Lobby Foyers
- External Corridors and Stairwells (Fire Escape routes)
- Dining Hall Public Seating and Serving Counters
- Perimeter Fences and Parking Lots
- Sports Complex Grounds (External and Court perimeters)

---

## 4. Footage Access & Export Governance Protocol
Historical CCTV recordings represent sensitive personal data. Standard operating procedures enforce:
1. **Formal Retrieval Request**:
   - Applicant must document the incident ID, date, precise time range (maximum 4 hours per request), and operational justification.
2. **Dual-Authorization Approval**:
   - Requires explicit sign-off by the Chief Warden and Security Admin.
3. **Watermarking & Integrity Verification**:
   - All exported video files are digitally watermarked with:
     - Requesting Officer Name & Employee ID
     - Timestamp of Export
     - SHA-256 cryptographic digest of the source video block
4. **Data Retention & Automated Purge**:
   - Routine surveillance data is automatically purged after 30 to 90 days (configurable per camera policy).
   - Footage tagged as evidence in active disciplinary or legal proceedings is placed on legal hold and archived in secure, encrypted storage.
