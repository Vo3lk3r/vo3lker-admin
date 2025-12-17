diff --git a/.gitignore b/.gitignore
index 348d8ac..0418eb5 100644
--- a/.gitignore
+++ b/.gitignore
@@ -18,6 +18,9 @@ exports/
 data/inbox/
 data/outbox/
 
+# Local connector config (runtime override)
+01_SYSTEM/base/CONNECTOR_CONFIG.json
+
 # Evidence / manifests (generated)
 *.manifest.json
 *.manifest.sha256
diff --git a/01_SYSTEM/schemas/content_queue.schema.json b/01_SYSTEM/schemas/content_queue.schema.json
index eead989..12fdfe7 100644
--- a/01_SYSTEM/schemas/content_queue.schema.json
+++ b/01_SYSTEM/schemas/content_queue.schema.json
@@ -54,6 +54,36 @@
     },
     "artifact_path": {
       "type": "string"
+    },
+    "channel": {
+      "type": "string",
+      "enum": [
+        "tiktok",
+        "youtube",
+        "shorts",
+        "insta"
+      ]
+    },
+    "hook": {
+      "type": "string"
+    },
+    "script_path": {
+      "type": "string"
+    },
+    "caption": {
+      "type": "string"
+    },
+    "hashtags": {
+      "type": "string"
+    },
+    "publish_date": {
+      "type": "string"
+    },
+    "publish_url": {
+      "type": "string"
+    },
+    "notes": {
+      "type": "string"
     }
   },
   "$schema": "http://json-schema.org/draft-07/schema#"
diff --git a/01_SYSTEM/schemas/legal_cases.schema.json b/01_SYSTEM/schemas/legal_cases.schema.json
index 9686045..897b74c 100644
--- a/01_SYSTEM/schemas/legal_cases.schema.json
+++ b/01_SYSTEM/schemas/legal_cases.schema.json
@@ -54,6 +54,9 @@
     },
     "artifact_path": {
       "type": "string"
+    },
+    "extra_paths": {
+      "type": "string"
     }
   },
   "$schema": "http://json-schema.org/draft-07/schema#"
diff --git a/01_SYSTEM/schemas/products.schema.json b/01_SYSTEM/schemas/products.schema.json
index 8b00787..1fc820e 100644
--- a/01_SYSTEM/schemas/products.schema.json
+++ b/01_SYSTEM/schemas/products.schema.json
@@ -46,6 +46,47 @@
     },
     "artifact_path": {
       "type": "string"
+    },
+    "slug": {
+      "type": "string"
+    },
+    "description": {
+      "type": "string"
+    },
+    "language": {
+      "type": "string"
+    },
+    "category": {
+      "type": "string"
+    },
+    "cover_image_path": {
+      "type": "string"
+    },
+    "source_paths": {
+      "type": "string"
+    },
+    "build_profile": {
+      "type": "string",
+      "enum": [
+        "light",
+        "normal",
+        "max"
+      ]
+    },
+    "release_date": {
+      "type": "string"
+    },
+    "changelog": {
+      "type": "string"
+    },
+    "shopify_title": {
+      "type": "string"
+    },
+    "shopify_tags": {
+      "type": "string"
+    },
+    "digistore_title": {
+      "type": "string"
     }
   },
   "$schema": "http://json-schema.org/draft-07/schema#"
diff --git a/src/connectors/email_mock.py b/src/connectors/email_mock.py
index 712a9a4..eb97558 100644
--- a/src/connectors/email_mock.py
+++ b/src/connectors/email_mock.py
@@ -24,6 +24,11 @@ class EmailMockConnector:
         for path in sorted(inbox.glob("*.txt")):
             if path.name.startswith("_"):
                 continue
+            # Tagging v1 attachments live alongside the message using naming:
+            # <msg_stem>__attach_01.txt, <msg_stem>__attach_02.pdf, ...
+            # These are not messages and must not be ingested as such.
+            if "__attach_" in path.stem.lower():
+                continue
 
             try:
                 raw = path.read_text(encoding="utf-8")
diff --git a/src/connectors/telegram_mock.py b/src/connectors/telegram_mock.py
index ab35608..de15f45 100644
--- a/src/connectors/telegram_mock.py
+++ b/src/connectors/telegram_mock.py
@@ -24,6 +24,11 @@ class TelegramMockConnector:
         for path in sorted(inbox.glob("*.txt")):
             if path.name.startswith("_"):
                 continue
+            # Tagging v1 attachments live alongside the message using naming:
+            # <msg_stem>__attach_01.txt, <msg_stem>__attach_02.pdf, ...
+            # These are not messages and must not be ingested as such.
+            if "__attach_" in path.stem.lower():
+                continue
 
             try:
                 raw = path.read_text(encoding="utf-8")
diff --git a/src/evidence.py b/src/evidence.py
index 77f8008..418a133 100644
--- a/src/evidence.py
+++ b/src/evidence.py
@@ -2,10 +2,13 @@ from __future__ import annotations
 
 import hashlib
 import json
+import os
 from datetime import datetime
 from pathlib import Path
 from typing import Any
 
+from .paths import debug_paths_enabled, redact_path_fields
+
 
 def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
     h = hashlib.sha256()
