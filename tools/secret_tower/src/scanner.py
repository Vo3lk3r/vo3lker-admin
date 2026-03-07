"""Local secrets scanner with safe output (masked + fingerprint only)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .utils import (
    has_context_keywords_near,
    looks_binary,
    mask_secret,
    normalize_path,
    safe_context_hint,
    sha256_fingerprint,
    shannon_entropy,
    token_contains_context_word,
)

IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "out",
    "coverage",
    ".next",
    ".nuxt",
    ".cache",
    ".pnpm-store",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".hypothesis",
    "logs",
}

TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".env",
    ".yml",
    ".yaml",
    ".json",
    ".ps1",
    ".py",
    ".js",
    ".ts",
    ".bat",
    ".cmd",
    ".ini",
    ".config",
    ".log",
    ".toml",
    ".xml",
    ".sh",
    ".sql",
}

MINIFIED_SUFFIXES = (".min.js", ".bundle.js", ".map")
LOCKFILE_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml"}
GENERATED_NOISE_PATH_PARTS = (
    os.path.join("tools", "secret_tower", "out"),
    os.path.join("tools", "security", "secrets_audit", "reports"),
    os.path.join("tools", "security", "secrets_audit", "quarantine"),
)


@dataclass(frozen=True)
class Rule:
    name: str
    service_guess: str
    kind: str
    regex: re.Pattern[str]
    confidence: float
    risk: str


# Strong patterns stay active regardless of entropy/context heuristics.
RULES: list[Rule] = [
    Rule(
        name="OpenAI API Key",
        service_guess="openai",
        kind="api_key",
        regex=re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
        confidence=0.98,
        risk="high",
    ),
    Rule(
        name="Google API Key",
        service_guess="google",
        kind="api_key",
        regex=re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b"),
        confidence=0.97,
        risk="high",
    ),
    Rule(
        name="Telegram Bot Token",
        service_guess="telegram",
        kind="api_key",
        regex=re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{30,}\b"),
        confidence=0.98,
        risk="high",
    ),
    Rule(
        name="AWS Access Key",
        service_guess="aws",
        kind="api_key",
        regex=re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        confidence=0.95,
        risk="high",
    ),
    Rule(
        name="JWT",
        service_guess="generic",
        kind="jwt",
        regex=re.compile(r"\beyJ[A-Za-z0-9_\-]+=*\.[A-Za-z0-9_\-]+=*\.[A-Za-z0-9_\-+=/]*\b"),
        confidence=0.88,
        risk="medium",
    ),
    Rule(
        name="Private Key Block",
        service_guess="generic",
        kind="private_key",
        regex=re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----"),
        confidence=0.99,
        risk="high",
    ),
    Rule(
        name="OAuth Client Secret Named Assignment",
        service_guess="generic",
        kind="oauth_client_secret",
        regex=re.compile(
            r"(?i)\b(?:client_secret|oauth_client_secret)\b\s*[:=]\s*[\"']([A-Za-z0-9._\-]{8,})[\"']"
        ),
        confidence=0.8,
        risk="high",
    ),
    Rule(
        name="OAuth Client ID Named Assignment",
        service_guess="google",
        kind="oauth_client_id",
        regex=re.compile(
            r"(?i)\b(?:client_id|oauth_client_id)\b\s*[:=]\s*[\"']([0-9]+-[A-Za-z0-9_\-]+\.apps\.googleusercontent\.com)[\"']"
        ),
        confidence=0.9,
        risk="medium",
    ),
    Rule(
        name="Refresh Token Named Assignment",
        service_guess="google",
        kind="refresh_token",
        regex=re.compile(r"(?i)\brefresh_token\b\s*[:=]\s*[\"']([A-Za-z0-9._\-]{20,})[\"']"),
        confidence=0.82,
        risk="high",
    ),
    Rule(
        name="GitHub Personal Access Token (Classic)",
        service_guess="github",
        kind="api_key",
        regex=re.compile(r"\bghp_[A-Za-z0-9]{36,}\b"),
        confidence=0.98,
        risk="high",
    ),
    Rule(
        name="GitHub Fine-Grained Personal Access Token",
        service_guess="github",
        kind="api_key",
        regex=re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
        confidence=0.99,
        risk="high",
    ),
]

GENERIC_TOKEN_RE = re.compile(r"\b[A-Za-z0-9_\-+/=]{32,}\b")


def _is_ignored_dir(path: str) -> bool:
    parts = {part.lower() for part in Path(path).parts}
    return any(ignored.lower() in parts for ignored in IGNORE_DIRS)


def _should_scan_file(path: str, include_lockfiles: bool, include_minified: bool) -> bool:
    name = os.path.basename(path).lower()
    ext = os.path.splitext(name)[1].lower()

    if (not include_lockfiles) and name in LOCKFILE_NAMES:
        return False

    if (not include_minified) and any(name.endswith(sfx) for sfx in MINIFIED_SUFFIXES):
        return False

    return ext in TEXT_EXTENSIONS or (include_lockfiles and name in LOCKFILE_NAMES)


def _is_generated_noise_path(path: str) -> bool:
    normalized = path.replace("\\", "/").lower()
    parts = tuple(p.replace("\\", "/").lower() for p in GENERATED_NOISE_PATH_PARTS)
    return any(part in normalized for part in parts)


def _iter_files(
    roots: Iterable[str],
    max_file_size_mb: int,
    include_lockfiles: bool,
    include_minified: bool,
    include_generated_artifacts: bool,
) -> Iterable[str]:
    max_bytes = int(max_file_size_mb) * 1024 * 1024
    for root in roots:
        if not os.path.exists(root):
            continue
        for current_root, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
            if _is_ignored_dir(current_root):
                continue
            for name in filenames:
                path = os.path.join(current_root, name)
                if (not include_generated_artifacts) and _is_generated_noise_path(path):
                    continue
                if not _should_scan_file(path, include_lockfiles, include_minified):
                    continue
                try:
                    size = os.path.getsize(path)
                except OSError:
                    continue
                if size > max_bytes:
                    continue
                yield path


def _read_text_lines(path: str) -> list[str] | None:
    try:
        with open(path, "rb") as fh:
            sample = fh.read(4096)
            if looks_binary(sample):
                return None
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.readlines()
    except (OSError, UnicodeError):
        return None


def _make_finding(
    *,
    service_guess: str,
    kind: str,
    raw_value: str,
    file_path: str,
    line_number: int,
    context_line: str,
    confidence: float,
    risk: str,
) -> dict:
    return {
        "service_guess": service_guess,
        "kind": kind,
        "masked": mask_secret(raw_value),
        "fingerprint_sha256": sha256_fingerprint(raw_value),
        "file": normalize_path(file_path),
        "line": int(line_number),
        "context_hint": safe_context_hint(context_line),
        "confidence": round(float(confidence), 2),
        "risk": risk,
    }


def _scan_line_with_rules(line: str, file_path: str, line_number: int) -> list[dict]:
    findings: list[dict] = []
    for rule in RULES:
        for match in rule.regex.finditer(line):
            value = match.group(1) if match.lastindex else match.group(0)
            if not value:
                continue
            findings.append(
                _make_finding(
                    service_guess=rule.service_guess,
                    kind=rule.kind,
                    raw_value=value,
                    file_path=file_path,
                    line_number=line_number,
                    context_line=line,
                    confidence=rule.confidence,
                    risk=rule.risk,
                )
            )
    return findings


def _scan_line_entropy(line: str, file_path: str, line_number: int) -> list[dict]:
    findings: list[dict] = []
    for match in GENERIC_TOKEN_RE.finditer(line):
        token = match.group(0)
        if len(token) < 32:
            continue
        if token_contains_context_word(token):
            continue
        has_letters = any(ch.isalpha() for ch in token)
        has_digits = any(ch.isdigit() for ch in token)
        if not (has_letters and has_digits):
            continue
        if not has_context_keywords_near(line, match.start(), match.end(), window=80):
            continue
        entropy = shannon_entropy(token)
        if entropy < 4.2:
            continue

        findings.append(
            _make_finding(
                service_guess="generic",
                kind="unknown",
                raw_value=token,
                file_path=file_path,
                line_number=line_number,
                context_line=line,
                confidence=min(0.55 + ((entropy - 4.2) * 0.15), 0.89),
                risk="medium" if entropy < 4.8 else "high",
            )
        )
    return findings


def scan_paths(
    *,
    repo_root: str,
    extra_paths: list[str] | None = None,
    max_file_size_mb: int = 5,
    include_lockfiles: bool = False,
    include_minified: bool = False,
    include_generated_artifacts: bool = False,
) -> list[dict]:
    roots = [repo_root]
    for extra in (extra_paths or []):
        if extra and extra not in roots:
            roots.append(extra)

    findings: list[dict] = []
    dedupe: set[tuple[str, str, int, str]] = set()

    for path in _iter_files(
        roots,
        max_file_size_mb=max_file_size_mb,
        include_lockfiles=include_lockfiles,
        include_minified=include_minified,
        include_generated_artifacts=include_generated_artifacts,
    ):
        lines = _read_text_lines(path)
        if lines is None:
            continue
        for idx, line in enumerate(lines, start=1):
            line_findings = _scan_line_with_rules(line, path, idx)
            line_findings.extend(_scan_line_entropy(line, path, idx))
            for finding in line_findings:
                key = (
                    finding["fingerprint_sha256"],
                    finding["file"],
                    finding["line"],
                    finding["kind"],
                )
                if key in dedupe:
                    continue
                dedupe.add(key)
                findings.append(finding)

    findings.sort(key=lambda f: (f["risk"], -float(f.get("confidence", 0.0)), f["service_guess"], f["file"], f["line"]))
    return findings
