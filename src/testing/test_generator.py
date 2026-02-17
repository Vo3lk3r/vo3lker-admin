"""
Autonomous Test Generator - Phase 105.
Generates and executes pytest files for identified blindspots and edge cases.
"""

import logging
import subprocess
from pathlib import Path
from typing import Any

from src.llm_client import LLMClient
from src.prompts import render

logger = logging.getLogger("TestGenerator")


class TestGenerator:
    """
    Generates pytest files based on source code and edge-case descriptions.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient(model="llama3.1:8b")
        self.generated_tests_dir = Path("tests/generated")
        self.generated_tests_dir.mkdir(parents=True, exist_ok=True)

    async def generate_test_for_file(self, file_path: str, scenario: str) -> str:
        """
        Generates a pytest file for a specific source file and scenario.
        """
        try:
            full_path = Path(file_path)
            if not full_path.exists():
                return f"Fehler: Datei {file_path} nicht gefunden."

            source_code = full_path.read_text(encoding="utf-8")

            system_prompt = render("test_engineer_system")

            user_prompt = render("test_engineer_user", FILE_PATH=file_path, SOURCE_CODE=source_code, SCENARIO=scenario)

            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)
            test_code = response.get("content", "") if isinstance(response, dict) else response
            test_code = str(test_code or "").strip()

            # Basic cleaning if LLM ignored instructions
            if "```python" in test_code:
                test_code = test_code.split("```python")[1].split("```")[0].strip()
            elif "```" in test_code:
                test_code = test_code.split("```")[1].split("```")[0].strip()
            if not test_code:
                return ""

            # Generate filename
            safe_name = full_path.stem.replace(".", "_")
            test_file_path = self.generated_tests_dir / f"test_gen_{safe_name}.py"

            test_file_path.write_text(test_code, encoding="utf-8")
            logger.info(f"Generated test file: {test_file_path}")

            return str(test_file_path)

        except Exception as e:
            logger.error(f"Failed to generate test: {e}")
            return ""

    def run_test(self, test_file_path: str) -> dict[str, Any]:
        """
        Executes a generated test file and returns the result.
        """
        try:
            test_path = Path(test_file_path)
            if not test_path.exists():
                return {"success": False, "error": f"Test file not found: {test_file_path}", "exit_code": -1}
            logger.info(f"Running generated test: {test_file_path}")
            result = subprocess.run(
                ["pytest", test_file_path, "-v", "--tb=short"], capture_output=True, text=True, timeout=60
            )

            success = result.returncode == 0
            return {"success": success, "output": result.stdout, "error": result.stderr, "exit_code": result.returncode}
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Test timed out after 60s", "exit_code": -1}
        except Exception as e:
            return {"success": False, "error": str(e), "exit_code": -1}
