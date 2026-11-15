import os
import sys
import hashlib
import subprocess
import string

def is_hex64(s: str) -> bool:
    if len(s) != 64:
        return False
    return all(c in string.hexdigits for c in s)

def run_manifest_verification():
    # 1. Get Git revision
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
        branch = subprocess.check_output(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], text=True).strip()
    except Exception:
        commit = "UNKNOWN"
        branch = "UNKNOWN"

    print("======================================================================")
    print("M5.2 IMMUTABLE SOURCE MANIFEST REPRODUCIBLE VERIFICATION")
    print("======================================================================")
    print(f"Git Branch        : {branch}")
    print(f"Git Commit (HEAD) : {commit}")
    print("Manifest File     : M52_IMMUTABLE_SYSTEM_MANIFEST.sha256")
    print("----------------------------------------------------------------------")

    manifest_path = "M52_IMMUTABLE_SYSTEM_MANIFEST.sha256"
    if not os.path.exists(manifest_path):
        print(f"[!] FATAL: Manifest file not found: {manifest_path}")
        sys.exit(1)

    with open(manifest_path, "r", encoding="utf-8") as f:
        raw_lines = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    matched = []
    modified = []
    missing = []
    malformed = []
    manifest_files = set()

    for line in raw_lines:
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            malformed.append({
                "line": line,
                "reason": "Malformed syntax: Expected '<hash>  <filepath>'"
            })
            continue

        expected_hash, filepath = parts[0].strip(), parts[1].strip()

        if not is_hex64(expected_hash):
            malformed.append({
                "line": line,
                "reason": f"Invalid hash: Expected 64-char hexadecimal SHA-256 digest, got '{expected_hash}'"
            })
            continue

        norm_path = os.path.normpath(filepath)
        manifest_files.add(norm_path)

        if not os.path.exists(filepath):
            missing.append(filepath)
            continue

        try:
            with open(filepath, "rb") as fp:
                actual_hash = hashlib.sha256(fp.read()).hexdigest()
        except Exception as e:
            modified.append({
                "file": filepath,
                "expected": expected_hash,
                "actual": f"READ_ERROR: {e}"
            })
            continue

        if actual_hash == expected_hash:
            matched.append(filepath)
        else:
            modified.append({
                "file": filepath,
                "expected": expected_hash,
                "actual": actual_hash
            })

    # Check for unexpected source files in backend/app, backend/tests, frontend
    source_dirs = ["backend/app", "backend/tests", "frontend"]
    unexpected = []
    for sdir in source_dirs:
        if not os.path.exists(sdir):
            continue
        for root, _, files in os.walk(sdir):
            if "__pycache__" in root or ".pytest_cache" in root:
                continue
            for fname in files:
                if fname.endswith((".py", ".html", ".js", ".css")):
                    rel_path = os.path.normpath(os.path.join(root, fname)).replace("\\", "/")
                    if os.path.normpath(rel_path) not in manifest_files:
                        unexpected.append(rel_path)

    total_valid = len(raw_lines) - len(malformed)
    match_pct = (len(matched) / total_valid * 100.0) if total_valid > 0 else 0.0

    print(f"Total Manifest Entries : {len(raw_lines)}")
    print(f"Cryptographic Matches  : {len(matched)} / {total_valid} ({match_pct:.1f}%)")
    print(f"Modified Files         : {len(modified)}")
    print(f"Missing Files          : {len(missing)}")
    print(f"Unexpected Files       : {len(unexpected)}")
    print(f"Malformed Entries      : {len(malformed)}")

    if modified:
        print("\n[!] MODIFIED FILES DETECTED:")
        for m in modified:
            print(f"  - {m['file']}")
            print(f"    Expected : {m['expected']}")
            print(f"    Actual   : {m['actual']}")

    if missing:
        print("\n[!] MISSING FILES DETECTED:")
        for mis in missing:
            print(f"  - {mis}")

    if unexpected:
        print("\n[!] UNEXPECTED SOURCE FILES DETECTED (Not in manifest):")
        for u in unexpected:
            print(f"  - {u}")

    if malformed:
        print("\n[!] MALFORMED MANIFEST ENTRIES DETECTED:")
        for mal in malformed:
            print(f"  - Line: '{mal['line']}'")
            print(f"    Reason: {mal['reason']}")

    print("======================================================================")

    # All checks must strictly pass
    is_success = (
        len(modified) == 0 and
        len(missing) == 0 and
        len(unexpected) == 0 and
        len(malformed) == 0 and
        len(matched) == len(raw_lines)
    )

    if is_success:
        print(f"VERIFICATION STATUS: SUCCESS (All {len(matched)} source artifacts verified, 0 discrepancies)")
        print("======================================================================")
        return True
    else:
        print("VERIFICATION STATUS: FAILED (Integrity or manifest violations detected)")
        print("======================================================================")
        return False

if __name__ == "__main__":
    success = run_manifest_verification()
    sys.exit(0 if success else 1)
