from __future__ import annotations


class ROIAnalyzer:
    @staticmethod
    def calculate_roi(capital: float, return_value: float) -> float:
        if capital <= 0:
            return 0.0
        return float((return_value - capital) / capital)
