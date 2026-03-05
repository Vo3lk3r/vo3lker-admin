from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from topic_slugger import slugify_topic

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "orchestrator" / "orchestrator_config.json"
VARIANTS_FILE = ROOT / "01_CORE" / "orchestrator" / "variants.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "topic_orchestrator.log"
TOPIC_RUNS_ROOT = ROOT / "04_OUTPUT" / "topic_runs"
CONTENT_FACTORY_RUNS_ROOT = ROOT / "04_OUTPUT" / "content_factory_runs"
PIPELINE_RUNS_ROOT = ROOT / "04_OUTPUT" / "pipeline_runs"

VO3LKR_PS = ROOT / "05_SCRIPTS" / "vo3lkr.ps1"
FACTORY_PS = ROOT / "05_SCRIPTS" / "vo3lkr_content_factory.ps1"
PIPELINE_PS = ROOT / "05_SCRIPTS" / "vo3lkr_pipeline_run.ps1"

RUN_ID = os.environ.get("VO3LKR_TOPIC_RUN_ID", "").strip()
CURRENT_RUN_ID = RUN_ID if RUN_ID else f"TVAR-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _now().isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _iso_now(), "event": event, "run_id": CURRENT_RUN_ID, "payload": payload}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _preflight() -> None:
    cwd = Path.cwd().resolve(strict=False)
    if str(cwd).lower() != str(ROOT).lower():
        raise PermissionError(f"Current directory must be {ROOT}")
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"Missing config: {CONFIG_FILE}")
    if not VARIANTS_FILE.exists():
        raise FileNotFoundError(f"Missing variants: {VARIANTS_FILE}")
    if not VO3LKR_PS.exists() and not FACTORY_PS.exists():
        raise FileNotFoundError("Missing both vo3lkr.ps1 and vo3lkr_content_factory.ps1")
    TOPIC_RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    if not _within(TOPIC_RUNS_ROOT, ROOT):
        raise PermissionError("Invalid topic runs root")


def _topic_folder(topic: str) -> Path:
    stamp = _now().strftime("%Y%m%d-%H%M")
    base = TOPIC_RUNS_ROOT / f"TOPIC-{stamp}_{slugify_topic(topic)}"
    if not base.exists():
        return base
    idx = 2
    while True:
        candidate = TOPIC_RUNS_ROOT / f"TOPIC-{stamp}_{slugify_topic(topic)}-{idx}"
        if not candidate.exists():
            return candidate
        idx += 1


def _latest_dir(root: Path, prefix: str, since_ts: float) -> str:
    if not root.exists() or not root.is_dir():
        return ""
    rows = [p for p in root.iterdir() if p.is_dir() and p.name.startswith(prefix)]
    if not rows:
        return ""
    rows.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for row in rows:
        if row.stat().st_mtime >= since_ts - 2:
            return str(row.resolve(strict=False))
    return str(rows[0].resolve(strict=False))


def _run_command(cmd: list[str]) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "command": " ".join(cmd),
        "stdout": (proc.stdout or "")[-8000:],
        "stderr": (proc.stderr or "")[-3000:],
    }


def _extract_output_folder(stdout: str) -> str:
    text = stdout or ""
    marker = "OUTPUT_FOLDER:"
    idx = text.rfind(marker)
    if idx >= 0:
        line = text[idx + len(marker):].splitlines()[0].strip()
        if line:
            cleaned = line.strip().strip('",')
            cleaned = cleaned.replace("\\\\", "\\").replace("\\n", "").strip()
            p = Path(cleaned).resolve(strict=False)
            if _within(p, ROOT):
                return str(p)
    json_match = re.search(r'"run_dir"\s*:\s*"([^"]+)"', text)
    if json_match:
        cleaned = json_match.group(1).replace("\\\\", "\\").strip()
        p = Path(cleaned).resolve(strict=False)
        if _within(p, ROOT):
            return str(p)
    alt_match = re.search(r"([A-Za-z]:\\\\Users\\\\[^\\n\\r\"']*content_factory_runs\\\\CF-[A-Za-z0-9._-]+)", text)
    if alt_match:
        cleaned = alt_match.group(1).replace("\\\\", "\\").strip()
        p = Path(cleaned).resolve(strict=False)
        if _within(p, ROOT):
            return str(p)
    return ""


def _load_topics() -> list[str]:
    config = _read_json(CONFIG_FILE, {})
    rows = config.get("topics", []) if isinstance(config, dict) else []
    if not isinstance(rows, list):
        return []
    return [str(row).strip() for row in rows if str(row).strip()]


