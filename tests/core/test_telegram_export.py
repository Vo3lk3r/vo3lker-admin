from __future__ import annotations

from pathlib import Path

from src.connectors.telegram_export import TelegramExportConnector


def test_send_dashboard_returns_false_for_invalid_input(tmp_path: Path):
    connector = TelegramExportConnector()
    assert connector.send_dashboard(tmp_path, "not-a-path") is False


def test_send_dashboard_returns_false_for_missing_or_non_file(tmp_path: Path):
    connector = TelegramExportConnector()
    missing = tmp_path / "missing.md"
    folder = tmp_path / "folder"
    folder.mkdir()
    assert connector.send_dashboard(tmp_path, missing) is False
    assert connector.send_dashboard(tmp_path, folder) is False


def test_send_dashboard_copies_file_to_outbox(tmp_path: Path):
    connector = TelegramExportConnector()
    dashboard = tmp_path / "dashboard.md"
    dashboard.write_text("ok", encoding="utf-8")
    assert connector.send_dashboard(tmp_path, dashboard) is True

    target = tmp_path / "data" / "outbox" / "telegram_export" / "DASHBOARD_EXPORT_dashboard.md"
    assert target.exists()
    assert target.read_text(encoding="utf-8") == "ok"
