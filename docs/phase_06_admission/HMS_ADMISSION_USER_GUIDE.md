# HMS Enterprise Edition 2.4.0 — Admission & Enrollment User Guide
**Module**: M2.1 Admission Engine  
**Document Ref**: HMS-DOC-ADM-007  
**Audience**: Prospective Applicants, Hostel Clerks, Admission Officers, Chief Wardens  

---

## 1. Candidate Application Guide

### 1.1 Starting an Application
1. Navigate to the public portal and select **Apply for Hostel Admission**.
2. Fill in your primary identification: Name, Email, Mobile Number, Gender, and Branch.
3. To save your progress without submitting, click **Save as Draft**. You will receive an Application Reference (e.g. `HMS-ADM-2026-000028`).
4. You may return at any time to edit your draft fields.

### 1.2 Uploading Mandatory Documentation
1. Navigate to **Document Upload Section**.
2. Upload the following certified documents:
   - Government Issued Photo ID (Aadhaar / Passport / Voter ID).
   - Academic Marksheet (Class XII / Previous Degree).
   - Medical Fitness Certificate.
3. Each document is cryptographically hashed upon receipt for tamper evidence.

### 1.3 Submitting the Formal Application
1. Review all entered details.
2. Check the declaration box confirming institutional rules compliance.
3. Click **Submit Application**. The status updates to `Submitted`.

### 1.4 Responding to an Admission Offer
1. When selected, an official digital offer letter code is generated (e.g., `OFFER-202611-ABC12345`).
2. Navigate to **Offer Acceptance Portal**.
3. Enter your Offer Code and Registered Email.
4. Choose **Accept Offer** to proceed with student enrollment, or **Decline Offer** with a mandatory reason if you choose not to join.

---

## 2. Staff & Administrative Workflows

### 2.1 Hostel Clerk (Document Scrutiny Desk)
1. Log in with `clerk` credentials.
2. Open **Admissions Desk -> Intake Scrutiny**.
3. Click **Verify Applicant Documents** for the candidate.
4. Review each uploaded certificate against institutional checklists:
   - If genuine: select **Verified**.
   - If illegible or invalid: select **Rejected** and provide an explicit **Rejection Note**.
5. Click **Submit Verification**.

### 2.2 Admission Officer (Eligibility & Selection Desk)
1. Log in with `admission` credentials.
2. Access **Admissions Desk -> Selection Board**.
3. Click **Evaluate Eligibility** to trigger the automated rules engine.
4. If scoring rubrics apply, submit criteria scores (academic, conduct, interview).
5. For candidates meeting cutoffs within campus quota:
   - Select **Decision: Approved**.
   - Click **Generate Offer Letter** specifying the validity window (default: 14 days).
6. For candidates placed on the reserve list:
   - Select **Decision: Waitlisted**.

### 2.3 Student Enrollment Conversion (Final Onboarding)
1. Once the candidate accepts the offer:
2. The Admission Officer opens the applicant profile and selects **Convert to Enrolled Student**.
3. Enter the student's admitted semester, blood group, and emergency contact details.
4. Ensure **Provision User Account** is toggled ON.
5. Click **Execute Enrollment Transaction**.
6. The system atomically registers the student, allocates a permanent Student Roll Number (`STU-YYYYMM-XXXXXX`), generates student login credentials, and prepares the record for room assignment.
