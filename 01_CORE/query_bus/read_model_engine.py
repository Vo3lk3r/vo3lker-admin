from __future__ import annotations

from typing import Any, Callable, Dict

from query_handler import QueryRequest


ReadProvider = Callable[[QueryRequest], Dict[str, Any]]


class ReadModelEngine:
    def __init__(self) -> None:
        self._providers: Dict[str, ReadProvider] = {}

    def register_provider(self, provider_name: str, provider: ReadProvider) -> None:
        if not callable(provider):
            raise TypeError("Read model provider must be callable.")
        self._providers[provider_name] = provider

    def retrieve(self, request: QueryRequest) -> Dict[str, Any]:
        results: Dict[str, Any] = {}
        for name, provider in self._providers.items():
            results[name] = provider(request)
        return results
