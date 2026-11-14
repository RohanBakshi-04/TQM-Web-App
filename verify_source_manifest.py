import os
import hashlib
import subprocess

def run_manifest_verification():
    # 1. Get Git revision
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
        branch = subprocess.check_output(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], text=True).strip()
    except Exception as e:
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
    with open(manifest_path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    matched = []
    modified = []
    missing = []
    manifest_files = set()

    for line in lines:
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            continue
        expected_hash, filepath = parts
        filepath = filepath.strip()
        manifest_files.add(os.path.normpath(filepath))

        if not os.path.exists(filepath):
            missing.append(filepath)
            continue

        with open(filepath, "rb") as fp:
            actual_hash = hashlib.sha256(fp.read()).hexdigest()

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
        for root, _, files in os.walk(sdir):
            if "__pycache__" in root or ".pytest_cache" in root:
                continue
            for fname in files:
                if fname.endswith((".py", ".html", ".js", ".css")):
                    rel_path = os.path.normpath(os.path.join(root, fname)).replace("\\", "/")
                    if os.path.normpath(rel_path) not in manifest_files:
                        unexpected.append(rel_path)

    print(f"Total Manifest Entries : {len(lines)}")
    print(f"Cryptographic Matches  : {len(matched)} / {len(lines)} ({len(matched)/len(lines)*100:.1f}%)")
    print(f"Modified Files         : {len(modified)}")
    print(f"Missing Files          : {len(missing)}")
    print(f"Unexpected Files       : {len(unexpected)}")

    if modified:
        print("\n[!] MODIFIED FILES:")
        for m in modified:
            print(f"  - {m['file']}")
            print(f"    Expected : {m['expected']}")
            print(f"    Actual   : {m['actual']}")

    if missing:
        print("\n[!] MISSING FILES:")
        for mis in missing:
            print(f"  - {mis}")

    if unexpected:
        print("\n[!] UNEXPECTED SOURCE FILES (Not in manifest):")
        for u in unexpected:
            print(f"  - {u}")

    print("======================================================================")
    return len(modified) == 0 and len(missing) == 0

if __name__ == "__main__":
    run_manifest_verification()
