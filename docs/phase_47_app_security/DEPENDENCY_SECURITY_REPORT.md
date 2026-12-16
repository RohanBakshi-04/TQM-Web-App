# Module 4.32: Dependency & Supply Chain Security Audit Report

### 1. Supply Chain Architecture & Inventory

The HMS Enterprise Edition maintains a lean, hardened dependency profile. By deliberately avoiding unnecessary third-party packages, the application minimizes external attack surfaces and supply chain vulnerability vectors.

```mermaid
graph LR
    subgraph PythonStandardLib [Python Standard Library (Core Security)]
        SL1[hmac & hashlib: RFC 6238 TOTP & SHA-256 Chains]
        SL2[struct & base64: Token Encoding & Truncation]
        SL3[secrets: Cryptographic Nonces & Salt Generation]
        SL4[sqlite3: Native Relational Engine]
    end

    subgraph ExternalDependencies [Curated External Dependencies]
        EXT1[fastapi: Modern ASGI Framework]
        EXT2[uvicorn: High-Performance Server]
        EXT3[pydantic: Schema Validation & DTOs]
        EXT4[bcrypt: Password Hashing Cost 12]
        EXT5[pyjwt: RFC 7519 JWT Signing]
    end
```

---

### 2. Dependency Vulnerability Inventory

| Package Name | Specified Version | Purpose & Scope | Known Critical CVEs | Supply Chain Risk |
| :--- | :--- | :--- | :---: | :---: |
| **fastapi** | `>=0.110.0` | ASGI Web Framework & Routing | None | Low (Active Foundation) |
| **uvicorn** | `>=0.28.0` | Production ASGI Server Engine | None | Low (Standard Engine) |
| **pydantic** | `>=2.0.0` | Strict Schema & DTO Validation | None | Low (Robust V2) |
| **bcrypt** | `>=4.0.0` | Password Cryptographic Hashing | None | Low (Industry Standard) |
| **pyjwt** | `>=2.8.0` | JSON Web Token Signature Verification | None | Low (Actively Maintained) |
| **python-dotenv** | `>=1.0.0` | Environment Configuration Parsing | None | Low (Utility) |
| **httpx** | `>=0.27.0` | HTTP Client & Test Client Integration | None | Low (Async Standard) |

---

### 3. Supply Chain Security Recommendations

1. **Pin Exact Minor Versions in Production**: In production deployment environments, use explicit package pinning (`==`) in lockfiles to ensure fully reproducible builds.
2. **Automate Dependency Auditing**: Integrate GitHub Dependabot or `pip-audit` in CI/CD pipelines to scan for newly disclosed CVEs on a weekly cadence.
3. **Zero Untrusted Plugins**: Do not install unverified third-party FastAPI middleware or extensions that intercept request byte streams.
