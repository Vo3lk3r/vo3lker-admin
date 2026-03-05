from __future__ import annotations


def handle_errors(exc: Exception, context: dict | None = None) -> dict:
  return {
    "ok": False,
    "error_type": type(exc).__name__,
    "message": str(exc),
    "context": context or {},
  }
