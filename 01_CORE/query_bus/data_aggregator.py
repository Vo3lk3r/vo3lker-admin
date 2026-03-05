from __future__ import annotations

from typing import Any, Dict, Iterable


class DataAggregator:
    @staticmethod
    def aggregate(chunks: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
        merged: Dict[str, Any] = {}
        for chunk in chunks:
            for key, value in chunk.items():
                if key in merged and isinstance(merged[key], list) and isinstance(value, list):
                    merged[key] = [*merged[key], *value]
                elif key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                    merged[key] = {**merged[key], **value}
                else:
                    merged[key] = value
        return merged
