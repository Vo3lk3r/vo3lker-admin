#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None

SECRET_FILENAME_RE = re.compile(r"(token|secret|key|credential|password|jwt|bearer)", re.IGNORECASE)
SECRET_REGEXES = [
    re.compile(r"-----BEGIN (RSA|EC|OPENSSH|PRIVATE) KEY-----", re.IGNORECASE),
    re.compile(r"AKIA[0-9A-Z]{16}", re.IGNORECASE),
    re.compile(r"AIza[0-9A-Za-z\-_]{35}", re.IGNORECASE),
    re.compile(r"ghp_[A-Za-z0-9]{36,}", re.IGNORECASE),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}", re.IGNORECASE),
    re.compile(r"xox[baprs]-", re.IGNORECASE),
    re.compile(r"Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*", re.IGNORECASE),
    re.compile(r"eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}", re.IGNORECASE),
    re.compile(r"sk-[A-Za-z0-9]{20,}", re.IGNORECASE),
]
DIFF_RISK_REGEXES = SECRET_REGEXES + [
    re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.]{8,}")
]
C_CLASS_REGEXES: dict[str, re.Pattern[str]] = {
    "money": re.compile(r"\b(payment|invoice|billing|refund|bank|iban|wire|purchase|budget)\b", re.IGNORECASE),
    "legal": re.compile(r"\b(legal|law|authority|behoerde|regulatory|contract|terms)\b", re.IGNORECASE),
    "public": re.compile(r"\b(publish|release|public|announcement|upload|deploy)\b", re.IGNORECASE),
    "data": re.compile(r"\b(export|share|transfer|dataset|pii|personal\s+data|customer\s+data)\b", re.IGNORECASE),
    "secrets": re.compile(r"\b(secret|token|password|credential|api[_-]?key|private\s+key)\b", re.IGNORECASE),
    "irreversible": re.compile(r"\b(drop\s+table|truncate|delete\s+all|irreversible|destroy)\b", re.IGNORECASE),
}


@dataclass
class CmdResult:
    ok: bool
    out: str
    err: str
    code: int


