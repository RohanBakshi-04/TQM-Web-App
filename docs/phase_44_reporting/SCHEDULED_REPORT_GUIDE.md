# Hostel Management System (HMS) Enterprise Edition
## Scheduled Reports, Automated Recurrence & Distribution Guide
### Document Reference: `SCHEDULED_REPORT_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. Automated Report Scheduling Architecture

Institutional administrators, wardens, and chief executives often need daily occupancy briefings, weekly debt collection summaries, or monthly compliance status reports delivered automatically without manual intervention.

The HMS Reporting Engine includes an automated scheduling subsystem governed by two normalized tables:
- `report_schedules`: Defines recurring schedules, target templates, cron/frequency expressions, formats, and recipient lists.
- `scheduled_report_runs`: Maintains an immutable audit record of every automated run, row counts, durations, and delivery statuses.

---

## 2. Supported Frequencies & Recurrence Expressions

| Recurrence Frequency | Description | Example Target |
| :--- | :--- | :--- |
| `daily` | Runs every morning at configured time | Daily Bed Vacancy Summary to Chief Warden |
| `weekly` | Runs once per week on Monday mornings | Outstanding Fee Collection Ledger to Finance Office |
| `monthly` | Runs on the 1st of every calendar month | Statutory Compliance & Audit Checklist to Registrar |
| `quarterly` | Runs at the start of each fiscal quarter | Executive KPI Benchmark Report to Governing Council |
| `cron` | Standard 5-part cron syntax (e.g. `0 6 * * 1`) | Custom operational shifts or inspection schedules |

---

## 3. Configuring a Scheduled Report

To configure a recurring report via REST API:

```http
POST /api/v1/reporting/schedules
Content-Type: application/json

{
  "schedule_name": "Weekly Monday Receivables Summary",
  "template_id": 4,
  "frequency": "weekly",
  "cron_expression": "0 8 * * 1",
  "export_format": "csv",
  "recipient_emails": [
    "finance.officer@hostel.edu",
    "chief.accountant@hostel.edu"
  ],
  "delivery_channel": "email",
  "is_active": true
}
```

### Execution Process
1. **Background Job Runner**:
   - Background task or cron evaluates active rows in `report_schedules` where `is_active = 1` and `next_run_at <= CURRENT_TIMESTAMP`.
2. **Execution & Export Compilation**:
   - `EnterpriseReportingService.trigger_scheduled_report(schedule_id)` compiles the template and parameters.
   - Output file is generated in the configured `export_format`.
3. **Notification & Distribution Dispatch**:
   - Notification dispatch event is sent via `NotificationService` (Prompt 36).
   - Recipient users receive in-app alerts and email attachments/links.
4. **Audit Log Update**:
   - Row inserted into `scheduled_report_runs` with `status = 'COMPLETED'`, `rows_generated`, `file_size_bytes`, and `completed_at`.
   - `last_run_at` and `next_run_at` in `report_schedules` are updated.

---

## 4. Run History & Troubleshooting

Administrators can inspect all historical scheduled runs via:
`GET /api/v1/reporting/schedules/{schedule_id}/runs`

Statuses:
- `COMPLETED`: Report generated and delivered successfully.
- `FAILED`: Execution error (e.g. invalid parameter or data source lock). The `error_message` column records full diagnosis.
- `SKIPPED`: Schedule was paused or deactivated.
