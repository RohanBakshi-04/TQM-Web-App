# Restricted Visitors & Denied Entry Technical Manual

## 1. Anti-Blacklist Security Policy
To prevent arbitrary or discriminatory exclusion of campus visitors, HMS Enterprise replaces crude "blacklists" with formal, auditable **Restriction Orders** (`visitor_restrictions`).

```mermaid
stateDiagram-v2
    [*] --> Active_Warning: Security Incident / Misconduct
    Active_Warning --> Temporary_Denial: Escalation / Repeated Breach
    Temporary_Denial --> Indefinite_Bar: Serious Violence / Criminal Act
    Temporary_Denial --> Appealed_Under_Review: Formal Grievance Lodged
    Appealed_Under_Review --> Revoked: Warden / Committee Exoneration
    Temporary_Denial --> Expired: End Date Reached
    Revoked --> [*]
    Expired --> [*]
```

## 2. Severity Tiers
1. **Warning**: Visitor is permitted campus entry, but security officers receive an advisory notice on scan.
2. **Temporary_Denial**: Visitor is strictly prohibited from campus ingress between `start_date` and `end_date`.
3. **Indefinite_Bar**: Indefinite exclusion requiring Executive Committee review to revoke.

## 3. Pre-Registration & Gate Ingress Enforcement
Whenever a pre-registration or walk-in is submitted:
1. System queries active restrictions by visitor phone number and government ID.
2. If an active `Temporary_Denial` or `Indefinite_Bar` exists, registration is immediately halted:
   `HTTP 400 Bad Request: "Denied Entry: Visitor phone X is under active Temporary_Denial. Reason: Y."`
3. If an unauthorized individual attempts forced gate entry, the officer logs a `Denied` entry movement with explicit denial reason.
