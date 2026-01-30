class AutoTool_8bb1d113:
    """A tool that returns the current system time in a formatted string."""

    def __init__(self) -> None:
        """Initialize the AutoTool_8bb1d113 instance."""
        pass

    async def execute(self) -> str:
        """Return the current system time in a formatted string.

        Returns:
            str: The current system time formatted as 'YYYY-MM-DD HH:MM:SS'.
        """
        from datetime import datetime

        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return current_time
