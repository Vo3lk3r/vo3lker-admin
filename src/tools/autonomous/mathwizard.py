from typing import Any


class MathWizard:
    async def execute(self, **kwargs) -> Any:
        def _to_float(value: Any) -> float:
            try:
                return float(value)
            except (TypeError, ValueError):
                return 0.0

        a = _to_float(kwargs.get("a", 0))
        b = _to_float(kwargs.get("b", 0))
        if kwargs.get("multiply"):
            return a * b
        return a + b
