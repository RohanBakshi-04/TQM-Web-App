# Visitor Pre-Registration & Host Approval Workflows

## 1. Overview
The Pre-Registration subsystem allows residents (students), staff members, wardens, or departments to register anticipated campus visits in advance. This reduces queue times at campus gates from minutes to seconds through pre-validated digital references (`REF-VIS-YYYYMMDD-XXXX`).

```mermaid
sequenceDiagram
    autonumber
    actor Host as Resident Student / Staff
    participant App as HMS Mobile / Web App
    participant DB as SQLite DB
    participant Security as Security Gate Officer

    Host->>App: Submit Pre-Registration (Visitor Details, Arrival, Purpose)
    App->>DB: Check Visitor Restrictions / Watchlist
    alt Under Active Restriction
        DB-->>App: Blocked: Active Denial Order
        App-->>Host: Error: Visitor Denied Entry
    else Clear
        DB->>DB: INSERT visitor_pre_registrations (Status: Pre_Registered or Approved)
        App-->>Host: Generated Ref: REF-VIS-20261118-XXXX
    end

    Note over Security: Visitor Arrives at Gate Desk
    Visitor->>Security: Present REF-VIS Code / Phone
    Security->>App: Look up Pre-Registration
    App-->>Security: Display Visitor Details, Host Room, Approval Status
    Security->>App: Issue Pass / QR Scan Check-In
```

## 2. Host Types & Validation
- **Student**: Host ID must resolve to an active enrolled student with a currently occupied room allocation.
- **Staff / Warden**: Host ID resolves to employee profile or user account.
- **Department**: Hosted on behalf of institutional departments (e.g., Admissions, Dean Office).

## 3. Reference Number Structure
- Format: `REF-VIS-YYYYMMDD-XXXX`
  - `REF-VIS`: Static subsystem namespace.
  - `YYYYMMDD`: UTC calendar date of creation.
  - `XXXX`: 4-digit cryptographically random audit sequence.

## 4. Automatic vs. Manual Approvals
- Staff and Wardens self-hosting: **Auto-Approved** immediately upon submission.
- Student hosting Personal Guests: Marked `Pre_Registered`, sent to Hostel Warden dashboard for one-click approval or rejection with mandatory justification.
