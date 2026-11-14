import os
import sys
import time
import unittest
from datetime import datetime

def run_playwright_suite():
    start_time = datetime.now()
    start_perf = time.perf_counter()

    print(f"=== PLAYWRIGHT BROWSER ACCEPTANCE SUITE INITIATED ===")
    print(f"Start Timestamp: {start_time.isoformat()}")

    loader = unittest.TestLoader()
    suite1 = loader.loadTestsFromName("backend.tests.test_browser_acceptance")
    suite2 = loader.loadTestsFromName("backend.tests.test_m52_ten_module_e2e_playwright")
    combined_suite = unittest.TestSuite([suite1, suite2])

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(combined_suite)

    end_perf = time.perf_counter()
    end_time = datetime.now()
    duration_s = end_perf - start_perf

    summary = f"""
======================================================================
PLAYWRIGHT BROWSER ACCEPTANCE EXECUTION SUMMARY
======================================================================
Start Time      : {start_time.strftime('%Y-%m-%d %H:%M:%S')}
End Time        : {end_time.strftime('%Y-%m-%d %H:%M:%S')}
Duration        : {duration_s:.3f} seconds
Total Executed  : {result.testsRun}
Passed          : {result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)}
Failed          : {len(result.failures)}
Errors          : {len(result.errors)}
Skipped         : {len(result.skipped)}
Exit Code       : {0 if result.wasSuccessful() else 1}
Status          : {"SUCCESS (100% PASS RATE)" if result.wasSuccessful() else "FAILED"}
======================================================================
"""
    print(summary)

    with open("PLAYWRIGHT_ACCEPTANCE_EXECUTION.log", "w", encoding="utf-8") as f:
        f.write(summary)

    return 0 if result.wasSuccessful() else 1

if __name__ == "__main__":
    code = run_playwright_suite()
    sys.exit(code)