def _load_variants() -> list[dict[str, str]]:
    data = _read_json(VARIANTS_FILE, {})
    rows = data.get("variants", []) if isinstance(data, dict) else []
    variants: list[dict[str, str]] = []
    if not isinstance(rows, list):
        return variants
    for row in rows:
        if not isinstance(row, dict):
            continue
        vid = str(row.get("id", "")).strip().upper()
        if vid not in {"A", "B", "C"}:
            continue
        variants.append(
            {
                "id": vid,
                "hook_style": str(row.get("hook_style", "")).strip(),
                "title_style": str(row.get("title_style", "")).strip(),
            }
        )
    return variants


def _factory_cmd(topic: str) -> list[str]:
    if VO3LKR_PS.exists():
        return [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(VO3LKR_PS),
            "factory",
            "run",
            topic,
        ]
    return [
        "pwsh",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(FACTORY_PS),
        "-Topic",
        topic,
        "-Episodes",
        "3",
        "-Mode",
        "full",
    ]


def _pipeline_cmd() -> list[str]:
    if VO3LKR_PS.exists():
        return [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(VO3LKR_PS),
            "pipeline",
            "run",
        ]
    return [
        "pwsh",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(PIPELINE_PS),
    ]


def run_variants() -> dict[str, Any]:
    _preflight()
    topics = _load_topics()
    variants = _load_variants()
    if not topics:
        raise ValueError("No topics in orchestrator_config.json")
    if not variants:
        raise ValueError("No valid variants in variants.json")

    _append_log("variant_run_started", {"topics": len(topics), "variants": len(variants)})
    results: list[dict[str, Any]] = []

    for topic in topics:
        topic_dir = _topic_folder(topic).resolve(strict=False)
        if not _within(topic_dir, TOPIC_RUNS_ROOT):
            raise PermissionError("Refusing to write outside 04_OUTPUT\\topic_runs")
        topic_dir.mkdir(parents=True, exist_ok=False)

        for variant in variants:
            variant_id = variant["id"]
            variant_dir = (topic_dir / f"VARIANT-{variant_id}").resolve(strict=False)
            if not _within(variant_dir, topic_dir):
                raise PermissionError("Refusing invalid variant path")
            variant_dir.mkdir(parents=True, exist_ok=False)

            variant_topic = (
                f"{topic} | VARIANT {variant_id} | "
                f"HOOK_STYLE={variant['hook_style']} | TITLE_STYLE={variant['title_style']}"
            )
            meta = {
                "run_id": CURRENT_RUN_ID,
                "topic": topic,
                "variant": variant,
                "variant_topic": variant_topic,
                "started_at": _iso_now(),
            }
            _write_json(variant_dir / "variant_meta.json", meta)
            _append_log("variant_started", {"topic": topic, "variant_id": variant_id, "variant_dir": str(variant_dir)})

            start_ts = _now().timestamp()
            factory = _run_command(_factory_cmd(variant_topic))
            pipeline = _run_command(_pipeline_cmd()) if PIPELINE_PS.exists() or VO3LKR_PS.exists() else {
                "ok": False,
                "exit_code": 127,
                "command": "",
                "stdout": "",
                "stderr": "pipeline_script_missing",
            }

            discovered = {
                "content_factory_run": _extract_output_folder(factory.get("stdout", "")) or _latest_dir(CONTENT_FACTORY_RUNS_ROOT, "CF-", start_ts),
                "pipeline_run": _latest_dir(PIPELINE_RUNS_ROOT, "RUN-", start_ts),
            }

            manifest = {
                "run_id": CURRENT_RUN_ID,
                "topic": topic,
                "variant": variant,
                "started_at": meta["started_at"],
                "finished_at": _iso_now(),
                "commands": {
                    "factory": factory,
                    "pipeline": pipeline,
                },
                "discovered_outputs": discovered,
                "ok": bool(factory.get("ok", False)),
            }
            _write_json(variant_dir / "manifest.json", manifest)
            _append_log(
                "variant_finished",
                {
                    "topic": topic,
                    "variant_id": variant_id,
                    "ok": manifest["ok"],
                    "variant_dir": str(variant_dir),
                },
            )
            results.append(
                {
                    "topic": topic,
                    "variant_id": variant_id,
                    "variant_dir": str(variant_dir),
                    "ok": manifest["ok"],
                }
            )

    final = {
        "ok": all(bool(row.get("ok", False)) for row in results),
        "run_id": CURRENT_RUN_ID,
        "topics_total": len(topics),
        "variants_total": len(variants),
        "results_total": len(results),
        "results": results,
    }
    _append_log("variant_run_complete", final)
    return final


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R topic variant runner (A/B/C)")
    _ = parser.parse_args()
    try:
        result = run_variants()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        payload = {"ok": False, "run_id": CURRENT_RUN_ID, "error": str(exc)}
        _append_log("variant_run_failed", payload)
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
