# HMS Cryptographic No-Dues Certificate Documentation

## 1. Overview
The No-Dues Certificate is an official, digitally verifiable institutional document issued to a resident upon successful completion of all departmental clearances, physical room exit inspection, and bed release.

## 2. Cryptographic Security & Anti-Tamper Verification
Every certificate issued generates an authoritative SHA-256 cryptographic digest:
$$\text{Hash} = \text{SHA-256}(\text{cert\_number} \parallel \text{student\_id} \parallel \text{allocation\_id} \parallel \text{checkout\_id} \parallel \text{issue\_date})$$

This cryptographic hash is stored in `no_dues_certificates.verification_hash` and encoded into the certificate's verification payload.

## 3. Certificate Reference Code
Certificates use the unique enterprise identifier format:
`HMS-NDC-YYYYMM-XXXXXX` (e.g., `HMS-NDC-202611-968CA5`).

## 4. Public Authenticity Verification API
Any external party (academic registrar, corporate employer, scholarship foundation) can verify certificate validity without authentication:
- **Endpoint**: `GET /api/v1/clearance/certificates/{code_or_hash}/verify`
- **Lookup Support**: Accepts either the certificate reference code or the 64-character SHA-256 hash.
- **Response**: Returns authentic status (`is_authentic: true`), student enrollment, issue date, clearance confirmation summaries, and issuing officer metadata.
