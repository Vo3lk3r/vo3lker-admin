"""Connector layer (interfaces + file-based mocks).

No external deps; connectors are deterministic and offline.
"""

from __future__ import annotations

from .base import Connector
from .email_mock import EmailMockConnector
from .eml import EmlConnector
from .telegram_export import TelegramExportConnector
from .telegram_mock import TelegramMockConnector


def get_connector_registry() -> dict[str, Connector]:
	return {
		"telegram": TelegramMockConnector(),
		"email": EmailMockConnector(),
		"telegram_export": TelegramExportConnector(),
		"eml": EmlConnector(),
	}
