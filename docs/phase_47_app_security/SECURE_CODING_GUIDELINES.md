# Module 4.32: HMS Secure Coding Guidelines

### 1. Fundamental Principles

All HMS code must adhere to defensive engineering principles:
1. **Never Trust Client Input**: Frontend validation is an ergonomics enhancement; all validation must occur server-side.
2. **Parameterized Queries Exclusively**: Dynamic SQL concatenation is strictly forbidden. Placeholders (`?`) with matched parameter tuples must be used.
3. **Explicit Authorization on Every Route**: Every sensitive API endpoint must enforce authentication and role permissions.
4. **Confined File Operations**: Storage paths must be verified with `os.path.commonpath()` before reading, writing, or streaming.
5. **Fail Closed**: In the event of an unhandled exception or parsing ambiguity, the system must deny access and return a sanitized error response.

---

### 2. Input Validation Standards

```python
# GOOD: Explicit Pydantic schema with strict boundary validation
class ResidentRoomTransferDTO(BaseModel):
    resident_id: int = Field(..., gt=0, description="Positive resident identifier")
    target_room_id: int = Field(..., gt=0)
    reason: str = Field(..., min_length=5, max_length=500)
    effective_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")

# BAD: Unbounded dictionaries or untyped request bodies
@router.post("/transfer")
def transfer(data: dict):
    # Vulnerable to missing fields, unexpected types, and denial of service
    pass
```

---

### 3. Database Interaction Standards

```python
# GOOD: Parameterized query with explicit tuple parameters
cursor.execute(
    "SELECT id, room_number, capacity FROM rooms WHERE hostel_id = ? AND status = ?;",
    (hostel_id, "Active")
)

# BAD: String interpolation (Vulnerable to SQL Injection)
cursor.execute(f"SELECT * FROM rooms WHERE hostel_id = '{hostel_id}';")
```

---

### 4. File Path Traversal Defense

```python
# GOOD: Validating path confinement inside UPLOAD_BASE_DIR
from backend.app.services.app_security_service import FileSecurityService, UPLOAD_BASE_DIR

clean_filename = FileSecurityService.sanitize_filename(user_provided_name)
safe_target_path = FileSecurityService.validate_and_confine_path(destination_path, UPLOAD_BASE_DIR)

# BAD: Direct path joining without confinement verification
target = os.path.join(UPLOAD_BASE_DIR, user_input_path)
# An input like "../../windows/system32/cmd.exe" escapes the root!
```

---

### 5. Sensitive Data Redaction in Logging & Errors

- **Do Not Log**: Passwords, password hashes, access tokens, refresh tokens, TOTP secrets, or payment credentials.
- **Sanitize Global Exceptions**: Unhandled 500 errors must mask database filenames (`hostel_web.db`), SQL syntax messages, and Python tracebacks.
