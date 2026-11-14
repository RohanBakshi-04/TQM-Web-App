import io
import os
import sys
import time
import unittest
from datetime import datetime

def run_regression():
    start_time = datetime.now()
    start_perf = time.perf_counter()

    print(f"=== FULL REGRESSION TEST RUN INITIATED ===")
    print(f"Start Timestamp: {start_time.isoformat()}")

    loader = unittest.TestLoader()
    suite = loader.discover("backend/tests", pattern="test_*.py")

    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2)
    result = runner.run(suite)

    end_perf = time.perf_counter()
    end_time = datetime.now()
    duration_s = end_perf - start_perf

    output = stream.getvalue()

    summary = f"""
======================================================================
FULL REGRESSION TEST EXECUTION SUMMARY
======================================================================
Start Time      : {start_time.strftime('%Y-%m-%d %H:%M:%S')}
End Time        : {end_time.strftime('%Y-%m-%d %H:%M:%S')}
Duration        : {duration_s:.3f} seconds
Total Discovered: {result.testsRun}
Passed          : {result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)}
Failed          : {len(result.failures)}
Errors          : {len(result.errors)}
Skipped         : {len(result.skipped)}
Exit Code       : {0 if result.wasSuccessful() else 1}
Status          : {"SUCCESS (100% PASS RATE)" if result.wasSuccessful() else "FAILED"}
======================================================================
"""
    print(summary)

    with open("FULL_REGRESSION_TEST_RUN.log", "w", encoding="utf-8") as f:
        f.write(summary + "\n\n" + output)

    return 0 if result.wasSuccessful() else 1

if __name__ == "__main__":
    code = run_regression()
    sys.exit(code)
