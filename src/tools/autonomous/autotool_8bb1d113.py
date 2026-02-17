from datetime import datetime


class AutoTool_8bb1d113:  # noqa: N801
    """A tool that returns the current system time in a formatted string."""

    def __init__(self) -> None:
        """Initialize the AutoTool_8bb1d113 instance."""
        pass

    @staticmethod
    def _format_time(now: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
        try:
            return now.strftime(fmt)
        except Exception:
            return now.strftime("%Y-%m-%d %H:%M:%S")

    async def execute(self) -> str:
        """Return the current system time in a formatted string.

        Returns:
            str: The current system time formatted as 'YYYY-MM-DD HH:MM:SS'.
        """
        now = datetime.now()
        return self._format_time(now)
