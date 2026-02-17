import os
import subprocess
import sys

import pytest


@pytest.mark.skipif(os.getenv("VO3LK3R_RUN_STRESS") != "1", reason="VO3LK3R_RUN_STRESS not set")
def test_soak_script_runs():
    result = subprocess.run(
        [sys.executable, "tools/soak_test.py", "--iterations", "2", "--task-count", "2", "--sleep", "0.01"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
