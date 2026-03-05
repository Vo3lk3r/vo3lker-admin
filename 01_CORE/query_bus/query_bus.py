from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union

from cache_layer import CacheLayer
from data_aggregator import DataAggregator
from permission_layer import PermissionLayer
from query_handler import QueryRequest, QueryResult
from query_registry import QueryRegistry
from query_router import QueryRouter
from query_validator import QueryRule, QueryValidator
from read_model_engine import ReadModelEngine
from result_formatter import ResultFormatter


class QueryBus:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.registry = QueryRegistry()
        self.router = QueryRouter(self.registry)
        self.validator = QueryValidator()
        self.permissions = PermissionLayer()
        self.cache = CacheLayer(default_ttl_seconds=120)
        self.read_model = ReadModelEngine()
        self.aggregator = DataAggregator()
        self.formatter = ResultFormatter()
        self.logger = self._build_logger(log_file)
        self.metrics = {
            "total_queries": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "validation_failures": 0,
            "permission_denied": 0,
            "errors": 0,
        }

    def register_query(self, query_name: str, handler, validator: Optional[QueryRule] = None) -> None:
        self.registry.register(query_name, handler)
        if validator is not None:
            self.validator.register_rule(query_name, validator)
        self.logger.info("Registered query: %s", query_name)

    def set_permissions(self, query_name: str, callers) -> None:
        self.permissions.allow(query_name, callers)

    def register_read_provider(self, name: str, provider) -> None:
        self.read_model.register_provider(name, provider)

    def ask(self, query: Union[QueryRequest, Dict[str, Any]], cache_ttl_seconds: Optional[int] = None) -> Dict[str, Any]:
        request = self._coerce_request(query)
        self.metrics["total_queries"] += 1

        if not self.registry.has_handler(request.name):
            self.metrics["errors"] += 1
            return self.formatter.format(QueryResult(False, request.name, error=f"No handler registered for query '{request.name}'.", correlation_id=request.correlation_id))

        allowed = self.permissions.is_allowed(request)
        if not allowed:
            self.metrics["permission_denied"] += 1
            result = QueryResult(False, request.name, error=f"Caller '{request.caller}' is not allowed for query '{request.name}'.", correlation_id=request.correlation_id)
            self.logger.warning("Permission denied for query '%s' caller '%s'.", request.name, request.caller)
            return self.formatter.format(result)

        valid, err = self.validator.validate(request)
        if not valid:
            self.metrics["validation_failures"] += 1
            result = QueryResult(False, request.name, error=err, correlation_id=request.correlation_id)
            self.logger.warning("Validation failed for '%s': %s", request.name, err)
            return self.formatter.format(result)

        cache_key = self.cache.build_key(request.name, request.params, request.caller)
        cached = self.cache.get(cache_key)
        if cached is not None:
            self.metrics["cache_hits"] += 1
            result = QueryResult(True, request.name, data=cached, cache_hit=True, correlation_id=request.correlation_id)
            self.logger.info("Cache hit for query '%s'.", request.name)
            return self.formatter.format(result)

        self.metrics["cache_misses"] += 1
        try:
            handler = self.router.route(request)
            primary_data = handler(request)
            module_data = self.read_model.retrieve(request)
            aggregated = self.aggregator.aggregate([
                {"query": primary_data},
                {"modules": module_data},
            ])
            self.cache.set(cache_key, aggregated, ttl_seconds=cache_ttl_seconds)
            result = QueryResult(True, request.name, data=aggregated, cache_hit=False, correlation_id=request.correlation_id)
            self.logger.info("Executed query '%s' successfully.", request.name)
            return self.formatter.format(result)
        except Exception as exc:
            self.metrics["errors"] += 1
            self.logger.exception("Query '%s' failed: %s", request.name, exc)
            result = QueryResult(False, request.name, error=str(exc), correlation_id=request.correlation_id)
            return self.formatter.format(result)

    def get_metrics(self) -> Dict[str, int]:
        return dict(self.metrics)

    @staticmethod
    def _coerce_request(query: Union[QueryRequest, Dict[str, Any]]) -> QueryRequest:
        if isinstance(query, QueryRequest):
            return query
        if not isinstance(query, dict):
            raise TypeError("Query must be a QueryRequest or a query dictionary.")
        return QueryRequest(
            name=query.get("name", ""),
            params=query.get("params", {}),
            caller=query.get("caller", "system"),
            correlation_id=query.get("correlation_id"),
            metadata=query.get("metadata", {}),
        )

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("query_bus.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.query_bus")
        logger.setLevel(logging.INFO)
        if not any(
            isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == target
            for handler in logger.handlers
        ):
            handler = logging.FileHandler(target, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.propagate = False
        return logger
