"""
Self-Healing Engine - Phase 106.
Automatically fixes code based on test failures and performance issues.
"""

import logging
from pathlib import Path

from src.llm_client import LLMClient
from src.prompts import render

logger = logging.getLogger("SelfHealing")


class SelfHealingEngine:
    """
    Automatically fixes code based on test failures.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient(model="llama3.1:8b")

    async def propose_fix(self, file_path: str, error_report: str) -> str:
        """
        Generates a patch for a specific file based on an error report.
        """
        try:
            full_path = Path(file_path)
            if not full_path.exists():
                return ""

            source_code = full_path.read_text(encoding="utf-8")

            system_prompt = render("self_healing_architect_system")

            user_prompt = render(
                "self_healing_architect_user", FILE_PATH=file_path, SOURCE_CODE=source_code, ERROR_REPORT=error_report
            )

            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)

            fixed_code = response["content"].strip()

            # Cleaning
            if "```python" in fixed_code:
                fixed_code = fixed_code.split("```python")[1].split("```")[0].strip()
            elif "```" in fixed_code:
                fixed_code = fixed_code.split("```")[1].split("```")[0].strip()

            return fixed_code

        except Exception as e:
            logger.error(f"Failed to propose fix: {e}")
            return ""

    def apply_patch(self, file_path: str, new_content: str) -> bool:
        """
        Writes the new content to the file, creating a backup first.
        """
        try:
            full_path = Path(file_path)
            backup_path = full_path.with_suffix(full_path.suffix + ".bak")

            # Create backup
            backup_path.write_text(full_path.read_text(encoding="utf-8"), encoding="utf-8")

            # Write new content
            full_path.write_text(new_content, encoding="utf-8")
            logger.info(f"Applied patch to {file_path}. Backup created at {backup_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to apply patch: {e}")
            return False

    def rollback(self, file_path: str) -> bool:
        """
        Restores a file from its backup.
        """
        try:
            full_path = Path(file_path)
            backup_path = full_path.with_suffix(full_path.suffix + ".bak")
            if backup_path.exists():
                full_path.write_text(backup_path.read_text(encoding="utf-8"), encoding="utf-8")
                backup_path.unlink()
                logger.info(f"Rolled back {file_path} from backup.")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to rollback: {e}")
            return False
