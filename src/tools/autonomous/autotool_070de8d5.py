from __future__ import annotations

import asyncio
from pathlib import Path


class AutoTool_070de8d5:  # noqa: N801
    """
    AutoTool_070de8d5 is a tool designed to create a text file with a specific content.

    This tool will create a file named 'phase114_test.txt' and write the string 'VO3LK3R' into it.
    """

    async def execute(self, *, file_name: str = "phase114_test.txt", content: str = "VO3LK3R") -> str:
        """
        Asynchronously creates a file named 'phase114_test.txt' and writes 'VO3LK3R' into it.

        This method handles the file creation and writing process. It ensures that the file is created
        in the current working directory. If the file already exists, it will be overwritten.
        """
        target = Path(str(file_name or "phase114_test.txt"))
        payload = str(content or "VO3LK3R")

        def _write():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(payload, encoding="utf-8")

        await asyncio.to_thread(_write)
        return str(target)
