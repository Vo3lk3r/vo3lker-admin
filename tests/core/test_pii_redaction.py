from __future__ import annotations

from src.utils.pii_redaction import redact_text


def test_redact_text_replaces_common_patterns():
    text = "Mail a@b.com, phone +49 123 4567890, iban DE89370400440532013000"
    out = redact_text(text)
    assert "[REDACTED:email]" in out
    assert "[REDACTED:phone]" in out
    assert "[REDACTED:iban]" in out


def test_redact_text_handles_non_string_input():
    assert redact_text(None) == ""
