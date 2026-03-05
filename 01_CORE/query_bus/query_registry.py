from __future__ import annotations

from typing import Dict, Iterable

from query_handler import QueryHandler


class QueryRegistry:
    def __init__(self) -> None:
        self._handlers: Dict[str, QueryHandler] = {}

    def register(self, query_name: str, handler: QueryHandler) -> None:
        if not query_name:
            raise ValueError("Query name cannot be empty.")
        if not callable(handler):
            raise TypeError("Handler must be callable.")
        self._handlers[query_name] = handler

    def get_handler(self, query_name: str) -> QueryHandler:
        try:
            return self._handlers[query_name]
        except KeyError as exc:
            raise KeyError(f"No handler registered for query '{query_name}'.") from exc

    def has_handler(self, query_name: str) -> bool:
        return query_name in self._handlers

    def list_queries(self) -> Iterable[str]:
        return tuple(sorted(self._handlers.keys()))