@@ -38,6 +41,9 @@ def write_manifest_for_path(
     out_dir = (manifest_dir.resolve() if manifest_dir else target_path.parent)
     stem = manifest_stem or target_path.stem
 
+    repo_root = Path(__file__).resolve().parents[1]
+    debug = debug_paths_enabled()
+
     manifest_path = out_dir / f"{stem}.manifest.json"
     manifest_sha_path = out_dir / f"{stem}.manifest.sha256"
 
@@ -49,16 +55,38 @@ def write_manifest_for_path(
         items.append(
             {
                 "name": p.name,
-                "path": str(p),
+                **redact_path_fields(path=p, base=repo_root, debug=debug),
                 "bytes": p.stat().st_size if p.exists() else 0,
                 "sha256": sha256_file(p) if p.exists() else "",
             }
         )
 
+    # Redact common absolute-path fields inside context where we can do so safely.
+    # Keep backward compatibility: do not change the attachments container type.
+    if context and isinstance(context, dict):
+        att = context.get("attachments")
+        if isinstance(att, list):
+            new_list: list[Any] = []
+            for item in att:
+                if isinstance(item, dict):
+                    path_str = item.get("path")
+                    if isinstance(path_str, str) and path_str.strip():
+                        p = Path(path_str)
+                        p2 = p.resolve() if p.is_absolute() else (repo_root / p).resolve()
+                        redacted = dict(item)
+                        redacted.update(redact_path_fields(path=p2, base=repo_root, debug=debug))
+                        new_list.append(redacted)
+                    else:
+                        new_list.append(item)
+                else:
+                    new_list.append(item)
+            context = dict(context)
+            context["attachments"] = new_list
+
     payload: dict[str, Any] = {
         "schema_version": schema_version,
         "generated_at": datetime.now().isoformat(),
-        "primary": {"name": target_path.name, "path": str(target_path)},
+        "primary": {"name": target_path.name, **redact_path_fields(path=target_path, base=repo_root, debug=debug)},
         "artifacts": items,
         "context": context or {},
     }
diff --git a/src/ingest.py b/src/ingest.py
index 60bf785..235bd86 100644
--- a/src/ingest.py
+++ b/src/ingest.py
@@ -4,18 +4,24 @@ import argparse
 import csv
 import hashlib
 import json
+import os
 import shutil
 import sys
+import uuid
 from datetime import datetime
 from pathlib import Path
 from typing import Iterable
 
 from src.automation import run_automation
-from src.evidence import write_manifest_for_primary
+from src.config import load_connector_config
+from src.evidence import sha256_file, write_manifest_for_primary
+from src.paths import debug_paths_enabled, redact_path_fields
 
-from src.connectors.base import Message, Result, now_iso
+from src.connectors.base import Message, Result, now_iso, safe_message_id_from_path
 from src.connectors.email_mock import EmailMockConnector
 from src.connectors.telegram_mock import TelegramMockConnector
+from src.connectors.tagging_v1 import parse_tagging_spec_v1
+from src.ssot_csv import update_csv_row_by_id
 
 
 DOMAIN_TAGS = ("LEGAL", "CONTENT", "PRODUCT", "AFF", "OPS", "FIN")
@@ -47,6 +53,137 @@ def _sha256_text(text: str) -> str:
     return hashlib.sha256(text.encode("utf-8")).hexdigest()
 
 
+def _processed_marker_path(outbox_dir: Path) -> Path:
+    return (outbox_dir / ".processed.json").resolve()
+
+
+def _read_processed_marker(marker_path: Path) -> dict | None:
+    if not marker_path.exists():
+        return None
+    try:
+        return json.loads(marker_path.read_text(encoding="utf-8"))
+    except Exception:
+        return None
+
+
+def _write_processed_marker(marker_path: Path, payload: dict) -> None:
+    marker_path.parent.mkdir(parents=True, exist_ok=True)
+    marker_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
+
+
+def _resolve_ssot_root(project_root: Path, ssot_root_arg: str | None) -> Path:
+    if ssot_root_arg:
+        p = Path(ssot_root_arg)
+        return (p if p.is_absolute() else (project_root / p)).resolve()
+
+    env_home = (os.environ.get("VO3LK3R_HOME") or "").strip()
+    if env_home:
+        candidate = (Path(env_home) / "01_SYSTEM").resolve()
+        if candidate.exists():
+            return candidate
+
+    if os.name == "nt":
+        candidate = Path(r"C:\\Users\\volke\\Vo3lk3r\\01_SYSTEM")
+        if candidate.exists():
+            return candidate.resolve()
+
+    return (project_root / "01_SYSTEM").resolve()
+
+
+def _resolve_schema_dir(project_root: Path, ssot_root: Path) -> Path:
+    candidate = (ssot_root / "schemas").resolve()
+    if candidate.exists():
+        return candidate
+    return (project_root / "01_SYSTEM" / "schemas").resolve()
+
+
+def _required_columns_for_register(*, schema_dir: Path, register_stem: str) -> list[str]:
+    schema_path = (schema_dir / f"{register_stem}.schema.json").resolve()
+    if not schema_path.exists():
+        raise FileNotFoundError(f"Schema not found for register '{register_stem}': {schema_path}")
+
+    payload = json.loads(schema_path.read_text(encoding="utf-8"))
+    required = payload.get("required")
+    if not isinstance(required, list) or not all(isinstance(x, str) for x in required):
+        raise ValueError(f"Schema 'required' must be a list of strings: {schema_path}")
+
+    return [str(x) for x in required]
+
+
+def _append_register_row(register_csv: Path, row: dict[str, str], required_columns: list[str]) -> None:
+    register_csv.parent.mkdir(parents=True, exist_ok=True)
+
+    expected = list(required_columns)
+    if sorted(row.keys()) != sorted(expected):
+        raise ValueError(
+            f"Register row keys mismatch for {register_csv}. Expected {expected} but got {sorted(row.keys())}."
+        )
+
+    exists = register_csv.exists()
+    if not exists:
+        with register_csv.open("w", newline="", encoding="utf-8") as f:
+            w = csv.DictWriter(f, fieldnames=expected)
+            w.writeheader()
+            w.writerow({k: row.get(k, "") for k in expected})
+        return
+
+    with register_csv.open("r", newline="", encoding="utf-8") as f:
+        r = csv.reader(f)
+        header = next(r, [])
+
+    if header != expected:
+        raise ValueError(
+            f"Register header mismatch for {register_csv}. Expected {expected} but found {header}."
+        )
+
+    with register_csv.open("a", newline="", encoding="utf-8") as f:
+        w = csv.DictWriter(f, fieldnames=expected)
+        w.writerow({k: row.get(k, "") for k in expected})
+
+
+def _render_legal_email_de(*, header: dict[str, str], body: str, attachments: Iterable[str]) -> str:
+    title = _get_header_value(header, "TITLE")
+    authority = _get_header_value(header, "AUTHORITY") or "Jobcenter"
+    aktenzeichen = _get_header_value(header, "AKTENZEICHEN")
+    doc_type = _get_header_value(header, "DOC_TYPE", "DOCTYPE") or "Nachreichung"
+    deadline = _get_header_value(header, "DEADLINE")
+
+    subject = title or f"{authority} ÔÇô {doc_type}"
+
+    lines: list[str] = []
+    lines.append(f"Betreff: {subject}")
+    lines.append("")
+    lines.append("Sehr geehrte Damen und Herren,")
+    lines.append("")
+    lines.append(f"hiermit reiche ich die fehlenden Unterlagen zu meinem Anliegen bei {authority} nach.")
+    if aktenzeichen and aktenzeichen.lower() not in {"(unbekannt)", "unbekannt"}:
+        lines.append(f"Aktenzeichen: {aktenzeichen}")
+    if deadline:
+        lines.append(f"Hinweis: genannte Frist/Termin: {deadline}")
+    lines.append("")
+    body_clean = body.strip()
+    # If the message body is an instruction to the system (prompt), do not include it verbatim.
+    if body_clean and (not body_clean.lower().startswith("bitte erstelle")):
+        lines.append(body_clean)
+        lines.append("")
+    lines.append("Ich bitte um eine kurze Best├ñtigung des Eingangs dieser Nachricht sowie der beigef├╝gten Unterlagen.")
+    lines.append("")
+    lines.append("Mit freundlichen Gr├╝├ƒen")
+    lines.append("[Ihr Name]")
+    lines.append("[Adresse, falls erforderlich]")
+    lines.append("[Telefon / E-Mail]")
+    lines.append("")
+    lines.append("Anlagen:")
+    names = [a for a in attachments if a]
+    if names:
+        for i, name in enumerate(names, start=1):
+            lines.append(f"{i}. {name}")
+    else:
+        lines.append("- (bitte Unterlagen als Anhang hinzuf├╝gen)")
+
+    return "\n".join(lines).rstrip() + "\n"
+
+
 def _parse_tag_kv(tags_raw: tuple[str, ...]) -> dict[str, str]:
     kv: dict[str, str] = {}
     for t in tags_raw:
@@ -91,56 +228,118 @@ def _now_iso_seconds() -> str:
     return datetime.now().isoformat(timespec="seconds")
 
 
-def _append_register_row(register_csv: Path, row: dict[str, str]) -> None:
-    register_csv.parent.mkdir(parents=True, exist_ok=True)
+def _require_record_id_for_action(*, domain: str, action: str, header: dict[str, str]) -> str:
+    if action not in ("UPDATE", "CLOSE"):
+        return ""
 
-    exists = register_csv.exists()
-    if not exists:
-        # No guessing: create with provided columns.
-        header = list(row.keys())
-        with register_csv.open("w", newline="", encoding="utf-8") as f:
-            w = csv.DictWriter(f, fieldnames=header)
-            w.writeheader()
-            w.writerow(row)
-        return
+    generic = (header.get("ID") or "").strip()
+    if generic:
+        return generic
 
-    # Validate header matches keys exactly; do not silently alter schema.
-    with register_csv.open("r", newline="", encoding="utf-8") as f:
-        r = csv.reader(f)
-        header = next(r, [])
+    if domain == "LEGAL":
+        cid = (header.get("CASE_ID") or "").strip()
+        if cid:
+            return cid
 
-    expected = list(row.keys())
-    if header != expected:
-        raise ValueError(
-            f"Register header mismatch for {register_csv}. Expected {expected} but found {header}."
-        )
+    raise ValueError(
+        f"{action} requires header ID. For LEGAL you may also provide CASE_ID."
+    )
 
-    with register_csv.open("a", newline="", encoding="utf-8") as f:
-        w = csv.DictWriter(f, fieldnames=expected)
-        w.writerow(row)
 
+def _register_path_for_domain(*, ssot_root: Path, domain: str) -> Path:
+    registers_dir = (ssot_root / "registers").resolve()
+    registers_dir.mkdir(parents=True, exist_ok=True)
+    mapping = {
+        "LEGAL": "legal_cases.csv",
+        "CONTENT": "content_queue.csv",
+        "PRODUCT": "products.csv",
+        "AFF": "affiliates.csv",
+    }
+    if domain not in mapping:
+        raise ValueError(f"Unknown domain: {domain}")
+    return (registers_dir / mapping[domain]).resolve()
 
-def _require_header_id_for_action(action: str, header: dict[str, str]) -> str:
-    if action not in ("UPDATE", "CLOSE"):
-        return ""
-    cid = (header.get("CASE_ID") or "").strip()
-    generic = (header.get("ID") or "").strip()
-    if cid:
-        return cid
-    if generic:
-        return generic
-    raise ValueError(f"{action} requires header ID or CASE_ID")
+
+def _updates_from_header_for_domain(*, domain: str, header: dict[str, str], subject: str) -> dict[str, str]:
+    # Only explicit mappings; no inference.
+    updates: dict[str, str] = {}
+
+    # Shared.
+    title = (header.get("TITLE") or "").strip()
+    if not title and domain == "PRODUCT":
+        title = (header.get("NAME") or "").strip()
+    if title:
+        updates["title"] = title
+
+    if (header.get("SOURCE") or "").strip():
+        updates["source"] = (header.get("SOURCE") or "").strip()
+
+    # Status may be applied for UPDATE only (CLOSE overrides).
+    if (header.get("STATUS") or "").strip():
+        updates["status"] = (header.get("STATUS") or "").strip().lower()
+
+    if domain == "LEGAL":
+        for hk, col in {
+            "PRIORITY": "priority",
+            "DEADLINE": "deadline",
+            "AUTHORITY": "authority",
+            "AKTENZEICHEN": "aktenzeichen",
+            "DOC_TYPE": "doc_type",
+            "DOCTYPE": "doc_type",
+        }.items():
+            v = (header.get(hk) or "").strip()
+            if v:
+                updates[col] = v
+
+    if domain == "CONTENT":
+        for hk, col in {
+            "PRIORITY": "priority",
+            "DUE": "due",
+            "PLATFORM": "platform",
+            "FORMAT": "format",
+            "LENGTH": "length",
+        }.items():
+            v = (header.get(hk) or "").strip()
+            if v:
+                updates[col] = v
+
+    if domain == "PRODUCT":
+        for hk, col in {
+            "VERSION": "version",
+            "PRICE": "price",
+            "MARKET": "market",
+        }.items():
+            v = (header.get(hk) or "").strip()
+            if v:
+                updates[col] = v
+
+    if domain == "AFF":
+        for hk, col in {
+            "NETWORK": "network",
+            "OFFER": "offer",
+            "URL": "url",
+            "TRACKING_ID": "tracking_id",
+            "DISCLOSURE": "disclosure",
+        }.items():
+            v = (header.get(hk) or "").strip()
+            if v:
+                updates[col] = v
+
+    # If no explicit TITLE/NAME provided, keep title unchanged (deterministic).
+    # subject is intentionally not mapped.
+    _ = subject
+    return updates
 
 
 def _register_row_for_domain(
     *,
-    project_root: Path,
+    ssot_root: Path,
     domain: str,
     action: str,
     message: Message,
     primary_artifact: Path,
 ) -> tuple[Path, dict[str, str]]:
-    registers_dir = (project_root / "01_SYSTEM" / "registers").resolve()
+    registers_dir = (ssot_root / "registers").resolve()
     registers_dir.mkdir(parents=True, exist_ok=True)
 
     now = _now_iso_seconds()
@@ -232,24 +431,105 @@ def _register_row_for_domain(
 def _write_register_entry(
     *,
     project_root: Path,
+    ssot_root: Path,
+    schema_dir: Path,
     domain: str,
     action: str,
     message: Message,
     primary_artifact: Path,
-) -> Path:
-    # For UPDATE/CLOSE, enforce explicit ID/CASE_ID presence.
-    _require_header_id_for_action(action, message.header)
-
-    register_csv, row = _register_row_for_domain(
-        project_root=project_root,
-        domain=domain,
-        action=action,
-        message=message,
-        primary_artifact=primary_artifact,
+) -> tuple[Path, dict[str, object] | None]:
+    if action == "NEW":
+        register_csv, row = _register_row_for_domain(
+            ssot_root=ssot_root,
+            domain=domain,
+            action=action,
+            message=message,
+            primary_artifact=primary_artifact,
+        )
+
+        before_sha = sha256_file(register_csv) if register_csv.exists() else ""
+
+        required_columns = _required_columns_for_register(schema_dir=schema_dir, register_stem=register_csv.stem)
+        _append_register_row(register_csv, row, required_columns)
+
+        after_sha = sha256_file(register_csv) if register_csv.exists() else ""
+        record_id = str(row.get("id") or "")
+        meta: dict[str, object] = {
+            "operation": "append",
+            "target": str(register_csv.resolve()),
+            "record_id": record_id,
+            "before": {"sha256": before_sha},
+            "after": {"sha256": after_sha},
+            "diff_summary": ["append_row"],
+        }
+        return register_csv, meta
+
+    # UPDATE/CLOSE
+    record_id = _require_record_id_for_action(domain=domain, action=action, header=message.header)
+
+    register_csv = _register_path_for_domain(ssot_root=ssot_root, domain=domain)
+    if not register_csv.exists():
+        raise FileNotFoundError(
+            f"Registry file is required for {action} but does not exist: {register_csv}"
+        )
+
+    required_columns = _required_columns_for_register(schema_dir=schema_dir, register_stem=register_csv.stem)
+
+    updates = _updates_from_header_for_domain(domain=domain, header=message.header, subject=message.subject)
+    updates["artifact_path"] = str(primary_artifact.resolve())
+    updates["source"] = _get_header_value(message.header, "SOURCE") or str(message.source_path.resolve())
+
+    op = "update" if action == "UPDATE" else "close"
+    result = update_csv_row_by_id(
+        csv_path=register_csv,
+        required_columns=required_columns,
+        record_id=record_id,
+        updates=updates,
+        operation=op,
+        now_iso_seconds=_now_iso_seconds(),
     )
 
-    _append_register_row(register_csv, row)
-    return register_csv
+    meta: dict[str, object] = {
+        "operation": op,
+        "target": str(result.target),
+        "record_id": record_id,
+        "before": {"sha256": result.before_sha256},
+        "after": {"sha256": result.after_sha256},
+        "diff_summary": list(result.diff_summary),
+    }
+    return register_csv, meta
+
+
+def _discover_attachments_for_message(*, message_id: str, inbox_dir: Path) -> list[dict[str, object]]:
+    attachments: list[dict[str, object]] = []
+    repo_root = Path(__file__).resolve().parents[1]
+    debug = debug_paths_enabled()
+    for p in sorted(inbox_dir.glob(f"{message_id}__attach_*")):
+        if not p.is_file():
+            continue
+        bytes_size: int | None
+        sha: str | None
+        error: str | None = None
+        try:
+            bytes_size = int(p.stat().st_size)
+            sha = sha256_file(p)
+        except Exception as e:
+            bytes_size = None
+            sha = None
+            error = str(e)
+
+        path_fields = redact_path_fields(path=p, base=repo_root, debug=debug)
+        attachments.append(
+            {
+                "name": p.name,
+                **path_fields,
+                "exists": True,
+                "bytes": bytes_size,
+                "sha256": sha,
+                **({"error": error} if error else {}),
+            }
+        )
+    return attachments
 
 
 def _render_pdf_from_body(*, pdf_path: Path, title: str, body: str) -> None:
@@ -287,15 +567,89 @@ def _latest_matching(dir_path: Path, glob_pattern: str) -> Path | None:
     return items[-1] if items else None
 
 
+def _list_messages_from_inbox_dir(*, connector_name: str, inbox_dir: Path) -> list[Message]:
+    if not inbox_dir.exists():
+        return []
+
+    messages: list[Message] = []
+    for path in sorted(inbox_dir.glob("*.txt")):
+        if path.name.startswith("_"):
+            continue
+        # Tagging v1 attachment files live alongside the message ("<msg_stem>__attach_*")
+        # and should never be treated as independent messages.
+        if "__attach_" in path.stem.lower():
+            continue
+
+        try:
+            raw = path.read_text(encoding="utf-8")
+        except UnicodeDecodeError:
+            raw = ""
+
+        if raw:
+            parsed = parse_tagging_spec_v1(text=raw, source_path=path)
+            sender = parsed.header.get("FROM", connector_name)
+            subject = parsed.header.get("SUBJECT") or parsed.header.get("TITLE") or "(no subject)"
+            body = parsed.body
+            tags = parsed.tags_raw
+            header = parsed.header
+            attachments = parsed.attachments
+        else:
+            sender = connector_name
+            subject = "(invalid utf-8)"
+            body = ""
+            tags = ()
+            header = {}
+            attachments = ()
+
+        messages.append(
+            Message(
+                connector=connector_name,
+                message_id=safe_message_id_from_path(path),
+                received_at_iso=now_iso(),
+                sender=sender,
+                subject=subject,
+                body=body,
+                tags=tuple(tags),
+                header=dict(header),
+                source_path=path,
+                attachments=tuple(attachments),
+            )
+        )
+
+    return messages
+
+
+def _mark_processed_in_inbox_dir(*, inbox_dir: Path, message: Message) -> None:
+    processed = (inbox_dir / "_processed").resolve()
+    processed.mkdir(parents=True, exist_ok=True)
+
+    src = message.source_path
+    if not src.exists():
+        return
+
+    dest = processed / src.name
+    if dest.exists():
+        dest = processed / f"{src.stem}__processed{src.suffix}"
+
+    src.replace(dest)
+
+
 def process_message(
     *,
     project_root: Path,
+    ssot_root: Path,
+    schema_dir: Path,
     connector_name: str,
     message: Message,
     zip_enabled: bool,
+    outbox_base_override: Path | None = None,
 ) -> Result:
     inbox_path = message.source_path
-    outbox_base = (project_root / "data" / "outbox" / connector_name).resolve()
+    outbox_base = (
+        outbox_base_override.resolve()
+        if outbox_base_override is not None
+        else (project_root / "data" / "outbox" / connector_name).resolve()
+    )
 
     outbox_dir = (outbox_base / message.message_id).resolve()
     _ensure_dirs(outbox_dir)
@@ -304,6 +658,10 @@ def process_message(
 
     tags_raw = tuple(message.tags or ())
     tag_kv = _parse_tag_kv(tags_raw)
+    attachment_entries = _discover_attachments_for_message(
+        message_id=message.message_id,
+        inbox_dir=message.source_path.parent,
+    )
     domain: str
     action: str | None
     try:
@@ -336,10 +694,7 @@ def process_message(
                 "tags": list(tags_raw),
                 "header": dict(message.header or {}),
                 "body_sha256": _sha256_text(message.body or ""),
-                "attachments": [
-                    {"name": a.name, "path": str(a.path), "exists": a.path.exists()}
-                    for a in (message.attachments or ())
-                ],
+                "attachments": attachment_entries,
             },
             schema_version="1.0",
         )
@@ -428,6 +783,18 @@ def process_message(
             if zip_path.exists():
                 artifacts.append(zip_path)
 
+        # Domain specialization: LEGAL + OUT:REPORT -> deterministic email draft (DE)
+        legal_email: Path | None = None
+        if domain == "LEGAL" and (out_mode == "REPORT"):
+            legal_email = work_dir / "anschreiben_email.txt"
+            email_text = _render_legal_email_de(
+                header=dict(message.header or {}),
+                body=message.body or "",
+                attachments=[str(a.get("name")) for a in attachment_entries if a.get("name")],
+            )
+            _write_text(legal_email, email_text)
+            artifacts.append(legal_email)
+
         # Always include input + its manifest pair
         artifacts.append(input_file)
         artifacts.append(input_file.parent / f"{input_file.stem}.manifest.json")
@@ -442,7 +809,9 @@ def process_message(
 
         # Determine primary artifact for register + response
         primary_artifact: Path | None = None
-        if out_mode == "PDF" and pdf_path and pdf_path.exists():
+        if domain == "LEGAL" and out_mode == "REPORT" and legal_email and legal_email.exists():
+            primary_artifact = legal_email
+        elif out_mode == "PDF" and pdf_path and pdf_path.exists():
             primary_artifact = pdf_path
         elif out_mode == "ZIP" and report:
             zp = report.with_suffix(".zip")
@@ -456,9 +825,12 @@ def process_message(
             primary_artifact = input_file
 
         # Register writes (#NEW/#UPDATE/#CLOSE)
+        ssot_meta: dict[str, object] | None = None
         if action:
-            reg_path = _write_register_entry(
+            reg_path, ssot_meta = _write_register_entry(
                 project_root=project_root,
+                ssot_root=ssot_root,
+                schema_dir=schema_dir,
                 domain=domain,
                 action=action,
                 message=message,
@@ -485,6 +857,7 @@ def process_message(
             "processed_at": processed_at,
             "source": str(inbox_path),
             "work_dir": str(work_dir),
+            "ssot_root": str(ssot_root),
             "tagging_spec": "v1.0",
             "tags": list(tags_raw),
             "header": dict(message.header or {}),
@@ -510,22 +883,23 @@ def process_message(
                 copied.append(dest)
 
         # Evidence for the outbox response itself (plus any copied artifacts)
+        context: dict[str, object] = {
+            "pipeline": "ingest",
+            "connector": connector_name,
+            "message_id": message.message_id,
+            "tagging_spec": "v1.0",
+            "tags": list(tags_raw),
+            "header": dict(message.header or {}),
+            "body_sha256": _sha256_text(message.body or ""),
+            "attachments": attachment_entries,
+        }
+        if ssot_meta is not None:
+            context["ssot"] = ssot_meta
+
         manifest_path, manifest_sha_path = write_manifest_for_primary(
             primary_path=response_path,
             artifacts=[response_path, *copied],
-            context={
-                "pipeline": "ingest",
-                "connector": connector_name,
-                "message_id": message.message_id,
-                "tagging_spec": "v1.0",
-                "tags": list(tags_raw),
-                "header": dict(message.header or {}),
-                "body_sha256": _sha256_text(message.body or ""),
-                "attachments": [
-                    {"name": a.name, "path": str(a.path), "exists": a.path.exists()}
-                    for a in (message.attachments or ())
-                ],
-            },
+            context=context,
             schema_version="1.0",
         )
 
@@ -584,44 +958,241 @@ def run_ingest_once(
     project_root: Path | None = None,
     connectors: Iterable[str] = ("telegram", "email"),
     zip_enabled: bool = True,
+    inbox_dir_override: Path | None = None,
+    outbox_dir_override: Path | None = None,
+    inbox_dir_overrides: dict[str, Path] | None = None,
+    outbox_dir_overrides: dict[str, Path] | None = None,
+    ssot_root: Path | None = None,
+    reprocess: bool = False,
+    only: str | None = None,
+    limit: int | None = None,
 ) -> list[Result]:
     root = project_root.resolve() if project_root else _project_root()
 
+    resolved_ssot_root = _resolve_ssot_root(root, str(ssot_root) if ssot_root is not None else None)
+    schema_dir = _resolve_schema_dir(root, resolved_ssot_root)
+
     available = {
         "telegram": TelegramMockConnector(),
         "email": EmailMockConnector(),
     }
 
+    connectors_list = list(connectors)
+
+    if limit is not None:
+        try:
+            limit = int(limit)
+        except Exception:
+            raise ValueError("--limit must be an integer")
+        if limit <= 0:
+            raise ValueError("--limit must be > 0")
+
+    if (inbox_dir_override is not None or outbox_dir_override is not None) and len(connectors_list) != 1:
+        raise ValueError("--inbox/--outbox overrides require exactly one connector")
+
     results: list[Result] = []
 
-    for name in connectors:
+    run_id = uuid.uuid4().hex
+    processed_count = 0
+
+    for name in connectors_list:
         if name not in available:
             raise ValueError(f"Unknown connector: {name}. Supported: {sorted(available.keys())}")
 
         connector = available[name]
-        inbox = connector.inbox_dir(root)
-        outbox = connector.outbox_dir(root)
-        _ensure_dirs(inbox, outbox)
 
-        for msg in connector.list_messages(root):
-            res = process_message(project_root=root, connector_name=name, message=msg, zip_enabled=zip_enabled)
+        using_inbox_override = inbox_dir_override is not None or (
+            inbox_dir_overrides is not None and name in inbox_dir_overrides
+        )
+        using_outbox_override = outbox_dir_override is not None or (
+            outbox_dir_overrides is not None and name in outbox_dir_overrides
+        )
+
+        if inbox_dir_override is not None:
+            inbox = inbox_dir_override.resolve()
+        elif inbox_dir_overrides is not None and name in inbox_dir_overrides:
+            inbox = inbox_dir_overrides[name].resolve()
+        else:
+            inbox = connector.inbox_dir(root)
+
+        if outbox_dir_override is not None:
+            outbox_base = outbox_dir_override.resolve()
+        elif outbox_dir_overrides is not None and name in outbox_dir_overrides:
+            outbox_base = outbox_dir_overrides[name].resolve()
+        else:
+            outbox_base = connector.outbox_dir(root)
+        _ensure_dirs(inbox, outbox_base)
+
+        if using_inbox_override:
+            messages = _list_messages_from_inbox_dir(connector_name=name, inbox_dir=inbox)
+        else:
+            messages = list(connector.list_messages(root))
+
+        if only:
+            messages = [m for m in messages if m.message_id == only]
+
+        for msg in messages:
+            if limit is not None and processed_count >= limit:
+                return results
+
+            outbox_dir = (outbox_base / msg.message_id).resolve()
+            marker_path = _processed_marker_path(outbox_dir)
+
+            if (not reprocess) and marker_path.exists():
+                marker = _read_processed_marker(marker_path) or {}
+                artifacts = []
+                try:
+                    artifacts = [Path(p) for p in (marker.get("artifacts") or []) if isinstance(p, str)]
+                except Exception:
+                    artifacts = []
+
+                results.append(
+                    Result(
+                        connector=name,
+                        message_id=msg.message_id,
+                        status="skipped",
+                        processed_at_iso=now_iso(),
+                        outbox_dir=outbox_dir,
+                        artifacts=tuple(artifacts),
+                        error="already_processed",
+                    )
+                )
+
+                # Still move/mark the inbox file so reruns stay deterministic.
+                if using_inbox_override:
+                    _mark_processed_in_inbox_dir(inbox_dir=inbox, message=msg)
+                else:
+                    connector.mark_processed(msg, root)
+
+                processed_count += 1
+                continue
+
+            res = process_message(
+                project_root=root,
+                ssot_root=resolved_ssot_root,
+                schema_dir=schema_dir,
+                connector_name=name,
+                message=msg,
+                zip_enabled=zip_enabled,
+                outbox_base_override=(outbox_base if using_outbox_override else None),
+            )
             results.append(res)
-            connector.mark_processed(msg, root)
+
+            if using_inbox_override:
+                _mark_processed_in_inbox_dir(inbox_dir=inbox, message=msg)
+            else:
+                connector.mark_processed(msg, root)
+
+            # Write processed marker for ok/skipped outcomes.
+            if res.status in {"ok", "skipped"}:
+                marker_payload = {
+                    "schema_version": "1.0",
+                    "message_id": res.message_id,
+                    "connector": res.connector,
+                    "status": res.status,
+                    "processed_at": res.processed_at_iso,
+                    "run_id": run_id,
+                    "artifacts": [str(p) for p in res.artifacts],
+                }
+                try:
+                    _write_processed_marker(_processed_marker_path(res.outbox_dir), marker_payload)
+                except Exception:
+                    pass
+
+            processed_count += 1
 
     return results
 
 
 def build_parser() -> argparse.ArgumentParser:
-    p = argparse.ArgumentParser(prog="ingest")
+    p = argparse.ArgumentParser(
+        prog="ingest",
+        formatter_class=argparse.RawTextHelpFormatter,
+        epilog=(
+            "Examples:\n"
+            "  python -m src.ingest --connectors telegram\n"
+            "  python -m src.ingest --source telegram --inbox ./data/inbox/telegram --outbox ./data/outbox/telegram\n"
+        ),
+    )
+    p.add_argument(
+        "--config",
+        default=None,
+        help=(
+            "Connector config path. Default search path: 01_SYSTEM/base/CONNECTOR_CONFIG.json\n"
+            "Merge order: CLI flags > CONNECTOR_CONFIG.json > template defaults."
+        ),
+    )
     p.add_argument(
         "--connectors",
-        default="telegram,email",
-        help="Comma-separated connectors to process (telegram,email).",
+        default=None,
+        help="Comma-separated connectors. If omitted, uses config enabled_connectors.",
+    )
+    p.add_argument(
+        "--source",
+        default=None,
+        help="Alias for --connectors (compatibility).",
+    )
+    p.add_argument(
+        "--inbox",
+        default=None,
+        help="Optional inbox directory override (requires exactly one connector).",
     )
     p.add_argument(
+        "--outbox",
+        default=None,
+        help="Optional outbox directory override (requires exactly one connector).",
+    )
+    zip_group = p.add_mutually_exclusive_group()
+    zip_group.add_argument(
+        "--zip",
+        action="store_true",
+        help="Force enable ZIP creation (overrides config).",
+    )
+    zip_group.add_argument(
         "--no-zip",
         action="store_true",
-        help="Disable ZIP creation in the automation pipeline.",
+        help="Disable ZIP creation (overrides config).",
+    )
+
+    dbg_group = p.add_mutually_exclusive_group()
+    dbg_group.add_argument(
+        "--debug-paths",
+        action="store_true",
+        help="Include absolute paths in manifests (overrides config).",
+    )
+    dbg_group.add_argument(
+        "--no-debug-paths",
+        action="store_true",
+        help="Exclude absolute paths in manifests (overrides config).",
+    )
+    proc_group = p.add_mutually_exclusive_group()
+    proc_group.add_argument(
+        "--reprocess",
+        action="store_true",
+        help="Re-run processing even if outbox/.processed.json exists (overrides config).",
+    )
+    proc_group.add_argument(
+        "--skip-processed",
+        action="store_true",
+        help="Skip processing when outbox/.processed.json exists (overrides config).",
+    )
+    p.add_argument(
+        "--only",
+        default=None,
+        help="Process only a single message id (exact match).",
+    )
+    p.add_argument(
+        "--limit",
+        default=None,
+        help="Process at most N messages (across selected connectors).",
+    )
+    p.add_argument(
+        "--ssot-root",
+        default=None,
+        help=(
+            "SSOT root directory to write registers into (expects registers/ and optionally schemas/).\n"
+            "Default selection: VO3LK3R_HOME/01_SYSTEM -> C:/Users/volke/Vo3lk3r/01_SYSTEM (Windows) -> repo 01_SYSTEM"
+        ),
     )
     return p
 
@@ -629,8 +1200,80 @@ def build_parser() -> argparse.ArgumentParser:
 def main() -> None:
     args = build_parser().parse_args()
 
-    connectors = [c.strip() for c in str(args.connectors).split(",") if c.strip()]
-    results = run_ingest_once(connectors=connectors, zip_enabled=(not args.no_zip))
+    if args.connectors is not None and args.source is not None:
+        raise SystemExit("Provide only one of --connectors or --source")
+
+    root = _project_root()
+
+    # Load config (template defaults + optional local CONNECTOR_CONFIG.json + CLI overrides)
+    cli_overrides: dict[str, object] = {}
+    if args.ssot_root:
+        cli_overrides.setdefault("paths", {})
+        cli_overrides["paths"]["ssot_root"] = str(args.ssot_root)
+    cfg = load_connector_config(
+        config_path=(str(args.config) if args.config else None),
+        cli_overrides=cli_overrides,
+        repo_root=root,
+    )
+
+    connectors_raw = args.connectors if args.connectors is not None else args.source
+    if connectors_raw is None:
+        connectors = list(cfg.enabled_connectors)
+    else:
+        connectors = [c.strip() for c in str(connectors_raw).split(",") if c.strip()]
+
+    # Determine effective defaults and apply CLI overrides.
+    zip_enabled = bool(cfg.zip_enabled)
+    if bool(args.zip):
+        zip_enabled = True
+    if bool(args.no_zip):
+        zip_enabled = False
+
+    debug_paths = bool(cfg.debug_paths)
+    if bool(args.debug_paths):
+        debug_paths = True
+    if bool(args.no_debug_paths):
+        debug_paths = False
+
+    skip_processed = bool(cfg.skip_processed)
+    if bool(args.reprocess):
+        skip_processed = False
+    if bool(args.skip_processed):
+        skip_processed = True
+    reprocess = not skip_processed
+
+    if debug_paths:
+        os.environ["VO3LK3R_DEBUG_PATHS"] = "1"
+    else:
+        os.environ.pop("VO3LK3R_DEBUG_PATHS", None)
+
+    inbox_override = (root / args.inbox).resolve() if args.inbox else None
+    outbox_override = (root / args.outbox).resolve() if args.outbox else None
+
+    # Limit: CLI wins; otherwise config.
+    limit: int | None
+    if args.limit is not None:
+        try:
+            lim = int(args.limit)
+        except Exception:
+            raise SystemExit("--limit must be an integer")
+        limit = None if lim <= 0 else lim
+    else:
+        limit = cfg.limit
+
+    results = run_ingest_once(
+        project_root=root,
+        connectors=connectors,
+        zip_enabled=zip_enabled,
+        inbox_dir_override=inbox_override,
+        outbox_dir_override=outbox_override,
+        inbox_dir_overrides=dict(cfg.inbox_by_connector),
+        outbox_dir_overrides=dict(cfg.outbox_by_connector),
+        ssot_root=cfg.ssot_root,
+        reprocess=reprocess,
+        only=(str(args.only).strip() if args.only else None),
+        limit=limit,
+    )
 
     def _result_to_jsonable(r: Result) -> dict:
         return {
diff --git a/tests/run.py b/tests/run.py
index 60dc187..4ca0b22 100644
--- a/tests/run.py
+++ b/tests/run.py
@@ -171,20 +171,33 @@ def run_ingest_smoke_workspace() -> int:
     outbox_msg_dir = outbox / msg_stem
     work_dir = (project_root / "output" / "ingest" / "telegram" / msg_stem).resolve()
     processed_path = (inbox / "_processed" / msg_path.name).resolve()
+    ssot_root = (project_root / "output" / "ssot_test").resolve()
 
     try:
         if outbox_msg_dir.exists():
             shutil.rmtree(outbox_msg_dir)
 
-        results = run_ingest_once(project_root=project_root, connectors=["telegram"], zip_enabled=True)
-        if not results:
-            print("ERROR: ingest returned no results")
-            return 41
+        if ssot_root.exists():
+            shutil.rmtree(ssot_root)
 
-        # Expect at least one result for our message id
-        match = [r for r in results if getattr(r, "message_id", "") == msg_stem]
-        if not match:
-            print("ERROR: ingest did not process expected message id:", msg_stem)
+        # Exercise CLI surface for --ssot-root.
+        try:
+            subprocess.run(
+                [
+                    sys.executable,
+                    "-m",
+                    "src.ingest",
+                    "--connectors",
+                    "telegram",
+                    "--ssot-root",
+                    str(ssot_root),
+                    "--no-zip",
+                ],
+                cwd=str(project_root),
+                check=True,
+            )
+        except subprocess.CalledProcessError as e:
+            print("ERROR: ingest CLI failed:", e)
             return 41
 
         if not outbox_msg_dir.exists():
@@ -218,6 +231,539 @@ def run_ingest_smoke_workspace() -> int:
                 shutil.rmtree(outbox_msg_dir)
         except Exception:
             pass
+        try:
+            if work_dir.exists():
+                shutil.rmtree(work_dir)
+        except Exception:
+            pass
+        try:
+            if processed_path.exists():
+                processed_path.unlink()
+        except Exception:
+            pass
+        try:
+            if msg_path.exists():
+                msg_path.unlink()
+        except Exception:
+            pass
+        try:
+            if ssot_root.exists():
+                shutil.rmtree(ssot_root)
+        except Exception:
+            pass
+
+
+def run_daily_autopilot_workspace() -> int:
+    """Daily Autopilot (workspace).
+
+    - Creates a sandbox ssot-root
+    - Uses a fixture connector config (telegram)
+    - Drops 2 messages into the configured inbox:
+        * CONTENT NEW
+        * LEGAL NEW with attachment
+    - Runs: python -m src.daily --date 2025-01-01 --config <fixture> --ssot-root ... --out ... --statepack
+    - Asserts: digest + manifests exist, registers updated, statepack zip created.
+    """
+
+    project_root = _project_root()
+
+    fixture_cfg = (project_root / "tests" / "fixtures" / "daily_config.json").resolve()
+    if not fixture_cfg.exists():
+        print("ERROR: daily fixture config missing:", fixture_cfg)
+        return 210
+
+    ssot_root = (project_root / "output" / "ssot_test").resolve()
+    out_base = (project_root / "output" / "daily_test").resolve()
+    daily_dir = (out_base / "2025-01-01").resolve()
+    digest_path = (daily_dir / "DAILY_DIGEST.md").resolve()
+
+    inbox = (project_root / "output" / "_daily_fixture_inbox" / "telegram").resolve()
+    outbox = (project_root / "output" / "_daily_fixture_outbox" / "telegram").resolve()
+    inbox.mkdir(parents=True, exist_ok=True)
+    outbox.mkdir(parents=True, exist_ok=True)
+
+    msg1_stem = "daily_content_001"
+    msg2_stem = "daily_legal_001"
+
+    msg1_path = (inbox / f"{msg1_stem}.txt").resolve()
+    msg2_path = (inbox / f"{msg2_stem}.txt").resolve()
+    attach_path = (inbox / f"{msg2_stem}__attach_01.txt").resolve()
+
+    # Keep content minimal, deterministic, and valid tagging spec v1.
+    msg1_text = (
+        "#CONTENT #NEW\n"
+        "FROM: daily_test\n"
+        "SUBJECT: Daily content item\n"
+        "TITLE: Content Task 1\n"
+        "PRIORITY: P2\n"
+        "DUE: 2025-01-07\n"
+        "\n"
+        "Write a short post about deterministic pipelines.\n"
+    )
+
+    msg2_text = (
+        "#LEGAL #NEW\n"
+        "FROM: daily_test\n"
+        "SUBJECT: Daily legal case\n"
+        "TITLE: Widerspruch Beispiel\n"
+        "PRIORITY: P1\n"
+        "DEADLINE: 2025-01-10\n"
+        "AUTHORITY: Jobcenter\n"
+        "AKTENZEICHEN: AZ-001\n"
+        "DOC_TYPE: Widerspruch\n"
+        "\n"
+        "Bitte erfasse diesen Vorgang im Register.\n"
+    )
+
+    try:
+        # Clean known outputs before run.
+        for p in [digest_path, *(_manifest_paths_for_primary(digest_path))]:
+            try:
+                if p.exists():
+                    p.unlink()
+            except Exception:
+                pass
+
+        if daily_dir.exists():
+            try:
+                shutil.rmtree(daily_dir)
+            except Exception:
+                pass
+
+        if ssot_root.exists():
+            shutil.rmtree(ssot_root)
+
+        # Clear fixture outbox + processed.
+        if (inbox / "_processed").exists():
+            shutil.rmtree(inbox / "_processed")
+        if outbox.exists():
+            shutil.rmtree(outbox)
+            outbox.mkdir(parents=True, exist_ok=True)
+
+        msg1_path.write_text(msg1_text, encoding="utf-8")
+        msg2_path.write_text(msg2_text, encoding="utf-8")
+        attach_path.write_text("attachment content\n", encoding="utf-8")
+
+        exports_dir = (project_root / "exports").resolve()
+        exports_dir.mkdir(parents=True, exist_ok=True)
+        before_statepacks = set(p.name for p in exports_dir.glob("VO3LK3R_STATEPACK_*.zip"))
+
+        try:
+            subprocess.run(
+                [
+                    sys.executable,
+                    "-m",
+                    "src.daily",
+                    "--date",
+                    "2025-01-01",
+                    "--config",
+                    str(fixture_cfg),
+                    "--ssot-root",
+                    str(ssot_root),
+                    "--out",
+                    str(out_base),
+                    "--statepack",
+                ],
+                cwd=str(project_root),
+                check=True,
+            )
+        except subprocess.CalledProcessError as e:
+            print("ERROR: daily command failed:", e)
+            return 211
+
+        if not digest_path.exists() or digest_path.stat().st_size <= 0:
+            print("ERROR: digest missing/empty:", digest_path)
+            return 212
+
+        digest_text = digest_path.read_text(encoding="utf-8")
+        if msg1_stem not in digest_text or msg2_stem not in digest_text:
+            print("ERROR: digest missing expected message ids")
+            return 213
+
+        try:
+            _validate_manifest_files(digest_path)
+        except Exception as e:
+            print("ERROR: digest manifest validation failed:", e)
+            return 214
+
+        # SSOT registers updated
+        reg_dir = (ssot_root / "registers").resolve()
+        legal_csv = (reg_dir / "legal_cases.csv").resolve()
+        content_csv = (reg_dir / "content_queue.csv").resolve()
+        if not legal_csv.exists() or legal_csv.stat().st_size <= 0:
+            print("ERROR: missing/empty legal register:", legal_csv)
+            return 215
+        if not content_csv.exists() or content_csv.stat().st_size <= 0:
+            print("ERROR: missing/empty content register:", content_csv)
+            return 215
+
+        legal_rows = list(csv.reader(legal_csv.read_text(encoding="utf-8").splitlines()))
+        content_rows = list(csv.reader(content_csv.read_text(encoding="utf-8").splitlines()))
+        if len(legal_rows) < 2:
+            print("ERROR: expected at least one legal row")
+            return 216
+        if len(content_rows) < 2:
+            print("ERROR: expected at least one content row")
+            return 216
+
+        after_statepacks = set(p.name for p in exports_dir.glob("VO3LK3R_STATEPACK_*.zip"))
+        new_statepacks = sorted(after_statepacks - before_statepacks)
+        if not new_statepacks:
+            print("ERROR: expected statepack zip to be created")
+            return 217
+
+        print("DAILY AUTOPILOT: OK")
+        return 0
+    finally:
+        # Cleanup: inbox messages + attachment
+        try:
+            if msg1_path.exists():
+                msg1_path.unlink()
+        except Exception:
+            pass
+        try:
+            if msg2_path.exists():
+                msg2_path.unlink()
+        except Exception:
+            pass
+        try:
+            if attach_path.exists():
+                attach_path.unlink()
+        except Exception:
+            pass
+        # Cleanup fixture folders + outputs
+        try:
+            if (inbox / "_processed").exists():
+                shutil.rmtree(inbox / "_processed")
+        except Exception:
+            pass
+        try:
+            if outbox.exists():
+                shutil.rmtree(outbox)
+        except Exception:
+            pass
+        try:
+            if daily_dir.exists():
+                shutil.rmtree(daily_dir)
+        except Exception:
+            pass
+        try:
+            if ssot_root.exists():
+                shutil.rmtree(ssot_root)
+        except Exception:
+            pass
+
+
+def run_compliance_snapshot_workspace() -> int:
+    """Compliance Snapshot exporter (workspace).
+
+    Creates:
+    - sandbox ssot_root with registers + schemas
+    - 2 daily digest fixture files under output/daily/<date>/
+    Runs:
+    - python -m src.compliance_snapshot --from <d1> --to <d2> --ssot-root <...> --out <...> --zip
+    Asserts:
+    - deterministic output structure exists
+    - HASHES.sha256 contains expected paths
+    - compliance.manifest.json exists and references inventory/hashes
+    - export ZIP exists and contains expected entries
+    """
+
+    project_root = _project_root()
+    sys.path.insert(0, str(project_root))
+
+    try:
+        from src.evidence import write_manifest_for_primary
+    except Exception as e:
+        print("ERROR: could not import src.evidence.write_manifest_for_primary:", e)
+        return 260
+
+    d1 = "2099-01-01"
+    d2 = "2099-01-02"
+
+    ssot_root = (project_root / "output" / "_compliance_ssot").resolve()
+    regs = (ssot_root / "registers").resolve()
+    schemas = (ssot_root / "schemas").resolve()
+
+    daily_root = (project_root / "output" / "daily").resolve()
+    digest_dir_1 = (daily_root / d1).resolve()
+    digest_dir_2 = (daily_root / d2).resolve()
+
+    evidence_dir = (project_root / "output" / "_compliance_evidence").resolve()
+    evidence_manifest = (evidence_dir / "response.manifest.json").resolve()
+    evidence_manifest_sha = (evidence_dir / "response.manifest.sha256").resolve()
+
+    out_base = (project_root / "output" / "_compliance_snapshot_out").resolve()
+    packet_root = (out_base / f"COMPLIANCE_{d1}_{d2}").resolve()
+
+    try:
+        # Clean any leftovers from a previous run.
+        for p in [ssot_root, out_base, evidence_dir, digest_dir_1, digest_dir_2]:
+            try:
+                if p.exists():
+                    shutil.rmtree(p)
+            except Exception:
+                pass
+
+        regs.mkdir(parents=True, exist_ok=True)
+        schemas.mkdir(parents=True, exist_ok=True)
+        evidence_dir.mkdir(parents=True, exist_ok=True)
+
+        # Minimal SSOT snapshot files.
+        reg_csv = (regs / "legal_cases.csv").resolve()
+        reg_csv.write_text("id,status\nCASE-001,open\n", encoding="utf-8")
+        schema_json = (schemas / "legal_cases.schema.json").resolve()
+        schema_json.write_text('{"title":"legal_cases","type":"object"}\n', encoding="utf-8")
+
+        # Evidence manifest files referenced by digests.
+        evidence_manifest.write_text("{}\n", encoding="utf-8")
+        import hashlib
+
+        evidence_manifest_sha.write_text(hashlib.sha256(evidence_manifest.read_bytes()).hexdigest() + "\n", encoding="utf-8")
+
+        def write_digest(date_str: str, case_id: str) -> Path:
+            ddir = (daily_root / date_str).resolve()
+            ddir.mkdir(parents=True, exist_ok=True)
+            digest_md = (ddir / "DAILY_DIGEST.md").resolve()
+
+            rel_mj = evidence_manifest.relative_to(project_root).as_posix()
+            rel_ms = evidence_manifest_sha.relative_to(project_root).as_posix()
+
+            digest_md.write_text(
+                "\n".join(
+                    [
+                        f"# DAILY DIGEST ÔÇö {date_str}",
+                        "",
+                        "## Messages",
+                        f"### telegram/{case_id}",
+                        "- status: ok",
+                        "- artifacts:",
+                        f"  - {rel_mj}  (sha256=TEST)",
+                        f"  - {rel_ms}  (sha256=TEST)",
+                        "",
+                        "## Registry Changes",
+                        f"- append {reg_csv} id={case_id} before= after=",
+                        "",
+                    ]
+                )
+                + "\n",
+                encoding="utf-8",
+            )
+
+            write_manifest_for_primary(
+                primary_path=digest_md,
+                artifacts=[digest_md, reg_csv],
+                context={
+                    "pipeline": "daily_fixture",
+                    "date": date_str,
+                    "ssot_changes": [
+                        {
+                            "operation": "append",
+                            "target": str(reg_csv),
+                            "record_id": case_id,
+                            "before_sha256": "",
+                            "after_sha256": "",
+                        }
+                    ],
+                },
+                schema_version="1.0",
+            )
+            return digest_md
+
+        write_digest(d1, "CASE-001")
+        write_digest(d2, "CASE-002")
+
+        try:
+            subprocess.run(
+                [
+                    sys.executable,
+                    "-m",
+                    "src.compliance_snapshot",
+                    "--from",
+                    d1,
+                    "--to",
+                    d2,
+                    "--ssot-root",
+                    str(ssot_root),
+                    "--out",
+                    str(out_base),
+                    "--zip",
+                ],
+                cwd=str(project_root),
+                check=True,
+            )
+        except subprocess.CalledProcessError as e:
+            print("ERROR: compliance snapshot command failed:", e)
+            return 261
+
+        idx = (packet_root / "00_INDEX" / "COMPLIANCE_INDEX.md").resolve()
+        inv = (packet_root / "00_INDEX" / "FILE_INVENTORY.csv").resolve()
+        hashes = (packet_root / "00_INDEX" / "HASHES.sha256").resolve()
+        mfj = (packet_root / "00_INDEX" / "compliance.manifest.json").resolve()
+        mfs = (packet_root / "00_INDEX" / "compliance.manifest.sha256").resolve()
+        z = (packet_root / "99_EXPORT" / f"COMPLIANCE_{d1}_{d2}.zip").resolve()
+
+        for p in [idx, inv, hashes, mfj, mfs, z]:
+            if not p.exists() or p.stat().st_size <= 0:
+                print("ERROR: missing/empty expected output:", p)
+                return 262
+
+        hashes_text = hashes.read_text(encoding="utf-8")
+        required_paths = [
+            "00_INDEX/COMPLIANCE_INDEX.md",
+            "00_INDEX/FILE_INVENTORY.csv",
+            "00_INDEX/compliance.manifest.json",
+            f"01_ACTIVITY/DAILY_DIGEST_{d1}.md",
+            f"01_ACTIVITY/DAILY_DIGEST_{d2}.md",
+            f"99_EXPORT/COMPLIANCE_{d1}_{d2}.zip",
+        ]
+        for rel in required_paths:
+            if f"  {rel}" not in hashes_text:
+                print("ERROR: HASHES.sha256 missing expected rel path:", rel)
+                return 263
+
+        try:
+            payload = json.loads(mfj.read_text(encoding="utf-8"))
+        except Exception as e:
+            print("ERROR: compliance.manifest.json invalid json:", e)
+            return 264
+
+        outputs = payload.get("outputs") if isinstance(payload.get("outputs"), dict) else {}
+        if outputs.get("inventory_csv") != "00_INDEX/FILE_INVENTORY.csv":
+            print("ERROR: manifest missing inventory_csv reference")
+            return 265
+        if outputs.get("hashes_sha256") != "00_INDEX/HASHES.sha256":
+            print("ERROR: manifest missing hashes_sha256 reference")
+            return 265
+        if not str(outputs.get("zip") or "").startswith("99_EXPORT/"):
+            print("ERROR: manifest missing zip reference")
+            return 265
+
+        try:
+            with zipfile.ZipFile(z, "r") as zf:
+                names = set(zf.namelist())
+        except Exception as e:
+            print("ERROR: unable to read export zip:", e)
+            return 266
+
+        expected_in_zip = {
+            f"COMPLIANCE_{d1}_{d2}/00_INDEX/COMPLIANCE_INDEX.md",
+            f"COMPLIANCE_{d1}_{d2}/01_ACTIVITY/DAILY_DIGEST_{d1}.md",
+        }
+        if not expected_in_zip.issubset(names):
+            print("ERROR: export zip missing expected entries")
+            return 267
+
+        print("COMPLIANCE SNAPSHOT: OK")
+        return 0
+    finally:
+        # Clean test-created artifacts.
+        for p in [out_base, evidence_dir, ssot_root]:
+            try:
+                if p.exists():
+                    shutil.rmtree(p)
+            except Exception:
+                pass
+        for p in [digest_dir_1, digest_dir_2]:
+            try:
+                if p.exists():
+                    shutil.rmtree(p)
+            except Exception:
+                pass
+
+
+def run_ingest_with_connector_config_workspace() -> int:
+    """Runs ingest with --config only (no other flags).
+
+    Asserts:
+    - enabled_connectors is read from config
+    - inbox/outbox paths are taken from config
+    - ssot_root writes go to configured directory
+    """
+
+    project_root = _project_root()
+    cfg_path = (project_root / "tests" / "fixtures" / "connector_config.json").resolve()
+    if not cfg_path.exists():
+        print("ERROR: missing fixture config:", cfg_path)
+        return 46
+
+    inbox = (project_root / "output" / "_fixture_inbox" / "telegram").resolve()
+    outbox = (project_root / "output" / "_fixture_outbox" / "telegram").resolve()
+    ssot_root = (project_root / "output" / "_fixture_ssot").resolve()
+
+    msg_id = f"cfg_smoke_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
+    msg_path = (inbox / f"{msg_id}.txt").resolve()
+    outbox_msg_dir = (outbox / msg_id).resolve()
+
+    try:
+        for d in (inbox, outbox, ssot_root):
+            if d.exists():
+                shutil.rmtree(d)
+            d.mkdir(parents=True, exist_ok=True)
+
+        msg_text = (
+            "#LEGAL #NEW\n"
+            "FROM: tests\n"
+            f"CASE_ID: {msg_id}\n"
+            "SUBJECT: config smoke\n"
+            "\n"
+            "hello from config smoke\n"
+        )
+        msg_path.write_text(msg_text, encoding="utf-8")
+
+        try:
+            subprocess.run(
+                [
+                    sys.executable,
+                    "-m",
+                    "src.ingest",
+                    "--config",
+                    str(cfg_path),
+                ],
+                cwd=str(project_root),
+                check=True,
+            )
+        except subprocess.CalledProcessError as e:
+            print("ERROR: ingest failed with --config only:", e)
+            return 46
+
+        if not outbox_msg_dir.exists():
+            print("ERROR: expected outbox message dir under configured outbox:", outbox_msg_dir)
+            return 47
+
+        response = outbox_msg_dir / "response.json"
+        if not response.exists():
+            print("ERROR: missing response.json in configured outbox:", response)
+            return 47
+
+        reg = (ssot_root / "registers" / "legal_cases.csv").resolve()
+        if not reg.exists():
+            print("ERROR: expected ssot registry under configured ssot_root:", reg)
+            return 48
+
+        default_outbox_dir = (project_root / "data" / "outbox" / "telegram" / msg_id).resolve()
+        if default_outbox_dir.exists():
+            print("ERROR: should not write to default data/outbox when config overrides are set")
+            return 49
+
+        print("INGEST (config profile): OK")
+        return 0
+    finally:
+        try:
+            if inbox.exists():
+                shutil.rmtree(inbox.parent)
+        except Exception:
+            pass
+        try:
+            if outbox.exists():
+                shutil.rmtree(outbox.parent)
+        except Exception:
+            pass
+        try:
+            if ssot_root.exists():
+                shutil.rmtree(ssot_root)
+        except Exception:
+            pass
 
 
 def run_ingest_tagging_spec_v1_workspace() -> int:
@@ -244,48 +790,85 @@ def run_ingest_tagging_spec_v1_workspace() -> int:
     inbox.mkdir(parents=True, exist_ok=True)
     outbox.mkdir(parents=True, exist_ok=True)
 
-    # Snapshot registry so we can restore workspace state.
-    legal_reg = (project_root / "01_SYSTEM" / "registers" / "legal_cases.csv").resolve()
-    legal_reg_bytes = legal_reg.read_bytes() if legal_reg.exists() else b""
-
     stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
-    msg_stem = f"tagging_v1_{stamp}"
-    msg_path = inbox / f"{msg_stem}.txt"
-    attach_path = inbox / f"{msg_stem}__attach_01.txt"
-    msg_text = (
-        "#LEGAL #NEW #OUT:PDF\n"
-        "FROM: telegram\n"
-        f"CASE_ID: {msg_stem}\n"
-        "SUBJECT: tagging spec v1 pdf\n"
-        "NOTES: created by tests\n"
-        "\n"
-        "hello legal world\n"
-    )
-    msg_path.write_text(msg_text, encoding="utf-8")
-    attach_path.write_text("hello attachment\n", encoding="utf-8")
+    ssot_root = (project_root / "output" / "ssot_test").resolve()
+
+    def _run_one(*, suffix: str, debug_paths: bool) -> tuple[str, Path, Path, Path, Path]:
+        msg_stem = f"tagging_v1_{stamp}_{suffix}"
+        msg_path = inbox / f"{msg_stem}.txt"
+        attach_path = inbox / f"{msg_stem}__attach_01.txt"
+        msg_text = (
+            "#LEGAL #NEW #OUT:PDF\n"
+            "FROM: telegram\n"
+            f"CASE_ID: {msg_stem}\n"
+            "SUBJECT: tagging spec v1 pdf\n"
+            "NOTES: created by tests\n"
+            "\n"
+            "hello legal world\n"
+        )
+        msg_path.write_text(msg_text, encoding="utf-8")
+        attach_path.write_text("hello attachment\n", encoding="utf-8")
 
-    outbox_msg_dir = outbox / msg_stem
-    work_dir = (project_root / "output" / "ingest" / "telegram" / msg_stem).resolve()
-    processed_path = (inbox / "_processed" / msg_path.name).resolve()
+        outbox_msg_dir = outbox / msg_stem
+        work_dir = (project_root / "output" / "ingest" / "telegram" / msg_stem).resolve()
+        processed_path = (inbox / "_processed" / msg_path.name).resolve()
 
-    try:
         if outbox_msg_dir.exists():
             shutil.rmtree(outbox_msg_dir)
 
-        results = run_ingest_once(project_root=project_root, connectors=["telegram"], zip_enabled=True)
+        # Snapshot repo registry so we can assert it remains unchanged.
+        repo_legal_reg = (project_root / "01_SYSTEM" / "registers" / "legal_cases.csv").resolve()
+        repo_legal_bytes = repo_legal_reg.read_bytes() if repo_legal_reg.exists() else None
+
+        old_env = os.environ.get("VO3LK3R_DEBUG_PATHS")
+        try:
+            if debug_paths:
+                os.environ["VO3LK3R_DEBUG_PATHS"] = "1"
+            else:
+                if "VO3LK3R_DEBUG_PATHS" in os.environ:
+                    del os.environ["VO3LK3R_DEBUG_PATHS"]
+
+            results = run_ingest_once(
+                project_root=project_root,
+                connectors=["telegram"],
+                zip_enabled=True,
+                ssot_root=ssot_root,
+                only=msg_stem,
+            )
+        finally:
+            if old_env is None:
+                os.environ.pop("VO3LK3R_DEBUG_PATHS", None)
+            else:
+                os.environ["VO3LK3R_DEBUG_PATHS"] = old_env
+
         match = [r for r in results if getattr(r, "message_id", "") == msg_stem]
         if not match:
-            print("ERROR: tagging v1 ingest did not process expected message id:", msg_stem)
-            return 51
+            raise RuntimeError(f"tagging v1 ingest did not process expected message id: {msg_stem}")
 
         if not outbox_msg_dir.exists():
-            print("ERROR: outbox message dir not created:", outbox_msg_dir)
-            return 52
+            raise RuntimeError(f"outbox message dir not created: {outbox_msg_dir}")
 
         response = outbox_msg_dir / "response.json"
         if not response.exists():
-            print("ERROR: missing response.json:", response)
-            return 52
+            raise RuntimeError(f"missing response.json: {response}")
+
+        # Repo registry should not be modified when ssot_root is provided
+        if repo_legal_bytes is not None and repo_legal_reg.exists():
+            after = repo_legal_reg.read_bytes()
+            if after != repo_legal_bytes:
+                raise RuntimeError("repo legal_cases.csv was modified but should remain unchanged")
+
+        return msg_stem, outbox_msg_dir, work_dir, processed_path, attach_path
+
+    try:
+        if ssot_root.exists():
+            shutil.rmtree(ssot_root)
+
+        # Default mode (privacy-safe)
+        msg_stem_default, outbox_msg_dir, work_dir, processed_path, attach_path = _run_one(
+            suffix="default", debug_paths=False
+        )
+        response = outbox_msg_dir / "response.json"
 
         # PDF artifact should exist (OUT:PDF)
         pdfs = list(outbox_msg_dir.glob("*.pdf"))
@@ -311,13 +894,38 @@ def run_ingest_tagging_spec_v1_workspace() -> int:
             return 54
 
         attachments = ctx.get("attachments") or []
-        if not any((a.get("name") == attach_path.name and a.get("exists") is True) for a in attachments):
+        attach_rows = [a for a in attachments if a.get("name") == attach_path.name and a.get("exists") is True]
+        if not attach_rows:
             print("ERROR: expected attachment to be discovered and marked exists")
             return 54
+        sha = (attach_rows[0].get("sha256") or "").strip()
+        if len(sha) != 64:
+            print("ERROR: expected attachment sha256 to be present (64 hex chars)")
+            return 54
+        if any(c not in "0123456789abcdef" for c in sha.lower()):
+            print("ERROR: expected attachment sha256 to be hex")
+            return 54
+
+        b = attach_rows[0].get("bytes")
+        if not isinstance(b, int) or b <= 0:
+            print("ERROR: expected attachment bytes to be present (>0)")
+            return 54
+
+        pr = (attach_rows[0].get("path_rel") or "").strip()
+        if not pr:
+            print("ERROR: expected attachment path_rel to be present")
+            return 54
+        if len(pr) >= 2 and pr[1] == ":":
+            print("ERROR: expected path_rel to be relative (no drive letter)")
+            return 54
+        if attach_rows[0].get("path_abs") not in (None, "") and ("path_abs" in attach_rows[0]):
+            print("ERROR: expected path_abs to be absent/null by default")
+            return 54
 
-        # Registry append for #NEW
+        # Registry append for #NEW should go to ssot_root
+        legal_reg = (ssot_root / "registers" / "legal_cases.csv").resolve()
         if not legal_reg.exists():
-            print("ERROR: expected legal_cases.csv to exist:", legal_reg)
+            print("ERROR: expected ssot legal_cases.csv to exist:", legal_reg)
             return 55
         rows = [
             r
@@ -327,7 +935,7 @@ def run_ingest_tagging_spec_v1_workspace() -> int:
         if not rows:
             print("ERROR: expected at least one row in legal_cases.csv after #NEW")
             return 55
-        if rows[-1].get("id") != msg_stem:
+        if rows[-1].get("id") != msg_stem_default:
             print("ERROR: expected last registry row id to match CASE_ID")
             return 55
         if not rows[-1].get("artifact_path") or not rows[-1].get("source"):
@@ -337,8 +945,146 @@ def run_ingest_tagging_spec_v1_workspace() -> int:
             print("ERROR: expected registry row to include created_at and updated_at")
             return 55
 
+        # Outbox snapshot of affected register
+        snap = outbox_msg_dir / "legal_cases.csv"
+        if not snap.exists() or snap.stat().st_size <= 0:
+            print("ERROR: expected outbox snapshot of register:", snap)
+            return 56
+
+        # Debug mode: path_abs should be present
+        _msg_stem_debug, outbox2, work2, processed2, attach2 = _run_one(suffix="debug", debug_paths=True)
+        response2 = outbox2 / "response.json"
+        mj2, _ms2 = _manifest_paths_for_primary(response2)
+        payload2 = json.loads(mj2.read_text(encoding="utf-8"))
+        ctx2 = payload2.get("context") or {}
+        att2 = ctx2.get("attachments") or []
+        rows2 = [a for a in att2 if a.get("name") == attach2.name and a.get("exists") is True]
+        if not rows2:
+            print("ERROR: expected attachment in debug run")
+            return 54
+        if not (rows2[0].get("path_abs") or "").strip():
+            print("ERROR: expected path_abs to be present in debug mode")
+            return 54
+
         print("TAGGING V1: OK")
         return 0
+    finally:
+        # Cleanup
+        try:
+            # Remove all tagging_v1_* outbox dirs created by this test.
+            for p in outbox.glob(f"tagging_v1_{stamp}_*"):
+                if p.is_dir():
+                    shutil.rmtree(p)
+        except Exception:
+            pass
+        try:
+            for p in (project_root / "output" / "ingest" / "telegram").glob(f"tagging_v1_{stamp}_*"):
+                if p.is_dir():
+                    shutil.rmtree(p)
+        except Exception:
+            pass
+        try:
+            for p in (inbox / "_processed").glob(f"tagging_v1_{stamp}_*.txt"):
+                try:
+                    p.unlink()
+                except Exception:
+                    pass
+        except Exception:
+            pass
+        try:
+            for p in inbox.glob(f"tagging_v1_{stamp}_*.txt"):
+                try:
+                    p.unlink()
+                except Exception:
+                    pass
+        except Exception:
+            pass
+        try:
+            for p in inbox.glob(f"tagging_v1_{stamp}_*__attach_*.txt"):
+                try:
+                    p.unlink()
+                except Exception:
+                    pass
+        except Exception:
+            pass
+        try:
+            if ssot_root.exists():
+                shutil.rmtree(ssot_root)
+        except Exception:
+            pass
+
+
+def run_ingest_attachment_sha256_workspace() -> int:
+    """Ingest attachment sha256 test (workspace).
+
+    Verifies that a discovered attachment entry includes a sha256 (64 hex chars)
+    in the response manifest context.
+    """
+
+    project_root = _project_root()
+    sys.path.insert(0, str(project_root))
+
+    try:
+        from src.ingest import run_ingest_once
+    except Exception as e:
+        print("ERROR: could not import src.ingest.run_ingest_once:", e)
+        return 60
+
+    inbox = (project_root / "data" / "inbox" / "telegram").resolve()
+    outbox = (project_root / "data" / "outbox" / "telegram").resolve()
+    inbox.mkdir(parents=True, exist_ok=True)
+    outbox.mkdir(parents=True, exist_ok=True)
+
+    msg_stem = "msg_test_attachments"
+    msg_path = inbox / f"{msg_stem}.txt"
+    attach_path = inbox / f"{msg_stem}__attach_01.txt"
+
+    msg_text = (
+        "#LEGAL #NEW\n"
+        "FROM: tests\n"
+        f"CASE_ID: {msg_stem}\n"
+        "SUBJECT: attachment sha256 test\n"
+        "\n"
+        "hello attachment sha test\n"
+    )
+
+    outbox_msg_dir = outbox / msg_stem
+    work_dir = (project_root / "output" / "ingest" / "telegram" / msg_stem).resolve()
+    processed_path = (inbox / "_processed" / msg_path.name).resolve()
+    ssot_root = (project_root / "output" / "ssot_test").resolve()
+
+    try:
+        # Ensure deterministic state
+        try:
+            if outbox_msg_dir.exists():
+                shutil.rmtree(outbox_msg_dir)
+        except Exception:
+            pass
+        try:
+            if work_dir.exists():
+                shutil.rmtree(work_dir)
+        except Exception:
+            pass
+        try:
+            if processed_path.exists():
+                processed_path.unlink()
+        except Exception:
+            pass
+        try:
+            if msg_path.exists():
+                msg_path.unlink()
+        except Exception:
+            pass
+        try:
+            if attach_path.exists():
+                attach_path.unlink()
+        except Exception:
+            pass
+        try:
+            if ssot_root.exists():
+                shutil.rmtree(ssot_root)
+        except Exception:
+            pass
     finally:
         # Cleanup
         try:
@@ -367,8 +1113,54 @@ def run_ingest_tagging_spec_v1_workspace() -> int:
         except Exception:
             pass
         try:
-            if legal_reg.exists():
-                legal_reg.write_bytes(legal_reg_bytes)
+            if ssot_root.exists():
+                shutil.rmtree(ssot_root)
+        except Exception:
+            pass
+
+
+def run_ssot_lifecycle_workspace() -> int:
+    """SSOT lifecycle tests for LEGAL/CONTENT/PRODUCT/AFF."""
+
+    project_root = _project_root()
+    sys.path.insert(0, str(project_root))
+
+    try:
+        from src.ingest import run_ingest_once
+    except Exception as e:
+        print("ERROR: could not import src.ingest.run_ingest_once:", e)
+        return 70
+
+    inbox = (project_root / "data" / "inbox" / "telegram").resolve()
+    outbox = (project_root / "data" / "outbox" / "telegram").resolve()
+    processed_dir = (inbox / "_processed").resolve()
+    inbox.mkdir(parents=True, exist_ok=True)
+    outbox.mkdir(parents=True, exist_ok=True)
+    processed_dir.mkdir(parents=True, exist_ok=True)
+
+    # Avoid cross-run interference without deleting non-test messages.
+    for p in inbox.glob("ssot_*.txt"):
+        try:
+            p.unlink()
+        except Exception:
+            pass
+    for p in processed_dir.glob("ssot_*.txt"):
+        try:
+            p.unlink()
+        except Exception:
+            pass
+
+    ssot_root = (project_root / "output" / "ssot_test").resolve()
+
+    def _write_and_run(msg_id: str, text: str) -> Path:
+        msg_path = (inbox / f"{msg_id}.txt").resolve()
+        outbox_msg_dir = (outbox / msg_id).resolve()
+        processed_path = (processed_dir / msg_path.name).resolve()
+        work_dir = (project_root / "output" / "ingest" / "telegram" / msg_id).resolve()
+
+        try:
+            if outbox_msg_dir.exists():
+                shutil.rmtree(outbox_msg_dir)
         except Exception:
             pass
         try:
@@ -387,6 +1179,432 @@ def run_ingest_tagging_spec_v1_workspace() -> int:
         except Exception:
             pass
 
+        msg_path.write_text(text, encoding="utf-8")
+
+        results = run_ingest_once(
+            project_root=project_root,
+            connectors=["telegram"],
+            zip_enabled=False,
+            ssot_root=ssot_root,
+        )
+        match = [r for r in results if getattr(r, "message_id", "") == msg_id]
+        if not match:
+            raise RuntimeError(f"expected message id not processed: {msg_id}")
+
+        return outbox_msg_dir
+
+    def _read_registry_row(reg_path: Path, record_id: str) -> dict[str, str]:
+        rows = [
+            r
+            for r in csv.DictReader(reg_path.read_text(encoding="utf-8").splitlines())
+            if (r.get("id") or "") == record_id
+        ]
+        if not rows:
+            raise RuntimeError(f"row id not found in {reg_path}: {record_id}")
+        return rows[0]
+
+    def _read_ssot_meta(outbox_msg_dir: Path) -> dict:
+        response = outbox_msg_dir / "response.json"
+        mj, _ms = _manifest_paths_for_primary(response)
+        payload = json.loads(mj.read_text(encoding="utf-8"))
+        ctx = payload.get("context") or {}
+        return ctx.get("ssot") or {}
+
+    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
+
+    try:
+        if ssot_root.exists():
+            shutil.rmtree(ssot_root)
+    except Exception:
+        pass
+
+    try:
+        # Failure: UPDATE missing ID (must fail and not write anything)
+        msg_fail = f"ssot_fail_missing_id_{stamp}"
+        outbox_fail = _write_and_run(
+            msg_fail,
+            "\n".join(
+                [
+                    "#CONTENT #UPDATE",
+                    "FROM: tests",
+                    "PLATFORM: X",
+                    "",
+                    "fail",
+                    "",
+                ]
+            ),
+        )
+        resp_fail = json.loads((outbox_fail / "response.json").read_text(encoding="utf-8"))
+        if resp_fail.get("status") != "fail":
+            print("ERROR: expected missing ID UPDATE to fail")
+            return 74
+        if (ssot_root / "registers").exists():
+            regs = list((ssot_root / "registers").glob("*.csv"))
+            if regs:
+                print("ERROR: unexpected registries written on missing ID UPDATE")
+                return 74
+
+        domains = [
+            {"domain": "LEGAL", "registry": "legal_cases.csv", "field": "authority", "new": "Jobcenter", "update": "Agentur"},
+            {"domain": "CONTENT", "registry": "content_queue.csv", "field": "platform", "new": "YouTube", "update": "TikTok"},
+            {"domain": "PRODUCT", "registry": "products.csv", "field": "price", "new": "10", "update": "20"},
+            {"domain": "AFF", "registry": "affiliates.csv", "field": "url", "new": "https://example.invalid/a", "update": "https://example.invalid/b"},
+        ]
+
+        for d in domains:
+            domain = d["domain"]
+            record_id = f"ssot_{domain.lower()}_{stamp}"
+            reg_path = (ssot_root / "registers" / d["registry"]).resolve()
+
+            msg_new = f"ssot_{domain.lower()}_{stamp}_01_new"
+            _write_and_run(
+                msg_new,
+                "\n".join(
+                    [
+                        f"#{domain} #NEW",
+                        "FROM: tests",
+                        f"ID: {record_id}",
+                        f"{d['field'].upper()}: {d['new']}",
+                        f"SUBJECT: {domain} lifecycle new",
+                        "",
+                        "hello",
+                        "",
+                    ]
+                ),
+            )
+            if not reg_path.exists():
+                print("ERROR: expected registry to exist after NEW:", reg_path)
+                return 71
+
+            row1 = _read_registry_row(reg_path, record_id)
+            if (row1.get(d["field"]) or "").strip().lower() != str(d["new"]).strip().lower():
+                print("ERROR: NEW did not set expected field")
+                return 71
+            u1 = (row1.get("updated_at") or "").strip()
+            if not u1:
+                print("ERROR: NEW missing updated_at")
+                return 71
+
+            msg_up = f"ssot_{domain.lower()}_{stamp}_02_update"
+            outbox_up = _write_and_run(
+                msg_up,
+                "\n".join(
+                    [
+                        f"#{domain} #UPDATE",
+                        "FROM: tests",
+                        f"ID: {record_id}",
+                        f"{d['field'].upper()}: {d['update']}",
+                        "",
+                        "update",
+                        "",
+                    ]
+                ),
+            )
+
+            row2 = _read_registry_row(reg_path, record_id)
+            if (row2.get(d["field"]) or "").strip().lower() != str(d["update"]).strip().lower():
+                print("ERROR: UPDATE did not change expected field")
+                return 72
+            u2 = (row2.get("updated_at") or "").strip()
+            if not u2 or u2 == u1:
+                print("ERROR: UPDATE did not change updated_at")
+                return 72
+
+            ssot_meta = _read_ssot_meta(outbox_up)
+            if ssot_meta.get("operation") != "update":
+                print("ERROR: expected ssot.operation=update")
+                return 72
+            if ssot_meta.get("record_id") != record_id:
+                print("ERROR: expected ssot.record_id to match")
+                return 72
+            b = ((ssot_meta.get("before") or {}).get("sha256") or "").strip()
+            a = ((ssot_meta.get("after") or {}).get("sha256") or "").strip()
+            if len(b) != 64 or len(a) != 64:
+                print("ERROR: expected ssot before/after sha256")
+                return 72
+
+            msg_close = f"ssot_{domain.lower()}_{stamp}_03_close"
+            outbox_close = _write_and_run(
+                msg_close,
+                "\n".join(
+                    [
+                        f"#{domain} #CLOSE",
+                        "FROM: tests",
+                        f"ID: {record_id}",
+                        "",
+                        "close",
+                        "",
+                    ]
+                ),
+            )
+
+            row3 = _read_registry_row(reg_path, record_id)
+            if (row3.get("status") or "").strip().lower() != "closed":
+                print("ERROR: CLOSE did not set status=closed")
+                return 73
+            u3 = (row3.get("updated_at") or "").strip()
+            if not u3 or u3 == u2:
+                print("ERROR: CLOSE did not change updated_at")
+                return 73
+
+            ssot_meta = _read_ssot_meta(outbox_close)
+            if ssot_meta.get("operation") != "close":
+                print("ERROR: expected ssot.operation=close")
+                return 73
+            b = ((ssot_meta.get("before") or {}).get("sha256") or "").strip()
+            a = ((ssot_meta.get("after") or {}).get("sha256") or "").strip()
+            if len(b) != 64 or len(a) != 64:
+                print("ERROR: expected ssot before/after sha256")
+                return 73
+
+        # Failure: UPDATE non-existent ID (registry exists, must not change file)
+        aff_reg = (ssot_root / "registers" / "affiliates.csv").resolve()
+        if not aff_reg.exists():
+            print("ERROR: expected affiliates.csv to exist from prior AFF lifecycle")
+            return 75
+        before_bytes = aff_reg.read_bytes()
+        msg_aff_update_missing = f"ssot_aff_{stamp}_missing_update"
+        outbox_missing = _write_and_run(
+            msg_aff_update_missing,
+            "\n".join(
+                [
+                    "#AFF #UPDATE",
+                    "FROM: tests",
+                    f"ID: ssot_aff_missing_{stamp}",
+                    "URL: https://example.invalid/should_not_apply",
+                    "",
+                    "missing",
+                    "",
+                ]
+            ),
+        )
+        resp_missing = json.loads((outbox_missing / "response.json").read_text(encoding="utf-8"))
+        if resp_missing.get("status") != "fail":
+            print("ERROR: expected non-existent ID UPDATE to fail")
+            return 75
+        after_bytes = aff_reg.read_bytes()
+        if after_bytes != before_bytes:
+            print("ERROR: affiliates.csv changed despite missing ID")
+            return 75
+
+        print("SSOT LIFECYCLE: OK")
+        return 0
+    finally:
+        try:
+            if ssot_root.exists():
+                shutil.rmtree(ssot_root)
+        except Exception:
+            pass
+
+
+def run_queue_processor_content_workspace() -> int:
+    """Queue processor tests (CONTENT).
+
+    - Creates a sandbox SSOT with a content_queue.csv
+    - Verifies deterministic ordering by priority, due, created_at
+    - Verifies batch outputs created
+    - Verifies --advance transitions only when criteria met
+    """
+
+    project_root = _project_root()
+    sys.path.insert(0, str(project_root))
+
+    try:
+        from src.queue_processor import process_content_queue
+    except Exception as e:
+        print("ERROR: could not import src.queue_processor.process_content_queue:", e)
+        return 80
+
+    sandbox_root = Path(tempfile.mkdtemp())
+    try:
+        ssot_root = (sandbox_root / "ssot").resolve()
+        registers_dir = (ssot_root / "registers").resolve()
+        registers_dir.mkdir(parents=True, exist_ok=True)
+
+        out_dir = (sandbox_root / "out").resolve()
+        out_dir.mkdir(parents=True, exist_ok=True)
+
+        queue_csv = (registers_dir / "content_queue.csv").resolve()
+
+        # Required header prefix from schema.
+        schema_path = (project_root / "01_SYSTEM" / "schemas" / "content_queue.schema.json").resolve()
+        schema = json.loads(schema_path.read_text(encoding="utf-8"))
+        required_cols = list(schema.get("required") or [])
+
+        # Use a minimal required header initially (no new optional columns).
+        queue_csv.write_text(",".join(required_cols) + "\n", encoding="utf-8")
+
+        now = datetime.now().replace(microsecond=0)
+        rows = [
+            {
+                "id": "c1",
+                "created_at": (now.replace(hour=10, minute=0, second=0)).isoformat(),
+                "updated_at": (now.replace(hour=10, minute=0, second=0)).isoformat(),
+                "priority": "P1",
+                "due": "2025-12-20",
+                "platform": "youtube",
+                "format": "video",
+                "length": "60",
+                "status": "idea",
+                "title": "One",
+                "source": "tests",
+                "artifact_path": "",
+            },
+            {
+                "id": "c2",
+                "created_at": (now.replace(hour=9, minute=0, second=0)).isoformat(),
+                "updated_at": (now.replace(hour=9, minute=0, second=0)).isoformat(),
+                "priority": "P0",
+                "due": "2025-12-18",
+                "platform": "tiktok",
+                "format": "short",
+                "length": "30",
+                "status": "draft",
+                "title": "Two",
+                "source": "tests",
+                "artifact_path": "",
+            },
+            {
+                "id": "c3",
+                "created_at": (now.replace(hour=8, minute=0, second=0)).isoformat(),
+                "updated_at": (now.replace(hour=8, minute=0, second=0)).isoformat(),
+                "priority": "P0",
+                "due": "2025-12-18",
+                "platform": "youtube",
+                "format": "video",
+                "length": "45",
+                "status": "ready",
+                "title": "Three",
+                "source": "tests",
+                "artifact_path": "",
+            },
+            {
+                "id": "c4",
+                "created_at": (now.replace(hour=7, minute=0, second=0)).isoformat(),
+                "updated_at": (now.replace(hour=7, minute=0, second=0)).isoformat(),
+                "priority": "P2",
+                "due": "",
+                "platform": "insta",
+                "format": "post",
+                "length": "",
+                "status": "published",
+                "title": "Four",
+                "source": "tests",
+                "artifact_path": "",
+            },
+            {
+                "id": "c5",
+                "created_at": (now.replace(hour=11, minute=0, second=0)).isoformat(),
+                "updated_at": (now.replace(hour=11, minute=0, second=0)).isoformat(),
+                "priority": "P1",
+                "due": "2025-12-17",
+                "platform": "shorts",
+                "format": "short",
+                "length": "20",
+                "status": "closed",
+                "title": "Five",
+                "source": "tests",
+                "artifact_path": "",
+            },
+        ]
+
+        # Write rows.
+        with queue_csv.open("a", newline="", encoding="utf-8") as f:
+            w = csv.DictWriter(f, fieldnames=required_cols)
+            for r in rows:
+                w.writerow(r)
+
+        # Run processor without advance. Should skip published/closed.
+        res = process_content_queue(ssot_root=ssot_root, out_dir=out_dir, limit=10, advance=False)
+        # Active rows are c2,c3,c1. Ordering: P0 due 12-18 (created_at 8:00 first), then P0 created 9:00, then P1.
+        expected = ["c3", "c2", "c1"]
+        if res.selected_ids != expected:
+            print("ERROR: deterministic order mismatch")
+            print("Expected:", expected)
+            print("Got:", res.selected_ids)
+            return 81
+
+        # Batch index + per-item packet briefs
+        if not res.batch_index.exists():
+            print("ERROR: missing batch index:", res.batch_index)
+            return 82
+        for cid in expected:
+            brief = (out_dir / "content" / cid / "brief.md").resolve()
+            if not brief.exists():
+                print("ERROR: missing brief for:", cid)
+                return 82
+
+        if not res.batch_manifest_json.exists() or not res.batch_manifest_sha256.exists():
+            print("ERROR: missing batch manifests")
+            return 83
+
+        # Prepare an artifact for c2 draft -> ready transition.
+        script_path = (sandbox_root / "scripts" / "c2.md").resolve()
+        script_path.parent.mkdir(parents=True, exist_ok=True)
+        script_path.write_text("hello", encoding="utf-8")
+
+        # Modify queue to include script_path and publish_url for c3.
+        # This relies on queue_processor migration logic adding script_path/publish_url columns.
+        res2 = process_content_queue(ssot_root=ssot_root, out_dir=out_dir, limit=10, advance=False)
+        _ = res2
+
+        # Rewrite CSV with added columns and updated rows.
+        header, table = [], []
+        with queue_csv.open("r", newline="", encoding="utf-8") as f:
+            rd = csv.DictReader(f)
+            header = list(rd.fieldnames or [])
+            table = list(rd)
+        if "script_path" not in header or "publish_url" not in header:
+            print("ERROR: expected migration to add script_path and publish_url columns")
+            return 84
+
+        for r in table:
+            if r.get("id") == "c2":
+                # draft -> ready should happen when script exists
+                r["script_path"] = str(script_path)
+            if r.get("id") == "c3":
+                r["publish_url"] = "https://example.invalid/p/123"
+
+        # Write back.
+        tmp = queue_csv.with_suffix(queue_csv.suffix + ".tmp")
+        with tmp.open("w", newline="", encoding="utf-8") as f:
+            w = csv.DictWriter(f, fieldnames=header)
+            w.writeheader()
+            for r in table:
+                w.writerow({k: (r.get(k) or "") for k in header})
+        tmp.replace(queue_csv)
+
+        # Now advance: c2 draft->ready (script exists), c3 ready->published (publish_url present)
+        res3 = process_content_queue(ssot_root=ssot_root, out_dir=out_dir, limit=10, advance=True)
+        if not res3.before_queue_sha256 or not res3.after_queue_sha256:
+            print("ERROR: expected before/after sha when --advance")
+            return 85
+        if res3.before_queue_sha256 == res3.after_queue_sha256:
+            print("ERROR: expected queue hash to change when --advance triggers updates")
+            return 85
+
+        # Validate statuses updated.
+        with queue_csv.open("r", newline="", encoding="utf-8") as f:
+            rd = csv.DictReader(f)
+            final = {r.get("id"): r for r in rd}
+        if (final.get("c2", {}).get("status") or "").strip().lower() != "ready":
+            print("ERROR: expected c2 to advance to ready")
+            return 86
+        if (final.get("c3", {}).get("status") or "").strip().lower() != "published":
+            print("ERROR: expected c3 to advance to published")
+            return 86
+        if (final.get("c1", {}).get("status") or "").strip().lower() != "idea":
+            print("ERROR: expected c1 to remain idea")
+            return 86
+
+        print("QUEUE PROCESSOR (content): OK")
+        return 0
+    finally:
+        try:
+            shutil.rmtree(sandbox_root)
+        except Exception:
+            pass
+
 
 def run_smoke_isolated() -> int:
     """Fast, isolated smoke test.
@@ -741,6 +1959,266 @@ def run_pdf_smoke() -> int:
             pass
 
 
+def run_case_pack_builder_workspace() -> int:
+    """Case pack builder tests (LEGAL).
+
+    - Creates a sandbox ssot-root with registers/legal_cases.csv and an artifact letter.
+    - Creates a workspace outbox folder matching the case id containing a response manifest
+      that references an attachment.
+    - Runs the builder and asserts deterministic folder structure, hashes, zip contents,
+      and casepack.manifest.json exist.
+    """
+
+    project_root = _project_root()
+    sys.path.insert(0, str(project_root))
+
+    try:
+        from src.case_pack import build_case_pack
+        from src.evidence import write_manifest_for_primary
+    except Exception as e:
+        print("ERROR: could not import case pack builder:", e)
+        return 90
+
+    sandbox_root = Path(tempfile.mkdtemp())
+    case_id = f"case_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
+
+    outbox_case_dir = (project_root / "data" / "outbox" / "telegram" / case_id).resolve()
+
+    try:
+        ssot_root = (sandbox_root / "ssot").resolve()
+        registers_dir = (ssot_root / "registers").resolve()
+        registers_dir.mkdir(parents=True, exist_ok=True)
+
+        out_dir = (sandbox_root / "out").resolve()
+        out_dir.mkdir(parents=True, exist_ok=True)
+
+        # Build minimal registry with required header (no extra_paths initially).
+        schema_path = (project_root / "01_SYSTEM" / "schemas" / "legal_cases.schema.json").resolve()
+        schema = json.loads(schema_path.read_text(encoding="utf-8"))
+        required_cols = list(schema.get("required") or [])
+        reg_path = (registers_dir / "legal_cases.csv").resolve()
+        reg_path.write_text(",".join(required_cols) + "\n", encoding="utf-8")
+
+        artifacts_dir = (ssot_root / "artifacts").resolve()
+        artifacts_dir.mkdir(parents=True, exist_ok=True)
+        letter = (artifacts_dir / "anschreiben_email.txt").resolve()
+        letter.write_text("Hello authority\n", encoding="utf-8")
+
+        now = datetime.now().replace(microsecond=0).isoformat()
+        row = {
+            "id": case_id,
+            "created_at": now,
+            "updated_at": now,
+            "priority": "P0",
+            "deadline": "2025-12-31",
+            "authority": "Test Authority",
+            "aktenzeichen": "AZ-123",
+            "doc_type": "Widerspruch",
+            "status": "open",
+            "title": "Test Case",
+            "source": "tests",
+            "artifact_path": str(letter.relative_to(ssot_root).as_posix()),
+        }
+
+        with reg_path.open("a", encoding="utf-8", newline="") as f:
+            w = csv.DictWriter(f, fieldnames=required_cols)
+            w.writerow(row)
+
+        # Workspace outbox case dir + response manifest referencing attachment
+        if outbox_case_dir.exists():
+            shutil.rmtree(outbox_case_dir)
+        outbox_case_dir.mkdir(parents=True, exist_ok=True)
+
+        attachment = (outbox_case_dir / "attachment.txt").resolve()
+        attachment.write_text("ATTACH\n", encoding="utf-8")
+
+        response = (outbox_case_dir / "response.json").resolve()
+        response.write_text(json.dumps({"status": "ok", "case_id": case_id}, indent=2) + "\n", encoding="utf-8")
+
+        write_manifest_for_primary(
+            primary_path=response,
+            artifacts=[response, attachment],
+            context={"attachments": [{"path": str(attachment)}]},
+        )
+
+        res = build_case_pack(case_id=case_id, ssot_root=ssot_root, out_dir=out_dir)
+
+        # Folder structure
+        cp = res.casepack_root
+        required_dirs = [
+            cp / "00_INDEX",
+            cp / "01_LETTER",
+            cp / "02_ATTACHMENTS",
+            cp / "03_EVIDENCE",
+            cp / "99_EXPORT",
+        ]
+        for d in required_dirs:
+            if not d.exists():
+                print("ERROR: missing required dir:", d)
+                return 91
+
+        # Key files
+        idx = cp / "00_INDEX" / "CASEPACK_INDEX.md"
+        inv = cp / "00_INDEX" / "FILE_INVENTORY.csv"
+        hashes = cp / "00_INDEX" / "HASHES.sha256"
+        manifest = cp / "00_INDEX" / "casepack.manifest.json"
+        if not idx.exists():
+            print("ERROR: missing CASEPACK_INDEX.md")
+            return 92
+        if not inv.exists():
+            print("ERROR: missing FILE_INVENTORY.csv")
+            return 92
+        if not hashes.exists():
+            print("ERROR: missing HASHES.sha256")
+            return 92
+        if not manifest.exists():
+            print("ERROR: missing casepack.manifest.json")
+            return 92
+        if not res.export_zip.exists():
+            print("ERROR: missing export zip")
+            return 92
+
+        # HASHES should include core payload (letter + evidence + attachment)
+        htxt = hashes.read_text(encoding="utf-8")
+        if "01_LETTER/anschreiben_email.txt" not in htxt:
+            print("ERROR: HASHES missing letter")
+            return 93
+        if "03_EVIDENCE/response.manifest.json" not in htxt:
+            print("ERROR: HASHES missing response manifest")
+            return 93
+        if "02_ATTACHMENTS/A001_attachment.txt" not in htxt:
+            print("ERROR: HASHES missing attachment")
+            return 93
+
+        # ZIP structure (hashes file is intentionally excluded)
+        expected = {
+            f"{case_id}/00_INDEX/CASEPACK_INDEX.md",
+            f"{case_id}/00_INDEX/FILE_INVENTORY.csv",
+            f"{case_id}/00_INDEX/casepack.manifest.json",
+            f"{case_id}/00_INDEX/casepack.manifest.sha256",
+            f"{case_id}/01_LETTER/anschreiben_email.txt",
+            f"{case_id}/02_ATTACHMENTS/A001_attachment.txt",
+            f"{case_id}/03_EVIDENCE/response.manifest.json",
+            f"{case_id}/03_EVIDENCE/response.manifest.sha256",
+        }
+        try:
+            _validate_zip_contains(res.export_zip, expected)
+        except Exception as e:
+            print("ERROR: export ZIP validation failed:", e)
+            return 94
+
+        print("CASE PACK BUILDER: OK")
+        return 0
+    finally:
+        try:
+            if outbox_case_dir.exists():
+                shutil.rmtree(outbox_case_dir)
+        except Exception:
+            pass
+        try:
+            shutil.rmtree(sandbox_root)
+        except Exception:
+            pass
+
+
+def run_product_build_workspace() -> int:
+    """Product export pipeline tests (PRODUCT).
+
+    - Creates a sandbox ssot-root with registers/products.csv and a root-relative source file.
+    - Runs the builder with --pdf and --zip.
+    - Asserts deterministic folder structure, hashes, manifest, listing markdown, PDF, and ZIP exist.
+    """
+
+    project_root = _project_root()
+    sys.path.insert(0, str(project_root))
+
+    try:
+        from src.product_build import build_product_bundle
+    except Exception as e:
+        print("ERROR: could not import product build pipeline:", e)
+        return 100
+
+    sandbox_root = Path(tempfile.mkdtemp())
+    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
+    test_source_rel = f"data/_product_source_test_{stamp}.txt"
+    test_source_abs = (project_root / test_source_rel).resolve()
+
+    try:
+        ssot_root = (sandbox_root / "ssot").resolve()
+        registers_dir = (ssot_root / "registers").resolve()
+        registers_dir.mkdir(parents=True, exist_ok=True)
+
+        out_dir = (sandbox_root / "out").resolve()
+        out_dir.mkdir(parents=True, exist_ok=True)
+
+        # Root-relative source file (as required by product builder path rules)
+        test_source_abs.parent.mkdir(parents=True, exist_ok=True)
+        test_source_abs.write_text("hello product\n", encoding="utf-8")
+
+        products_csv = (registers_dir / "products.csv").resolve()
+        products_csv.write_text(
+            "id,created_at,updated_at,version,price,market,status,title,source,artifact_path,source_paths\n"
+            f"P-001,2025-01-01,2025-01-01,1.0,9.99,DE,ACTIVE,Test Product,SSOT,artifacts/x.txt,{test_source_rel}\n",
+            encoding="utf-8",
+        )
+
+        bundle_root = build_product_bundle(
+            product_id="P-001",
+            ssot_root=ssot_root,
+            out_dir=out_dir,
+            profile="normal",
+            make_pdf=True,
+            make_zip=True,
+        )
+
+        if not bundle_root.exists():
+            print("ERROR: bundle root not created:", bundle_root)
+            return 101
+
+        # Index + manifests
+        if not (bundle_root / "00_INDEX" / "HASHES.sha256").exists():
+            print("ERROR: missing HASHES.sha256")
+            return 102
+        if not (bundle_root / "00_INDEX" / "product.manifest.json").exists():
+            print("ERROR: missing product.manifest.json")
+            return 102
+        if not (bundle_root / "00_INDEX" / "SHOPIFY_LISTING.md").exists():
+            print("ERROR: missing SHOPIFY_LISTING.md")
+            return 102
+        if not (bundle_root / "00_INDEX" / "DIGISTORE24_LISTING.md").exists():
+            print("ERROR: missing DIGISTORE24_LISTING.md")
+            return 102
+
+        # Sources copied
+        sources_dir = bundle_root / "02_SOURCES"
+        if not sources_dir.exists() or not any(p.is_file() for p in sources_dir.rglob("*")):
+            print("ERROR: no sources copied")
+            return 103
+
+        # PDF + ZIP exist
+        pdf_dir = bundle_root / "10_PDF"
+        export_dir = bundle_root / "99_EXPORT"
+        if not any(p.suffix.lower() == ".pdf" for p in pdf_dir.glob("*.pdf")):
+            print("ERROR: missing PDF output")
+            return 104
+        if not any(p.suffix.lower() == ".zip" for p in export_dir.glob("*.zip")):
+            print("ERROR: missing ZIP output")
+            return 104
+
+        print("PRODUCT BUILD: OK")
+        return 0
+    finally:
+        try:
+            if test_source_abs.exists():
+                test_source_abs.unlink()
+        except Exception:
+            pass
+        try:
+            shutil.rmtree(sandbox_root)
+        except Exception:
+            pass
+
+
 def build_parser() -> argparse.ArgumentParser:
     p = argparse.ArgumentParser(prog="tests/run.py", description="Vo3lk3r consolidated smoke + E2E test runner")
     p.add_argument("--mode", choices=["smoke", "e2e", "pdf", "all"], default="all")
@@ -766,11 +2244,35 @@ def main() -> int:
         if rc != 0:
             return rc
         rc = run_ingest_smoke_workspace()
+        if rc != 0:
+            return rc
+        rc = run_ingest_with_connector_config_workspace()
+        if rc != 0:
+            return rc
+        rc = run_daily_autopilot_workspace()
+        if rc != 0:
+            return rc
+        rc = run_compliance_snapshot_workspace()
         if rc != 0:
             return rc
         rc = run_ingest_tagging_spec_v1_workspace()
         if rc != 0:
             return rc
+        rc = run_ingest_attachment_sha256_workspace()
+        if rc != 0:
+            return rc
+        rc = run_ssot_lifecycle_workspace()
+        if rc != 0:
+            return rc
+        rc = run_queue_processor_content_workspace()
+        if rc != 0:
+            return rc
+        rc = run_case_pack_builder_workspace()
+        if rc != 0:
+            return rc
+        rc = run_product_build_workspace()
+        if rc != 0:
+            return rc
 
     if args.mode in ("e2e", "all"):
         rc = run_e2e_workspace(input_path=args.input, out_dir=args.out)
diff --git a/vo3lkr.ps1 b/vo3lkr.ps1
index 835fe45..f052e01 100644
--- a/vo3lkr.ps1
+++ b/vo3lkr.ps1
@@ -11,6 +11,7 @@ param(
   [switch]$SkipDeps,
   [switch]$SkipCompile,
   [switch]$SkipTests,
+  [switch]$Smoke,
   [switch]$SkipAudit,
   [switch]$SkipStatepack,
 
@@ -687,13 +688,13 @@ function New-RepoVenvIfMissing {
 
   $attempts = @()
   if ($IsWindows) {
-    $attempts += ,@('py', @('-3.12', '-m', 'venv', $venvDir))
-    $attempts += ,@('py', @('-3', '-m', 'venv', $venvDir))
-    $attempts += ,@('python', @('-m', 'venv', $venvDir))
+    $attempts += , @('py', @('-3.12', '-m', 'venv', $venvDir))
+    $attempts += , @('py', @('-3', '-m', 'venv', $venvDir))
+    $attempts += , @('python', @('-m', 'venv', $venvDir))
   }
   else {
-    $attempts += ,@('python3', @('-m', 'venv', $venvDir))
-    $attempts += ,@('python', @('-m', 'venv', $venvDir))
+    $attempts += , @('python3', @('-m', 'venv', $venvDir))
+    $attempts += , @('python', @('-m', 'venv', $venvDir))
   }
 
   foreach ($a in $attempts) {
@@ -727,6 +728,7 @@ function Invoke-Verify {
     [switch]$SkipDeps,
     [switch]$SkipCompile,
     [switch]$SkipTests,
+    [switch]$Smoke,
     [switch]$SkipAudit,
     [switch]$SkipStatepack,
     [switch]$CI
@@ -883,6 +885,14 @@ function Invoke-Verify {
     $step4Cmd = "`"$venvPythonResolved`" -u `"$testsRunner`" --mode all --input `"$inputAbs`" --out `"$outDirAbs`""
     Run-Step -Index 4 -Total $total -Name $steps[3].Name -Skip $steps[3].Skip -CommandDisplay $step4Cmd -Action {
       & $venvPythonResolved -u $testsRunner --mode all --input $inputAbs --out $outDirAbs
+
+      if ($Smoke) {
+        $smokeScript = Join-Path $RepoRoot 'tools\smoke_tagging.ps1'
+        if (-not (Test-Path -LiteralPath $smokeScript)) {
+          throw "Smoke script not found: $smokeScript"
+        }
+        & pwsh -NoProfile -ExecutionPolicy Bypass -File $smokeScript
+      }
     }
 
     # Step 5: audit
@@ -989,6 +999,7 @@ switch ($Command) {
     if ($SkipDeps) { $verifyParams.SkipDeps = $true }
     if ($SkipCompile) { $verifyParams.SkipCompile = $true }
     if ($SkipTests) { $verifyParams.SkipTests = $true }
+    if ($Smoke) { $verifyParams.Smoke = $true }
     if ($SkipAudit) { $verifyParams.SkipAudit = $true }
     if ($SkipStatepack) { $verifyParams.SkipStatepack = $true }
     if ($CI) { $verifyParams.CI = $true }
