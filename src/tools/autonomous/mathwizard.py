from typing import Any


class MathWizard:
    async def execute(self, **kwargs) -> Any:
        a = kwargs.get("a", 0)
        b = kwargs.get("b", 0)
        if kwargs.get("multiply"):
            return a * b
        return a + b
