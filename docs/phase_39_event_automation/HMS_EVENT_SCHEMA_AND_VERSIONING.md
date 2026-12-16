# Phase 39 — Event Schema & Versioning Specification

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Schema Validation Pipeline

Every event published to the HMS event engine undergoes automated structural and type validation before acceptance into the durable log.

1. **Required Field Verification**:
   The engine validates that all fields designated in the schema's `required` array exist in the payload. Missing fields immediately trigger an `HTTP 400 Bad Request`.
2. **Type Enforcement**:
   Validates primitive and compound types:
   - `integer`: Enforces standard integer representation.
   - `number`: Enforces float or integer representation.
   - `string`: Enforces string representation.
   - `boolean`: Enforces strict boolean flag.
3. **Payload Minimization**:
   Schemas mandate referencing identifiers (`student_id`, `room_id`, `invoice_id`) rather than dumping entire database rows into event messages, preventing payload bloat and sensitive data leakage.

---

## 2. Semantic Versioning Protocol

Event schemas follow Semantic Versioning (`MAJOR.MINOR.PATCH`):
- `PATCH`: Documentation or optional field description enhancements.
- `MINOR`: Backwards-compatible addition of optional payload attributes.
- `MAJOR`: Breaking changes, field renames, or newly mandated required properties.

### Schema Version Registry (`event_schema_versions`)
When a schema is updated:
1. Prior versions retain historical schema definitions for audit replay.
2. The `is_current` flag transitions to the new version.
3. The event envelope records the exact `event_version` under which the message was validated.
