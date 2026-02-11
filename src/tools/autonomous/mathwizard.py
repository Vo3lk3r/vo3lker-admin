from typing import Any


class MathWizard:
    @staticmethod
    def _to_number(value: Any) -> float:
        try:
            return float(value)
        except Exception:
            return 0.0

    async def execute(self, **kwargs) -> Any:
        a = self._to_number(kwargs.get("a", 0))
        b = self._to_number(kwargs.get("b", 0))
        if kwargs.get("multiply"):
            return a * b
        return a + b
