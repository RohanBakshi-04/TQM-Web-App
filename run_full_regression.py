"""Full Regression Test Suite Runner for Enterprise HMS Final Remediation.

Discovers all test cases in backend/tests and executes them, streaming results to
both stdout and ../FINAL_REMEDIATION_EVIDENCE/RAW_TEST_EXECUTION.log.
"""

import os
import sys
import time
import unittest

app_dir = os.path.dirname(os.path.abspath(__file__))
log_path = os.path.abspath(os.path.join(app_dir, "..", "FINAL_REMEDIATION_EVIDENCE", "RAW_TEST_EXECUTION.log"))

os.environ["PYTHONPATH"] = app_dir + os.pathsep + os.environ.get("PYTHONPATH", "")
sys.path.insert(0, app_dir)
os.chdir(app_dir)

class TeeStream:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            s.write(data)
            s.flush()

    def flush(self):
        for s in self.streams:
            s.flush()

def main():
    with open(log_path, "w", encoding="utf-8") as f:
        tee = TeeStream(sys.stderr, f)
        f.write(f"=== HMS FULL REGRESSION EXECUTION LOG ===\n")
        f.write(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}\n")
        f.write(f"Target Directory: {app_dir}/backend/tests\n\n")

        loader = unittest.TestLoader()
        suite = loader.discover("backend/tests")
        f.write(f"Discovered Tests: {suite.countTestCases()}\n")
        f.write("-" * 70 + "\n")

        runner = unittest.TextTestRunner(stream=tee, verbosity=2)
        start_time = time.time()
        result = runner.run(suite)
        elapsed = time.time() - start_time

        f.write("\n" + "=" * 70 + "\n")
        f.write(f"Ran {result.testsRun} tests in {elapsed:.3f}s\n")
        f.write(f"Errors: {len(result.errors)}, Failures: {len(result.failures)}, Skipped: {len(result.skipped)}\n")
        f.write(f"Overall Status: {'PASSED' if result.wasSuccessful() else 'FAILED'}\n")

    sys.exit(0 if result.wasSuccessful() else 1)

if __name__ == "__main__":
    main()
