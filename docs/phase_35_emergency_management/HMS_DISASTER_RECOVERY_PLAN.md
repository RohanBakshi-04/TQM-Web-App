# HMS Disaster Recovery (DR) Plan & Technical Architecture

## 1. Executive Purpose & Recovery Principles
The **Disaster Recovery (DR) Architecture** ensures that the Hostel Management System can survive catastrophic hardware failure, database corruption, ransomware attack, or physical data center loss with minimal disruption and zero data loss.

In compliance with enterprise business continuity standards (ISO 22301), every critical HMS subsystem is cataloged in `disaster_recovery_plans` with explicit recovery metrics:
- **Recovery Time Objective (RTO)**: Maximum acceptable duration of system downtime.
- **Recovery Point Objective (RPO)**: Maximum acceptable data loss window measured in time.

---

## 2. Service Tiering & Recovery Targets

| Service Name | Criticality Tier | Target RTO | Target RPO | Primary Hosting | Failover Mechanism |
|:---|:---:|:---:|:---:|:---|:---|
| **Student Movement & Gate Controller** | `Mission_Critical` | 15 Minutes | 5 Minutes | Edge Microserver | Standby Local Server via DNS Switch |
| **Identity & Authentication Service** | `Mission_Critical` | 15 Minutes | 0 Minutes | App Cluster | Automated Failover to Standby Node |
| **Financial Ledger & Challans** | `Mission_Critical` | 30 Minutes | 15 Minutes | Primary SQL DB | WAL Replay on Standby Replica |
| **Mess & Dining Meal Token Service** | `Business_Critical` | 60 Minutes | 30 Minutes | Web App Cluster | Standby Cache / Offline Mode |
| **Complaints & Maintenance Portal** | `Operational` | 120 Minutes | 60 Minutes | Web Server | Warm Standby Instance |
| **Reporting & Analytical Engine** | `Non_Critical` | 240 Minutes | 24 Hours | Secondary DB Replica| Rebuild from Nightly Snapshot |

---

## 3. Automated Non-Destructive DR Simulation Invariant
A critical hazard of traditional disaster recovery testing is accidental execution against live production systems, risking data destruction or tenant confusion.

The HMS Emergency Response Module strictly enforces the **Controlled Sandbox DR Invariant**:
```python
# Backend Safety Invariant Check
if payload.test_environment not in ["Controlled_Sandbox", "Standby_Replica", "Test_Isolated_VLAN"]:
    raise HTTPException(
        status_code=400,
        detail="Safety Invariant Block: DR restore tests cannot be executed directly against live production data."
    )
```

### Verification Modalities:
1. **Database Checksum Parity**: Pre-backup cryptographic hash is compared against the restored database state. Parity must equal 100%.
2. **Schema Invariant Verification**: All 545 tables, foreign key constraints (`PRAGMA foreign_key_check`), and SQLite page integrity (`PRAGMA integrity_check`) are verified clean.
3. **Transaction Replay Audit**: A synthetic batch of 100 mock transactions is replayed to confirm write consistency.
