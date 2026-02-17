import re

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("email", re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b")),
    ("cc", re.compile(r"\b(?:\d[ -]*?){13,19}\b")),
    ("phone", re.compile(r"(?<!\d)(?:\+?\d[\d\s\-\/]{7,}\d)")),
]


def redact_text(text: str) -> str:
    """Redact common PII patterns from text."""
    redacted = str(text or "")
    for label, pattern in _PATTERNS:
        redacted = pattern.sub(f"[REDACTED:{label}]", redacted)
    return redacted