class Guardian:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self.base_dir = self.repo_root / "tools" / "gitguardian_autopilot"
        self.log_dir = self.repo_root / "logs" / "gitguardian_autopilot"
        self.audit_log = self.log_dir / "audit.log"
        self.status_dir = self.log_dir / "status"
        self.report_dir = self.log_dir / "reports"
        self.example_cfg = self.base_dir / "config.example.yml"
        self.cfg_path = self.base_dir / "config.yml"
        self._ensure_dirs()
        self.config = self._load_config()

    def _ensure_dirs(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.status_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def _default_config(self) -> dict[str, Any]:
        return {
            "autopilot_on": False,
            "autocommit_on": True,
            "autopush_on": True,
            "interval_seconds": 900,
            "base_branch": "hauptsächlich",
            "allowed_paths": [
                ".github/",
                "docs/",
                "src/",
                "tests/",
                "tools/",
                "scripts/",
                "runtime/",
                "policies/",
                "config/",
                "registers/",
                "dashboard/",
                "governance/",
                "codex/",
            ],
            "write_protected_paths": [
                "governance/",
                "policies/",
                "config/",
                "tools/",
                "docs/core/",
            ],
            "write_protected_overrides": [
                "governance/decisions.jsonl",
                "governance/decisions_schema.json",
                "config/sovereign_mesh.json",
                "tools/gitguardian_autopilot/config.yml",
                "tools/gitguardian_autopilot/config.example.yml",
            ],
            "denied_globs": [
                "**/.env",
                "**/.env*",
                "**/.env.*",
                "**/*.pem",
                "**/*.key",
                "**/id_rsa*",
                "**/*token*",
                "**/*secret*",
                "**/*credential*",
                "**/*password*",
                "**/secrets/**",
                "**/vault/**",
                "**/logs/**",
                "**/.hypothesis/**",
                "**/.pytest_cache/**",
                "**/__pycache__/**",
                "**/*.log",
                "**/*.sqlite",
                "**/*.db",
                "**/*.csv",
            ],
            "allowed_file_overrides": [],
            "max_file_mb": 3,
            "checks": {"run_pytest": True, "run_ruff": False, "run_compileall": True, "timeout_seconds": 300},
            "commit": {
                "message_template": "chore(autopilot): safe sync {date} {short_hash}",
                "max_files_per_commit": 50,
            },
            "safety": {
                "require_clean_tests": True,
                "block_if_untracked_outside_allowlist": True,
                "block_if_any_denied_found": True,
                "block_if_secret_scan_findings": True,
                "block_if_write_protected_changes": False,
                "panic_file": "AUTOPILOT_OFF",
                "lock_file": "AUTOPILOT_LOCK",
                "lock_stale_seconds": 3600,
                "runtime_ignore_paths": [
                    "config/sovereign_mesh.json",
                    "sandbox/",
                ],
                "decision_ledger": {
                    "enforce_for_c_class": True,
                    "path": "governance/decisions.jsonl",
                    "busy_mode": False,
                    "busy_max_age_hours": 24,
                    "run_window_pre_minutes": 15,
                },
            },
            "fork_mode": {
                "enabled": True,
                "patchsets_dir": "sandbox/patchsets",
                "review_queue_path": "runtime/runs/REVIEW_QUEUE_PATCH_PROPOSALS_DE.md",
            },
            "mirror": {
                "enabled": False,
                "target_dir": r"C:\Users\volke\Desktop\Info für GPT",
                "fallback_dir": "logs/gitguardian_autopilot/mirror_fallback",
            },
        }

    def _load_config(self) -> dict[str, Any]:
        cfg = self._default_config()
        if not self.example_cfg.exists():
            self._write_yaml(self.example_cfg, cfg)
        if not self.cfg_path.exists():
            self._write_yaml(self.cfg_path, cfg)
        try:
            loaded = self._read_yaml(self.cfg_path)
            if isinstance(loaded, dict):
                cfg = self._deep_merge(cfg, loaded)
        except Exception as exc:
            self._audit("WARN", f"Konfiguration konnte nicht geladen werden: {exc}")
        return cfg

    def _read_yaml(self, path: Path) -> dict[str, Any]:
        raw = path.read_text(encoding="utf-8")
        if yaml:
            data = yaml.safe_load(raw)
            return data if isinstance(data, dict) else {}
        # No external dependency fallback: allow JSON-formatted config as a subset.
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}

    def _write_yaml(self, path: Path, data: dict[str, Any]) -> None:
        if yaml:
            path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
            return
        # Fallback writes JSON (valid subset for the internal loader).
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def _deep_merge(self, base: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
        out = dict(base)
        for key, value in incoming.items():
            if isinstance(value, dict) and isinstance(out.get(key), dict):
                out[key] = self._deep_merge(out[key], value)
            else:
                out[key] = value
        return out

    def _audit(self, level: str, message: str) -> None:
        ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.audit_log.parent.mkdir(parents=True, exist_ok=True)
        with self.audit_log.open("a", encoding="utf-8") as fh:
            fh.write(f"[{ts}] [{level}] {message}\n")

    def _run(self, args: list[str], check: bool = False, timeout: int | None = None) -> CmdResult:
        try:
            p = subprocess.run(
                args,
                cwd=self.repo_root,
                text=False,
                capture_output=True,
                check=False,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return CmdResult(False, "", f"Timeout nach {timeout}s", 124)
        except Exception as exc:
            return CmdResult(False, "", str(exc), 1)
        out = self._decode_bytes(p.stdout)
        err = self._decode_bytes(p.stderr)
        ok = p.returncode == 0
        if check and not ok:
            raise RuntimeError(f"Befehl fehlgeschlagen: {' '.join(shlex.quote(x) for x in args)}\n{err}")
        # Keep leading whitespace intact (needed for `git status --porcelain` parsing).
        return CmdResult(ok, out.rstrip("\r\n"), err.rstrip("\r\n"), p.returncode)

    def _decode_bytes(self, raw: bytes | None) -> str:
        if raw is None:
            return ""
        for enc in ("utf-8", "cp1252", "latin-1"):
            try:
                return raw.decode(enc)
            except Exception:
                continue
        return raw.decode("utf-8", errors="replace")

    def _git(self, *parts: str, check: bool = False) -> CmdResult:
        return self._run(["git", *parts], check=check)

    def _today_paths(self) -> tuple[Path, Path]:
        day = dt.date.today().isoformat()
        return (
            self.status_dir / f"{day}__status.json",
            self.report_dir / f"{day}__report.md",
        )

    def _write_daily(self, status: dict[str, Any], report_lines: list[str]) -> None:
        status_path, report_path = self._today_paths()
        status_path.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")
        report_path.write_text("\n".join(report_lines).rstrip() + "\n", encoding="utf-8")
        self._mirror_outputs(status_path, report_path)

    def _mirror_outputs(self, status_path: Path, report_path: Path) -> None:
        mirror_cfg = self.config.get("mirror", {})
        if not isinstance(mirror_cfg, dict) or not mirror_cfg.get("enabled", False):
            return
        target_raw = str(mirror_cfg.get("target_dir", "")).strip()
        if not target_raw:
            self._audit("WARN", "Mirror aktiv, aber target_dir fehlt.")
            return
        target = Path(target_raw)
        try:
            target.mkdir(parents=True, exist_ok=True)
            self._copy_with_retry(status_path, target / status_path.name, mirror_cfg)
            self._copy_with_retry(report_path, target / report_path.name, mirror_cfg)
            self._audit("INFO", f"Mirror geschrieben: {target}")
        except Exception as exc:
            self._audit("WARN", f"Mirror fehlgeschlagen ({target}): {exc}")

    def _mirror_fallback_dir(self, mirror_cfg: dict[str, Any]) -> Path:
        raw = str(mirror_cfg.get("fallback_dir", "logs/gitguardian_autopilot/mirror_fallback")).strip()
        p = Path(raw)
        return p if p.is_absolute() else (self.repo_root / p)

    def _copy_with_retry(self, src: Path, dst: Path, mirror_cfg: dict[str, Any]) -> None:
        last_exc: Exception | None = None
        for _ in range(3):
            try:
                shutil.copy2(src, dst)
                return
            except PermissionError as exc:
                last_exc = exc
                time.sleep(0.2)
        # Fallback: timestamped filename when the canonical one is locked.
        if last_exc:
            stamp = dt.datetime.now().strftime("%H%M%S")
            fallback = dst.with_name(f"{dst.stem}__{stamp}{dst.suffix}")
            try:
                shutil.copy2(src, fallback)
                return
            except Exception as exc:
                last_exc = exc
        # Final fallback: local repository mirror directory.
        fb_dir = self._mirror_fallback_dir(mirror_cfg)
        fb_dir.mkdir(parents=True, exist_ok=True)
        fb_file = fb_dir / f"{dst.stem}__{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}{dst.suffix}"
        shutil.copy2(src, fb_file)
        if last_exc:
            self._audit("WARN", f"Mirror auf target gesperrt, fallback lokal verwendet: {fb_file} ({last_exc})")

    def _risk_from_change(self, change: dict[str, Any]) -> str:
        if change.get("secret_findings") or change.get("denied_matches"):
            return "HIGH"
        if (
            change.get("outside_allowlist")
            or change.get("oversized")
            or change.get("untracked_outside")
            or change.get("write_protected_changes")
        ):
            return "MEDIUM"
        return "LOW"

    def _next_steps_default(self, blocked: bool = False) -> list[str]:
        if blocked:
            return [
                "scan ausführen und Treffer beheben.",
                "plan ausführen und Blocker prüfen.",
                "run-once erneut starten.",
            ]
        return [
            "Bericht unter logs/gitguardian_autopilot/reports/ prüfen.",
            "Bei Bedarf plan oder run-once ausführen.",
        ]

    def _append_next_steps(self, lines: list[str], steps: list[str]) -> None:
        lines.extend(["", "## Nächste Schritte", *[f"- {s}" for s in steps]])

    def _rel(self, p: str | Path) -> str:
        s = str(p).replace("\\", "/")
        if s.startswith("./"):
            s = s[2:]
        if s.startswith("/"):
            s = s[1:]
        return s

    def _normalize_status_path(self, raw_path: str) -> str:
        p = raw_path.strip()
        # git porcelain may wrap paths containing spaces in quotes.
        if len(p) >= 2 and p[0] == '"' and p[-1] == '"':
            p = p[1:-1].replace('\\"', '"')
        return self._rel(p)

    def _allowed(self, rel_path: str) -> bool:
        rel = self._rel(rel_path)
        if rel in set(self.config.get("allowed_file_overrides", [])):
            return True
        return any(rel.startswith(self._rel(allowed)) for allowed in self.config.get("allowed_paths", []))

    def _denied(self, rel_path: str) -> bool:
        rel = self._rel(rel_path)
        if rel in set(self.config.get("allowed_file_overrides", [])):
            return False
        globs = self.config.get("denied_globs", [])
        for pattern in globs:
            p = pattern.replace("\\", "/")
            if self._glob_match(rel, p):
                return True
        return False

    def _glob_match(self, rel: str, pattern: str) -> bool:
        # Support common deny patterns for both nested and root-level files (e.g. ".env" vs "**/.env").
        if fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch("/" + rel, pattern):
            return True
        if pattern.startswith("**/"):
            tail = pattern[3:]
            if fnmatch.fnmatch(rel, tail):
                return True
        return False

    def _is_runtime_ignored(self, rel_path: str) -> bool:
        rel = self._rel(rel_path)
        ignores = self.config.get("safety", {}).get("runtime_ignore_paths", [])
        for item in ignores:
            p = self._rel(str(item))
            if not p:
                continue
            if p.endswith("/"):
                if rel.startswith(p):
                    return True
            elif rel == p:
                return True
        return False

    def _is_write_protected(self, rel_path: str) -> bool:
        rel = self._rel(rel_path)
        overrides = {self._rel(x) for x in self.config.get("write_protected_overrides", [])}
        if rel in overrides:
            return False
        for item in self.config.get("write_protected_paths", []):
            p = self._rel(str(item))
            if not p:
                continue
            if p.endswith("/"):
                if rel.startswith(p):
                    return True
            elif rel == p:
                return True
        return False

    def _fork_mode_enabled(self) -> bool:
        cfg = self.config.get("fork_mode", {})
        return bool(isinstance(cfg, dict) and cfg.get("enabled", False))

    def _proposal_ident(self, write_protected_changes: list[str]) -> tuple[str, str]:
        today = dt.date.today().isoformat()
        digest_src = "|".join(sorted(write_protected_changes)).encode("utf-8", errors="ignore")
        short = hashlib.sha256(digest_src).hexdigest()[:8].upper()
        change_id = f"CHG-{today.replace('-', '')}-{short}"
        return today, change_id

    def _proposal_paths(self, write_protected_changes: list[str]) -> tuple[Path, str]:
        cfg = self.config.get("fork_mode", {})
        patchsets_dir = self._rel(cfg.get("patchsets_dir", "sandbox/patchsets"))
        today, change_id = self._proposal_ident(write_protected_changes)
        proposal_dir = self.repo_root / patchsets_dir / f"{today}_{change_id}"
        return proposal_dir, change_id

    def _build_stable_diff(self, files: list[str]) -> str:
        if not files:
            return ""
        res = self._git("diff", "--", *files)
        if res.ok and res.out:
            return res.out
        lines = ["# patch.md", "", "Kein klassischer Diff verfuegbar.", "", "## Betroffene Dateien"]
        lines.extend([f"- `{p}`" for p in files])
        return "\n".join(lines) + "\n"

    def _append_review_queue(self, *, change_id: str, proposal_rel: str) -> str:
        cfg = self.config.get("fork_mode", {})
        queue_rel = self._rel(cfg.get("review_queue_path", "runtime/runs/REVIEW_QUEUE_PATCH_PROPOSALS_DE.md"))
        queue_path = self.repo_root / queue_rel
        queue_path.parent.mkdir(parents=True, exist_ok=True)
        title = f"PATCH PROPOSAL {change_id}"
        existing = queue_path.read_text(encoding="utf-8", errors="ignore") if queue_path.exists() else ""
        if title in existing:
            return queue_rel
        if not queue_path.exists():
            queue_path.write_text("# Review Queue Patch Proposals (DE)\n\n", encoding="utf-8")
        now = dt.datetime.now().isoformat(timespec="seconds")
        block = [
            f"## {title}",
            f"- Zeit: {now}",
            "- Nutzen: STABLE bleibt write-protected; Änderung als SANDBOX-Patch proposal vorgelegt.",
            "- Risiko: Ungeprüfte STABLE-Eingriffe werden verhindert; Freigabe bleibt manuell.",
            "- Tests: Diff/Dateien prüfen, relevante Checks ausführen, dann explizit freigeben.",
            f"- Proposal-Pfad: `{proposal_rel}`",
            "- Freigabe: AUSSTEHEND",
            "",
        ]
        with queue_path.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(block))
        return queue_rel

    def _create_patch_proposal(self, write_protected_changes: list[str]) -> dict[str, Any] | None:
        if not self._fork_mode_enabled() or not write_protected_changes:
            return None
        proposal_dir, change_id = self._proposal_paths(write_protected_changes)
        proposal_dir.mkdir(parents=True, exist_ok=True)
        proposal_rel = self._rel(proposal_dir.relative_to(self.repo_root))
        (proposal_dir / "proposed_changes.diff").write_text(
            self._build_stable_diff(write_protected_changes),
            encoding="utf-8",
        )
        (proposal_dir / "rationale_DE.md").write_text(
            "# Rationale (DE)\n\n"
            "Write-protected STABLE-Zonen wurden geändert. Daher wird nur ein SANDBOX-Patch-Vorschlag erzeugt.\n\n"
            "## Betroffene STABLE-Dateien\n"
            + "\n".join([f"- `{p}`" for p in sorted(write_protected_changes)])
            + "\n",
            encoding="utf-8",
        )
        (proposal_dir / "risk_assessment_DE.md").write_text(
            "# Risk Assessment (DE)\n\n"
            "- Risiko-Level: MEDIUM\n"
            "- Kontrollmaßnahme: Keine direkte STABLE-Änderung; nur Proposal im SANDBOX-Bereich.\n"
            "- Freigabe erforderlich: JA (explizit).\n",
            encoding="utf-8",
        )
        (proposal_dir / "test_results_DE.md").write_text(
            "# Test Results (DE)\n\n"
            "- Proposal automatisch erzeugt.\n"
            "- STABLE bleibt unverändert (kein staging von write-protected Dateien).\n"
            "- Fachreview offen.\n",
            encoding="utf-8",
        )
        queue_rel = self._append_review_queue(change_id=change_id, proposal_rel=proposal_rel)
        return {"change_id": change_id, "proposal_dir": proposal_rel, "review_queue_path": queue_rel}

    def _mask(self, value: str) -> str:
        value = value.strip().replace("\n", " ")
        if len(value) <= 8:
            return "*" * len(value)
        return value[:8] + "*" * min(len(value) - 8, 32)

    def _scan_text(self, text: str, path: str, origin: str) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        for rex in SECRET_REGEXES:
            for m in rex.finditer(text):
                findings.append(
                    {
                        "pfad": path,
                        "quelle": origin,
                        "muster": rex.pattern,
                        "treffer": self._mask(m.group(0)),
                    }
                )
        return findings

    def _scan_risk_text(self, text: str, path: str, origin: str) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        for rex in DIFF_RISK_REGEXES:
            for m in rex.finditer(text):
                findings.append(
                    {
                        "pfad": path,
                        "quelle": origin,
                        "muster": rex.pattern,
                        "treffer": self._mask(m.group(0)),
                    }
                )
        return findings

    def _read_file_text(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return ""

    def _parse_status(self) -> list[dict[str, str]]:
        res = self._git("-c", "core.quotepath=off", "status", "--porcelain=v1", "-uall")
        if not res.ok:
            return []
        entries: list[dict[str, str]] = []
        for line in res.out.splitlines():
            if len(line) < 4:
                continue
            x, y = line[0], line[1]
            raw_path = line[3:]
            if " -> " in raw_path:
                raw_path = raw_path.split(" -> ", 1)[1]
            entries.append({"x": x, "y": y, "path": self._normalize_status_path(raw_path), "line": line})
        return entries

    def _collect_changes(self) -> dict[str, Any]:  # noqa: C901
        entries = self._parse_status()
        max_bytes = int(float(self.config.get("max_file_mb", 3)) * 1024 * 1024)
        lock_name = self._rel(self.config.get("safety", {}).get("lock_file", "AUTOPILOT_LOCK"))
        panic_name = self._rel(self.config.get("safety", {}).get("panic_file", "AUTOPILOT_OFF"))
        internal_runtime_files = {lock_name, panic_name}

        allowed: list[str] = []
        outside: list[str] = []
        denied: list[str] = []
        oversized: list[str] = []
        untracked_outside: list[str] = []
        write_protected: list[str] = []
        filename_hits: list[dict[str, str]] = []
        content_hits: list[dict[str, str]] = []

        for e in entries:
            p = e["path"]
            if p in internal_runtime_files:
                continue
            if self._is_runtime_ignored(p):
                continue
            if self._denied(p):
                denied.append(p)
                continue
            if self._is_write_protected(p):
                write_protected.append(p)
                continue
            abs_path = self.repo_root / p
            if not self._allowed(p):
                outside.append(p)
                if e["x"] == "?" or e["y"] == "?":
                    untracked_outside.append(p)
                continue
            if abs_path.exists() and abs_path.is_file() and abs_path.stat().st_size > max_bytes:
                oversized.append(p)
                continue
            allowed.append(p)
            if SECRET_FILENAME_RE.search(Path(p).name):
                filename_hits.append(
                    {"pfad": p, "quelle": "Dateiname", "muster": "secret-filename", "treffer": self._mask(Path(p).name)}
                )
            if abs_path.exists() and abs_path.is_file():
                text = self._read_file_text(abs_path)
                content_hits.extend(self._scan_text(text, p, "Dateiinhalt"))

            wdiff = self._git("diff", "--", p)
            if wdiff.ok and wdiff.out:
                content_hits.extend(self._scan_text(wdiff.out, p, "Diff (unstaged)"))
                content_hits.extend(self._scan_risk_text(wdiff.out, p, "Heuristik (unstaged)"))
            sdiff = self._git("diff", "--staged", "--", p)
            if sdiff.ok and sdiff.out:
                content_hits.extend(self._scan_text(sdiff.out, p, "Diff (staged)"))
                content_hits.extend(self._scan_risk_text(sdiff.out, p, "Heuristik (staged)"))

        return {
            "entries": entries,
            "allowed_candidates": sorted(set(allowed)),
            "outside_allowlist": sorted(set(outside)),
            "denied_matches": sorted(set(denied)),
            "oversized": sorted(set(oversized)),
            "untracked_outside": sorted(set(untracked_outside)),
            "write_protected_changes": sorted(set(write_protected)),
            "secret_findings": filename_hits + content_hits,
        }

    def _acquire_lock(self) -> tuple[bool, Path]:
        lock_name = self.config.get("safety", {}).get("lock_file", "AUTOPILOT_LOCK")
        lock = self.repo_root / str(lock_name)
        stale_seconds = self._lock_stale_seconds()
        if lock.exists() and stale_seconds > 0:
            age = time.time() - lock.stat().st_mtime
            if age > stale_seconds:
                self._audit("WARN", f"Stale Lock entfernt (Alter: {int(age)}s): {lock}")
                lock.unlink(missing_ok=True)
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            payload = {
                "created_at": dt.datetime.now().isoformat(timespec="seconds"),
                "pid": os.getpid(),
            }
            os.write(fd, json.dumps(payload, ensure_ascii=False).encode("utf-8"))
            os.close(fd)
            return True, lock
        except FileExistsError:
            return False, lock

    def _release_lock(self, lock: Path) -> None:
        if lock.exists():
            lock.unlink(missing_ok=True)

    def _lock_stale_seconds(self) -> int:
        safety = self.config.get("safety", {})
        configured = int(safety.get("lock_stale_seconds", 0) or 0)
        if configured > 0:
            return configured
        interval = int(self.config.get("interval_seconds", 900) or 900)
        return max(interval * 4, 3600)

    def _panic_on(self) -> bool:
        panic_name = self.config.get("safety", {}).get("panic_file", "AUTOPILOT_OFF")
        return (self.repo_root / str(panic_name)).exists()

    def _git_health(self) -> dict[str, Any]:
        branch = self._git("rev-parse", "--abbrev-ref", "HEAD").out
        origin = self._git("remote", "get-url", "origin").out
        fetch = self._git("fetch", "--prune")
        upstream = self._git("rev-list", "--left-right", "--count", "HEAD...@{upstream}")
        ahead, behind = 0, 0
        if upstream.ok and upstream.out:
            parts = upstream.out.split()
            if len(parts) == 2:
                behind = int(parts[0])
                ahead = int(parts[1])
        return {
            "branch": branch or "unbekannt",
            "origin": origin or "nicht konfiguriert",
            "fetch_ok": fetch.ok,
            "ahead": ahead,
            "behind": behind,
        }

    def _stage_safe(self, safe_files: list[str]) -> list[str]:
        staged: list[str] = []
        limit = int(self.config.get("commit", {}).get("max_files_per_commit", 50))
        for p in safe_files[:limit]:
            add = self._git("add", "--", p)
            if add.ok:
                staged.append(p)
            else:
                self._audit("WARN", f"Konnte Datei nicht stagen: {p} ({add.err})")
        return staged

    def _unstage_files(self, paths: list[str]) -> None:
        for p in paths:
            self._git("restore", "--staged", "--", p)

    def _post_stage_findings(self, staged_paths: list[str]) -> dict[str, Any]:
        max_bytes = int(float(self.config.get("max_file_mb", 3)) * 1024 * 1024)
        denied: list[str] = []
        outside: list[str] = []
        oversized: list[str] = []
        findings: list[dict[str, str]] = []

        for p in staged_paths:
            rel = self._rel(p)
            abs_path = self.repo_root / rel
            if self._denied(rel):
                denied.append(rel)
            if not self._allowed(rel):
                outside.append(rel)
            if abs_path.exists() and abs_path.is_file() and abs_path.stat().st_size > max_bytes:
                oversized.append(rel)
            if SECRET_FILENAME_RE.search(Path(rel).name):
                findings.append(
                    {
                        "pfad": rel,
                        "quelle": "Dateiname (staged)",
                        "muster": "secret-filename",
                        "treffer": self._mask(Path(rel).name),
                    }
                )
            sdiff = self._git("diff", "--staged", "--", rel)
            if sdiff.ok and sdiff.out:
                findings.extend(self._scan_text(sdiff.out, rel, "Diff (staged)"))
                findings.extend(self._scan_risk_text(sdiff.out, rel, "Heuristik (staged)"))

        return {
            "staged_denied": sorted(set(denied)),
            "staged_outside_allowlist": sorted(set(outside)),
            "staged_oversized": sorted(set(oversized)),
            "staged_secret_findings": findings,
        }

    def _decision_ledger_cfg(self) -> dict[str, Any]:
        safety = self.config.get("safety", {})
        dcfg = safety.get("decision_ledger", {})
        if isinstance(dcfg, dict):
            return dcfg
        return {}

    def _parse_iso_timestamp(self, raw: str) -> dt.datetime | None:
        txt = (raw or "").strip()
        if not txt:
            return None
        if txt.endswith("Z"):
            txt = txt[:-1] + "+00:00"
        try:
            parsed = dt.datetime.fromisoformat(txt)
        except Exception:
            return None
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)

    def _load_ledger_entries(self) -> list[dict[str, Any]]:
        dcfg = self._decision_ledger_cfg()
        ledger_rel = self._rel(str(dcfg.get("path", "governance/decisions.jsonl")))
        ledger_path = self.repo_root / ledger_rel
        if not ledger_path.exists():
            return []
        entries: list[dict[str, Any]] = []
        for line in ledger_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if isinstance(obj, dict):
                entries.append(obj)
        return entries

    def _entry_has_required_fields(self, entry: dict[str, Any]) -> bool:
        decision = str(entry.get("decision", "")).strip()
        actor = str(entry.get("actor", "")).strip()
        ts = self._parse_iso_timestamp(str(entry.get("timestamp", "")))
        risk = str(entry.get("risk_level", "")).strip().upper()
        return bool(decision and actor and ts and risk in {"LOW", "MED", "HIGH"})

    def _detect_c_class_signals(self, staged_paths: list[str]) -> dict[str, Any]:
        text_parts: list[str] = []
        terms: set[str] = set()
        for rel in staged_paths:
            text_parts.append(rel)
            for token in re.split(r"[^a-zA-Z0-9]+", Path(rel).stem.lower()):
                if len(token) >= 4:
                    terms.add(token)
            sdiff = self._git("diff", "--staged", "--", rel)
            if sdiff.ok and sdiff.out:
                text_parts.append(sdiff.out)
        joined = "\n".join(text_parts)
        categories = [name for name, rex in C_CLASS_REGEXES.items() if rex.search(joined)]
        return {
            "is_c_class": bool(categories),
            "categories": sorted(categories),
            "terms": sorted(terms),
        }

    def _entry_matches_signals(self, entry: dict[str, Any], signals: dict[str, Any]) -> bool:
        decision_text = str(entry.get("decision", ""))
        context_text = str(entry.get("context", ""))
        tags = entry.get("tags", [])
        tags_text = " ".join(tags) if isinstance(tags, list) else str(tags)
        hay = " ".join([decision_text, context_text, tags_text]).lower()
        for cat in signals.get("categories", []):
            if str(cat).lower() in hay:
                return True
        return any(term in hay for term in signals.get("terms", [])[:25])

    def _find_fresh_matching_ledger_entry(
        self, run_started_utc: dt.datetime, signals: dict[str, Any]
    ) -> dict[str, Any] | None:
        dcfg = self._decision_ledger_cfg()
        busy_mode = bool(dcfg.get("busy_mode", False) or os.getenv("VO3LK3R_BUSY_MODE", "").lower() in {"1", "true"})
        busy_hours = int(dcfg.get("busy_max_age_hours", 24) or 24)
        run_pre_minutes = int(dcfg.get("run_window_pre_minutes", 15) or 15)
        if busy_mode:
            threshold = run_started_utc - dt.timedelta(hours=busy_hours)
        else:
            threshold = run_started_utc - dt.timedelta(minutes=run_pre_minutes)

        entries = self._load_ledger_entries()
        for entry in reversed(entries):
            if not self._entry_has_required_fields(entry):
                continue
            ts = self._parse_iso_timestamp(str(entry.get("timestamp", "")))
            if not ts or ts < threshold:
                continue
            if self._entry_matches_signals(entry, signals):
                return entry
        return None

    def _write_decision_card(self, run_started_utc: dt.datetime, signals: dict[str, Any]) -> Path:
        cards_dir = self.repo_root / "docs" / "runbooks" / "decision_cards"
        cards_dir.mkdir(parents=True, exist_ok=True)
        stamp = run_started_utc.strftime("%Y-%m-%d_%H%M%S")
        card = cards_dir / f"{stamp}__decision_card.md"
        categories = ", ".join(signals.get("categories", [])) or "unbekannt"
        lines = [
            "# Decision Card (C-Klasse)",
            "",
            f"- Zeit: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"- Betroffene Kategorie(n): {categories}",
            "",
            "## Was muss entschieden werden?",
            "- C-Klasse-Aktion wurde erkannt und ist ohne frischen Ledger-Eintrag blockiert.",
            "",
            "## Empfohlene Option",
            "- Entscheidung jetzt im Decision Ledger loggen und danach run-once erneut starten.",
            "",
            "## Risikoerklaerung",
            "- Ohne dokumentierte Entscheidung fehlt Governance-Nachweis fuer sensible Aktion.",
            "",
            "## Befehl zum Loggen",
            '- `python tools/decision_log_append.py --decision "C-Klasse-Entscheidung ..." --risk_level "MED" --reason "..." --evidence "pfad1,pfad2"`',
            "",
            "## Hinweis",
            "- Keine Secrets oder personenbezogenen Daten im Ledger speichern.",
        ]
        card.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        return card

    def _append_incident(self, severity: str, title: str, detail: str, card_path: Path) -> None:
        incidents = self.log_dir / "incidents.jsonl"
        entry = {
            "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
            "severity": severity,
            "title": title,
            "detail": detail,
            "decision_card": self._rel(card_path),
        }
        with incidents.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _enforce_c_decision_logging(self, staged_paths: list[str], run_started_utc: dt.datetime) -> dict[str, Any]:
        dcfg = self._decision_ledger_cfg()
        if not bool(dcfg.get("enforce_for_c_class", True)):
            return {"required": False, "blocked": False}
        signals = self._detect_c_class_signals(staged_paths)
        if not signals["is_c_class"]:
            return {"required": False, "blocked": False, "signals": signals}
        entry = self._find_fresh_matching_ledger_entry(run_started_utc, signals)
        if entry:
            return {"required": True, "blocked": False, "signals": signals, "ledger_entry": entry}
        card = self._write_decision_card(run_started_utc, signals)
        self._append_incident(
            "MEDIUM",
            "C-Klasse ohne frischen Ledger-Eintrag blockiert",
            "Enforcement hat eine sensible Aktion vor Ausfuehrung gestoppt.",
            card,
        )
        return {"required": True, "blocked": True, "signals": signals, "decision_card": self._rel(card)}

    def _run_checks(self) -> list[dict[str, Any]]:
        checks_cfg = self.config.get("checks", {})
        timeout = int(checks_cfg.get("timeout_seconds", 300))
        results: list[dict[str, Any]] = []
        py = sys.executable

        def run_check(name: str, cmd: list[str]) -> None:
            started = time.perf_counter()
            r = self._run(cmd, timeout=timeout)
            duration_ms = int((time.perf_counter() - started) * 1000)
            results.append(
                {
                    "name": name,
                    "ok": r.ok,
                    "code": r.code,
                    "duration_ms": duration_ms,
                    "cmd": cmd,
                    "out": r.out,
                    "err": r.err,
                }
            )

        if checks_cfg.get("run_compileall", True):
            run_check("compileall", [py, "-m", "compileall", "tools/gitguardian_autopilot", "-q"])
        if checks_cfg.get("run_pytest", True):
            run_check("pytest", [py, "-m", "pytest", "-q", "tests/tools/test_gitguardian_autopilot_smoke.py"])
        if checks_cfg.get("run_ruff", False):
            run_check(
                "ruff",
                [
                    py,
                    "-m",
                    "ruff",
                    "check",
                    "tools/gitguardian_autopilot",
                    "tests/tools/test_gitguardian_autopilot_smoke.py",
                ],
            )
        return results

    def _commit_and_push(self) -> tuple[bool, str]:
        short = self._git("rev-parse", "--short", "HEAD").out or "nohash"
        date = dt.date.today().isoformat()
        tmpl = self.config.get("commit", {}).get("message_template", "chore(autopilot): safe sync {date} {short_hash}")
        msg = tmpl.format(date=date, short_hash=short)

        if self.config.get("autocommit_on", True):
            c = self._git("commit", "-m", msg)
            if not c.ok:
                return False, f"Commit fehlgeschlagen: {c.err or c.out}"
        else:
            return False, "Autocommit ist deaktiviert."

        if self.config.get("autopush_on", True):
            branch = self._git("rev-parse", "--abbrev-ref", "HEAD").out or ""
            if not branch:
                return False, "Push abgebrochen: Branch konnte nicht bestimmt werden."
            p = self._git("push", "origin", branch)
            if not p.ok:
                return False, f"Push fehlgeschlagen: {p.err or p.out}"
        return True, "Commit und Push erfolgreich."

    def _status_payload(self, mode: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = {
            "zeit": dt.datetime.now().isoformat(timespec="seconds"),
            "modus": mode,
            "aktion": mode,
            "ergebnis": "info",
            "risiko": "LOW",
            "naechste_schritte": self._next_steps_default(False),
            "autopilot_on": bool(self.config.get("autopilot_on", False)),
            "autocommit_on": bool(self.config.get("autocommit_on", True)),
            "autopush_on": bool(self.config.get("autopush_on", True)),
            "repo": str(self.repo_root),
            "git": self._git_health(),
        }
        if extra:
            payload.update(extra)
        return payload

    def cmd_status(self) -> int:
        change = self._collect_changes()
        proposal = self._create_patch_proposal(change["write_protected_changes"])
        payload = self._status_payload(
            "status",
            {
                "ergebnis": "ok",
                "risiko": self._risk_from_change(change),
                "naechste_schritte": self._next_steps_default(False),
                "patch_proposal": proposal,
                **change,
            },
        )
        lines = [
            "# GitGuardian Autopilot Status",
            "",
            f"- Zeit: {payload['zeit']}",
            f"- Autopilot aktiv: {'ja' if payload['autopilot_on'] else 'nein'}",
            f"- Branch: {payload['git']['branch']}",
            f"- Ahead/Behind: +{payload['git']['ahead']} / -{payload['git']['behind']}",
            f"- Kandidaten (allowlist): {len(change['allowed_candidates'])}",
            f"- Außerhalb Allowlist: {len(change['outside_allowlist'])}",
            f"- Denied-Treffer: {len(change['denied_matches'])}",
            f"- Secret-Findings: {len(change['secret_findings'])}",
            f"- Write-Protected Änderungen: {len(change['write_protected_changes'])}",
        ]
        self._append_next_steps(lines, payload["naechste_schritte"])
        self._write_daily(payload, lines)
        print("Status wurde erstellt.")
        self._audit("INFO", "Status erstellt")
        return 0

    def cmd_scan(self) -> int:
        change = self._collect_changes()
        proposal = self._create_patch_proposal(change["write_protected_changes"])
        findings = change["secret_findings"]
        blocked = bool(findings)
        payload = self._status_payload(
            "scan",
            {
                "ergebnis": "blockiert" if blocked else "ok",
                "risiko": "HIGH" if blocked else self._risk_from_change(change),
                "naechste_schritte": self._next_steps_default(blocked),
                "patch_proposal": proposal,
                **change,
            },
        )
        lines = ["# GitGuardian Scan", "", f"- Secret-Findings: {len(findings)}", ""]
        if findings:
            lines.append("## Funde")
            for f in findings[:200]:
                lines.append(f"- `{f['pfad']}` ({f['quelle']}): `{f['treffer']}`")
        else:
            lines.append("Keine Secret-Funde erkannt.")
        self._append_next_steps(lines, payload["naechste_schritte"])
        self._write_daily(payload, lines)
        print("Scan abgeschlossen.")
        self._audit("INFO", f"Scan abgeschlossen: {len(findings)} Funde")
        return 0

    def cmd_plan(self) -> int:
        change = self._collect_changes()
        proposal = self._create_patch_proposal(change["write_protected_changes"])
        reasons: list[str] = []
        safe = list(change["allowed_candidates"])
        if change["outside_allowlist"]:
            reasons.append("Dateien außerhalb der Allowlist vorhanden")
        if change["denied_matches"]:
            reasons.append("Denied-Glob Treffer vorhanden")
        if change["oversized"]:
            reasons.append("Dateigröße überschreitet Grenzwert")
        if change["secret_findings"]:
            reasons.append("Secret-Scan hat Treffer")
        if (
            self.config.get("safety", {}).get("block_if_untracked_outside_allowlist", True)
            and change["untracked_outside"]
        ):
            reasons.append("Untracked außerhalb Allowlist vorhanden")
        blocked = bool(reasons)
        payload = self._status_payload(
            "plan",
            {
                "ergebnis": "blockiert" if blocked else "ok",
                "risiko": "HIGH" if blocked else self._risk_from_change(change),
                "naechste_schritte": self._next_steps_default(blocked),
                "planung": {"safe_candidates": safe, "blocker": reasons},
                "patch_proposal": proposal,
                **change,
            },
        )
        lines = ["# GitGuardian Plan", "", "## Geplante Dateien", *[f"- `{p}`" for p in safe[:200]]]
        if proposal:
            lines.extend(
                [
                    "",
                    "## Patch Proposal",
                    f"- Change-ID: `{proposal['change_id']}`",
                    f"- Proposal-Pfad: `{proposal['proposal_dir']}`",
                    f"- Review-Queue: `{proposal['review_queue_path']}`",
                ]
            )
        if reasons:
            lines.extend(["", "## Blocker", *[f"- {r}" for r in reasons]])
        else:
            lines.extend(["", "Keine Blocker erkannt."])
        self._append_next_steps(lines, payload["naechste_schritte"])
        self._write_daily(payload, lines)
        print("Plan wurde erstellt.")
        self._audit("INFO", "Plan erstellt")
        return 0

    def cmd_enable(self) -> int:
        self.config["autopilot_on"] = True
        self._write_yaml(self.cfg_path, self.config)
        self._audit("INFO", "Autopilot wurde aktiviert")
        print("Autopilot wurde aktiviert.")
        return 0

    def cmd_disable(self) -> int:
        self.config["autopilot_on"] = False
        self._write_yaml(self.cfg_path, self.config)
        self._audit("INFO", "Autopilot wurde deaktiviert")
        print("Autopilot wurde deaktiviert.")
        return 0

    def cmd_doctor(self) -> int:
        lock_name = self.config.get("safety", {}).get("lock_file", "AUTOPILOT_LOCK")
        panic_name = self.config.get("safety", {}).get("panic_file", "AUTOPILOT_OFF")
        lock_path = self.repo_root / str(lock_name)
        checks = {
            "repo_git": (self.repo_root / ".git").exists(),
            "config_example": self.example_cfg.exists(),
            "config": self.cfg_path.exists(),
            "log_dir": self.log_dir.exists(),
            "panic_aktiv": (self.repo_root / str(panic_name)).exists(),
            "lock_aktiv": lock_path.exists(),
            "lock_stale_seconds": self._lock_stale_seconds(),
            "python": sys.version,
        }
        if lock_path.exists():
            checks["lock_mtime"] = dt.datetime.fromtimestamp(lock_path.stat().st_mtime).isoformat(timespec="seconds")
        payload = self._status_payload(
            "doctor",
            {
                "ergebnis": "ok",
                "risiko": "LOW",
                "naechste_schritte": self._next_steps_default(False),
                "doctor": checks,
            },
        )
        lines = ["# GitGuardian Doctor", ""] + [f"- {k}: {v}" for k, v in checks.items()]
        self._append_next_steps(lines, payload["naechste_schritte"])
        self._write_daily(payload, lines)
        print("Doctor abgeschlossen.")
        self._audit("INFO", "Doctor abgeschlossen")
        return 0

    def cmd_run_once(self) -> int:  # noqa: C901
        run_started_utc = dt.datetime.now(dt.timezone.utc)
        lock_ok, lock = self._acquire_lock()
        if not lock_ok:
            self._audit("WARN", "Run abgebrochen: Lock aktiv")
            payload = self._status_payload(
                "run-once",
                {
                    "ergebnis": "blockiert",
                    "risiko": "MEDIUM",
                    "naechste_schritte": [
                        "Auf Freigabe des Lock warten oder stale lock prüfen.",
                        "Danach run-once erneut starten.",
                    ],
                    "blocker": ["Lock-Datei aktiv"],
                },
            )
            lines = ["# GitGuardian Lauf", "", "Lauf blockiert: Lock-Datei aktiv."]
            self._append_next_steps(lines, payload["naechste_schritte"])
            self._write_daily(payload, lines)
            print("Run abgebrochen: Lock-Datei aktiv.")
            return 3
        try:
            if self._panic_on():
                self._audit("WARN", "Panik-Schalter aktiv. Run beendet.")
                payload = self._status_payload(
                    "run-once",
                    {
                        "ergebnis": "panic_stop",
                        "risiko": "LOW",
                        "naechste_schritte": [
                            "AUTOPILOT_OFF entfernen, falls wieder aktiviert werden soll.",
                            "run-once erneut starten.",
                        ],
                    },
                )
                lines = ["# GitGuardian Lauf", "", "Panik-Datei erkannt. Keine Aktionen ausgeführt."]
                self._append_next_steps(lines, payload["naechste_schritte"])
                self._write_daily(payload, lines)
                print("Panik-Datei erkannt. Keine Aktionen ausgeführt.")
                return 0

            if not self.config.get("autopilot_on", False):
                self._audit("INFO", "Autopilot ist aus. Nur Bericht erstellt.")
                payload = self._status_payload(
                    "run-once",
                    {
                        "ergebnis": "autopilot_off",
                        "risiko": "LOW",
                        "naechste_schritte": [
                            "autopilot_on nur bewusst auf true setzen.",
                            "Für Analyse status/scan/plan nutzen.",
                        ],
                    },
                )
                lines = ["# GitGuardian Lauf", "", "Autopilot ist deaktiviert. Nur Statusbericht erstellt."]
                self._append_next_steps(lines, payload["naechste_schritte"])
                self._write_daily(payload, lines)
                print("Autopilot ist deaktiviert. Keine Commit/Push-Aktion.")
                return 0

            change = self._collect_changes()
            proposal = self._create_patch_proposal(change["write_protected_changes"])
            blockers: list[str] = []
            if change["outside_allowlist"]:
                blockers.append("Dateien außerhalb der Allowlist")
            if self.config.get("safety", {}).get("block_if_any_denied_found", True) and change["denied_matches"]:
                blockers.append("Denied-Glob Treffer")
            if change["oversized"]:
                blockers.append("Datei zu groß")
            if self.config.get("safety", {}).get("block_if_secret_scan_findings", True) and change["secret_findings"]:
                blockers.append("Secret-Scan Treffer")
            if (
                self.config.get("safety", {}).get("block_if_untracked_outside_allowlist", True)
                and change["untracked_outside"]
            ):
                blockers.append("Untracked außerhalb Allowlist")
            safe_candidates = [
                p for p in change["allowed_candidates"] if p not in set(change["denied_matches"] + change["oversized"])
            ]

            if blockers:
                payload = self._status_payload(
                    "run-once",
                    {
                        "ergebnis": "blockiert",
                        "risiko": "HIGH",
                        "naechste_schritte": self._next_steps_default(True),
                        "blocker": blockers,
                        "patch_proposal": proposal,
                        **change,
                    },
                )
                lines = [
                    "# GitGuardian Lauf",
                    "",
                    "Lauf blockiert.",
                    "",
                    "## Gründe",
                    *[f"- {b}" for b in blockers],
                    "",
                    "## Secret-Funde",
                ]
                if change["secret_findings"]:
                    lines.extend(
                        [f"- `{f['pfad']}` ({f['quelle']}): `{f['treffer']}`" for f in change["secret_findings"][:200]]
                    )
                else:
                    lines.append("- Keine")
                self._append_next_steps(lines, payload["naechste_schritte"])
                self._write_daily(payload, lines)
                self._audit("WARN", f"Lauf blockiert: {', '.join(blockers)}")
                print("Lauf blockiert. Details im Report.")
                return 1

            staged = self._stage_safe(safe_candidates)
            if not staged:
                if proposal:
                    next_steps = [
                        "PATCH PROPOSAL in sandbox/patchsets prüfen.",
                        "Review-Queue-Eintrag prüfen und explizit freigeben/ablehnen.",
                        "STABLE erst nach Freigabe manuell aktualisieren.",
                    ]
                    result = "proposal_pending"
                else:
                    next_steps = self._next_steps_default(False)
                    result = "nichts_zu_tun"
                payload = self._status_payload(
                    "run-once",
                    {
                        "ergebnis": result,
                        "risiko": self._risk_from_change(change),
                        "naechste_schritte": next_steps,
                        "patch_proposal": proposal,
                    },
                )
                lines = ["# GitGuardian Lauf", "", "Keine sicheren Änderungen zum Commit gefunden."]
                if proposal:
                    lines.extend(
                        [
                            "",
                            "## Patch Proposal",
                            f"- Change-ID: `{proposal['change_id']}`",
                            f"- Proposal-Pfad: `{proposal['proposal_dir']}`",
                            f"- Review-Queue: `{proposal['review_queue_path']}`",
                        ]
                    )
                self._append_next_steps(lines, payload["naechste_schritte"])
                self._write_daily(payload, lines)
                self._audit("INFO", "Keine Änderungen zum Commit")
                print("Keine sicheren Änderungen gefunden.")
                return 0

            post_stage = self._collect_changes()
            post_stage_checks = self._post_stage_findings(staged)
            post_stage_blockers: list[str] = []
            if post_stage_checks["staged_outside_allowlist"]:
                post_stage_blockers.append("Staged-Datei außerhalb Allowlist")
            if post_stage_checks["staged_denied"]:
                post_stage_blockers.append("Staged-Datei trifft Denylist")
            if post_stage_checks["staged_oversized"]:
                post_stage_blockers.append("Staged-Datei zu groß")
            if post_stage_checks["staged_secret_findings"]:
                post_stage_blockers.append("Secret-/Risiko-Treffer in staged Diff")
            if post_stage_blockers:
                self._unstage_files(staged)
                payload = self._status_payload(
                    "run-once",
                    {
                        "ergebnis": "blockiert_nach_stage",
                        "risiko": "HIGH",
                        "naechste_schritte": self._next_steps_default(True),
                        "blocker": post_stage_blockers,
                        **post_stage,
                        **post_stage_checks,
                    },
                )
                lines = [
                    "# GitGuardian Lauf",
                    "",
                    "Blockiert nach Staging.",
                    "",
                    "## Gründe",
                    *[f"- {b}" for b in post_stage_blockers],
                    "",
                    "## Secret-/Risiko-Funde (staged)",
                ]
                if post_stage_checks["staged_secret_findings"]:
                    lines.extend(
                        [
                            f"- `{f['pfad']}` ({f['quelle']}): `{f['treffer']}`"
                            for f in post_stage_checks["staged_secret_findings"][:200]
                        ]
                    )
                else:
                    lines.append("- Keine")
                self._append_next_steps(lines, payload["naechste_schritte"])
                self._write_daily(payload, lines)
                self._audit("WARN", f"Blockiert nach Staging: {', '.join(post_stage_blockers)}")
                print("Blockiert nach Staging. Details im Report.")
                return 1

            c_enforce = self._enforce_c_decision_logging(staged, run_started_utc)
            if c_enforce.get("blocked", False):
                self._unstage_files(staged)
                categories = ", ".join(c_enforce.get("signals", {}).get("categories", [])) or "unbekannt"
                payload = self._status_payload(
                    "run-once",
                    {
                        "ergebnis": "blockiert_c_decision_ledger",
                        "risiko": "MEDIUM",
                        "naechste_schritte": [
                            "Decision Card lesen und Entscheidung im Ledger loggen.",
                            "run-once danach erneut starten.",
                        ],
                        "blocker": ["C-Klasse-Aktion ohne frischen Ledger-Eintrag"],
                        "c_enforcement": c_enforce,
                    },
                )
                lines = [
                    "# GitGuardian Lauf",
                    "",
                    "Blockiert: C-Klasse-Aktion ohne frischen Ledger-Eintrag.",
                    "",
                    f"- Kategorie(n): {categories}",
                    f"- Decision Card: `{c_enforce.get('decision_card', 'n/a')}`",
                    "",
                    "## Wie weiter?",
                    '- `python tools/decision_log_append.py --decision "..." --risk_level "MED" --reason "..." --evidence "pfad"`',
                ]
                self._append_next_steps(lines, payload["naechste_schritte"])
                self._write_daily(payload, lines)
                self._audit("WARN", "C-Klasse-Enforcement hat Ausfuehrung blockiert")
                print("Blockiert: C-Klasse ohne frischen Ledger-Eintrag.")
                return 1

            checks = self._run_checks()
            failed = [c for c in checks if not c["ok"]]
            if failed and self.config.get("safety", {}).get("require_clean_tests", True):
                self._unstage_files(staged)
                payload = self._status_payload(
                    "run-once",
                    {
                        "ergebnis": "checks_failed",
                        "risiko": "MEDIUM",
                        "naechste_schritte": [
                            "Fehlerhafte Checks im Report prüfen und beheben.",
                            "run-once erneut starten.",
                        ],
                        "checks": checks,
                    },
                )
                lines = ["# GitGuardian Lauf", "", "Checks fehlgeschlagen.", "", "## Fehlgeschlagene Checks"]
                for chk in failed:
                    err_excerpt = (chk.get("err") or chk.get("out") or "").strip().replace("\n", " ")
                    if len(err_excerpt) > 220:
                        err_excerpt = err_excerpt[:220] + "..."
                    lines.append(
                        f"- `{chk.get('name')}` code={chk.get('code')} dauer={chk.get('duration_ms')}ms "
                        f"cmd=`{' '.join(chk.get('cmd', []))}` fehler=`{self._mask(err_excerpt)}`"
                    )
                self._append_next_steps(lines, payload["naechste_schritte"])
                self._write_daily(payload, lines)
                self._audit("WARN", "Checks fehlgeschlagen, Commit abgebrochen")
                print("Checks fehlgeschlagen. Commit/Push blockiert.")
                return 1

            ok, msg = self._commit_and_push()
            if not ok:
                self._unstage_files(staged)
            payload = self._status_payload(
                "run-once",
                {
                    "ergebnis": "erfolg" if ok else "fehler",
                    "risiko": "LOW" if ok else "MEDIUM",
                    "naechste_schritte": (
                        ["Statusbericht prüfen und nächsten Zyklus abwarten.", "Optional daemon verwenden."]
                        if ok
                        else ["Fehlermeldung im Report prüfen.", "Nach Korrektur run-once erneut starten."]
                    ),
                    "nachricht": msg,
                    "checks": checks,
                    "staged": staged,
                },
            )
            lines = ["# GitGuardian Lauf", "", f"Ergebnis: {msg}"]
            self._append_next_steps(lines, payload["naechste_schritte"])
            self._write_daily(payload, lines)
            self._audit("INFO" if ok else "ERROR", msg)
            print(msg)
            return 0 if ok else 1
        finally:
            self._release_lock(lock)

    def cmd_daemon(self) -> int:
        interval = int(self.config.get("interval_seconds", 900))
        self._audit("INFO", f"Daemon gestartet (Intervall {interval}s)")
        print(f"Daemon gestartet (Intervall {interval}s).")
        while True:
            rc = self.cmd_run_once()
            self._audit("INFO", f"Daemon-Zyklus beendet mit Exitcode {rc}")
            time.sleep(interval)


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for candidate in [cur, *cur.parents]:
        if (candidate / ".git").exists():
            return candidate
    raise RuntimeError("Kein Git-Repository gefunden.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GitGuardian Autopilot")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ["status", "scan", "plan", "run-once", "daemon", "enable-autopilot", "disable-autopilot", "doctor"]:
        sub.add_parser(name)
    return parser


def main() -> int:
    parser = build_parser()
    ns = parser.parse_args()
    try:
        repo = find_repo_root(Path.cwd())
    except Exception as exc:
        print(f"Fehler: {exc}")
        print("Nächste Schritte: 1) In ein Git-Repository wechseln. 2) Befehl erneut ausführen.")
        return 2

    g = Guardian(repo)
    mapping = {
        "status": g.cmd_status,
        "scan": g.cmd_scan,
        "plan": g.cmd_plan,
        "run-once": g.cmd_run_once,
        "daemon": g.cmd_daemon,
        "enable-autopilot": g.cmd_enable,
        "disable-autopilot": g.cmd_disable,
        "doctor": g.cmd_doctor,
    }
    rc = mapping[ns.cmd]()
    print(
        "Nächste Schritte: 1) Bericht prüfen unter logs/gitguardian_autopilot/reports/. 2) Bei Blockade scan/plan ausführen."
    )
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
