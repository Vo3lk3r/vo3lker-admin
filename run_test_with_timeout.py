import os
import sys
import threading

import pytest


def run_test():
    print("Starting test run...")
    # Add current dir to sys.path
    sys.path.append(os.getcwd())

    # Use -s to see all output, -v for verbosity
    exit_code = pytest.main(["tests/core/test_cost_control.py", "-s", "-v", "-k", "test_llm_client_enforces_budget"])
    print(f"Test run finished with exit code: {exit_code}")


if __name__ == "__main__":
    test_thread = threading.Thread(target=run_test)
    test_thread.start()

    timeout = 30  # 30 seconds timeout
    test_thread.join(timeout)

    if test_thread.is_alive():
        print(f"TEST HANG DETECTED after {timeout} seconds!")
        # We can't easily kill the thread but we can at least exit the script
        os._exit(1)
