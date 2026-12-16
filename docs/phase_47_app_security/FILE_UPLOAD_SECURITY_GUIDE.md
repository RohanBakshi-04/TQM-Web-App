# Module 4.32: File Upload, Storage & Download Security Guide

### 1. File Handling Architecture

The HMS handles critical documentation, including resident admission forms, identity proofs, medical records, invoices, and certificates. To eliminate remote code execution (RCE) and directory traversal, the system enforces strict confinement and inspection.

```mermaid
flowchart TD
    User([User / Resident]) -->|Upload File Payload| UploadAPI[/api/v1/documents/upload]
    UploadAPI --> SanitizeName[1. Sanitize Filename: Strip .., /, \\, nulls]
    SanitizeName --> ExtCheck{2. Check Prohibited Executable Extensions}
    
    ExtCheck -->|Blocked: .exe, .sh, .py, etc.| Reject1[HTTP 400: Prohibited Extension]
    ExtCheck -->|Allowed: .pdf, .png, etc.| SizeCheck{3. Check Size <= 15MB}
    
    SizeCheck -->|Oversized| Reject2[HTTP 400: Size Exceeds Limit]
    SizeCheck -->|Size OK| BufferScan[4. Scan Buffer for MZ Header & Script Tags]
    
    BufferScan -->|Threat Detected| Reject3[HTTP 400: Malware Signature Detected]
    BufferScan -->|Buffer Clean| PathConfine[5. Confine Path: commonpath UPLOAD_BASE_DIR]
    
    PathConfine --> Disk[(Isolated Storage on Disk)]
    PathConfine --> DB[(document_versions)]
```

---

### 2. Defensive Controls

#### 2.1 Filename Sanitization
User-provided filenames are processed via `FileSecurityService.sanitize_filename`:
- Directory separators (`/`, `\`) are stripped via `os.path.basename`.
- Null bytes (`\x00`) and control characters are removed.
- Unicode characters are normalized using NFKD.
- Consecutive dots (`..`) are collapsed.
- Length is truncated to a safe maximum of 200 characters.

#### 2.2 Strict Path Confinement
Paths are verified using `FileSecurityService.validate_and_confine_path`:
```python
base = os.path.abspath(UPLOAD_BASE_DIR)
resolved = os.path.abspath(target_path)
if os.path.commonpath([base, resolved]) != base:
    raise HTTPException(400, "Path traversal detected.")
```
This guarantees that absolute target paths cannot traverse outside `UPLOAD_BASE_DIR`.

#### 2.3 Prohibited Executable Extensions
The following extensions are strictly rejected regardless of user role:
`.exe`, `.dll`, `.bat`, `.sh`, `.cmd`, `.py`, `.js`, `.php`, `.vbs`, `.ps1`, `.msi`, `.scr`, `.com`, `.jar`, `.pif`, `.cpl`, `.reg`.

Allowed extensions:
`.pdf`, `.png`, `.jpg`, `.jpeg`, `.doc`, `.docx`, `.xls`, `.xlsx`, `.csv`, `.txt`.

#### 2.4 Binary Magic Byte & Script Screening
Even if a file has a `.pdf` extension, `FileSecurityService.scan_file_buffer` inspects the initial byte headers:
- Windows PE executables starting with `MZ` or Linux executables starting with `\x7fELF` are rejected.
- Embedded `<script` tags or `javascript:` URI vectors inside documents or SVG/images are blocked.

---

### 3. Secure Download Streaming

- **Authentication Required**: Anonymous file downloads are rejected.
- **Ownership & IDOR Verification**: Students can only stream their own documents or documents explicitly marked `sensitivity_level = 'Public'`.
- **Active Access Grants**: Cross-user document viewing requires an unexpired row in `document_access_grants`.
- **Direct Execution Blocked**: File responses stream with appropriate MIME types and `X-Content-Type-Options: nosniff`.
