from __future__ import annotations

from query_handler import QueryHandler, QueryRequest
from query_registry import QueryRegistry


class QueryRouter:
    def __init__(self, registry: QueryRegistry) -> None:
        self._registry = registry

    def route(self, request: QueryRequest) -> QueryHandler:
        return self._registry.get_handler(request.name)
