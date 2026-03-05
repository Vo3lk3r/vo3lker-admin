from __future__ import annotations

from typing import Any, Dict

from query_handler import QueryResult


class ResultFormatter:
    @staticmethod
    def format(result: QueryResult) -> Dict[str, Any]:
        payload = result.to_dict()
        if result.success:
            payload["status"] = "ok"
        else:
            payload["status"] = "error"
        return payload
