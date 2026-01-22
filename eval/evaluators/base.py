import re


class BaseEvaluator:
    """Base class for all evaluators."""

    @property
    def name(self) -> str:
        """Return snake_case name of the evaluator (e.g. StepAccuracyEvaluator -> step_accuracy)."""
        name = self.__class__.__name__
        if name.endswith("Evaluator"):
            name = name[:-9]
        return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()

    @property
    def config_mapping(self) -> dict:
        return {}
