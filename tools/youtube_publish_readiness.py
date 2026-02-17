from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    try:
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except Exception:
        return []


def _is_live_url(url: str) -> bool:
    text = str(url or "").strip()
    if not text:
        return False
    try:
        parsed = urlparse(text)
    except Exception:
        return False
    host = (parsed.netloc or "").lower()
    if not host:
        return False
    if "example.com" in host or "localhost" in host or host.startswith("127."):
        return False
    return True


def _final_cut_approved(dist_dir: Path) -> bool:
    approval = _load_json(dist_dir / "FINAL_CUT_APPROVAL.json")
    reviewer = str(approval.get("reviewer", "")).strip()
    approved = bool(approval.get("approved", False))
    return approved and bool(reviewer)


def _transcript_gate(manifest: dict) -> dict:
    inputs = manifest.get("inputs", {}) if isinstance(manifest, dict) else {}
    fallbacks = manifest.get("fallbacks_used", {}) if isinstance(manifest, dict) else {}
    requested = str(inputs.get("transcript_provider", "auto")).strip().lower()
    used = str(fallbacks.get("transcript_provider_used", "none")).strip().lower()
    mode = str(fallbacks.get("captions_mode", "fallback_script_timing")).strip().lower()
    if requested == "none":
        return {"ok": False, "state": "disabled", "reason": "transcript_provider_disabled", "requested": requested, "used": used}
    if mode == "fallback_script_timing" or used in {"", "none"}:
        return {"ok": False, "state": "fallback_script_timing", "reason": "transcription_alignment_missing", "requested": requested, "used": used}
    if requested == "auto":
        if used == "whisper":
            return {"ok": True, "state": "ok_whisper", "reason": "", "requested": requested, "used": used}
        if used == "vosk":
            return {"ok": True, "state": "ok_vosk_fallback", "reason": "", "requested": requested, "used": used}
        return {"ok": False, "state": "provider_unknown", "reason": "provider_unknown", "requested": requested, "used": used}
    if requested in {"whisper", "vosk"} and used != requested:
        return {"ok": False, "state": "provider_mismatch", "reason": f"requested_{requested}_used_{used or 'none'}", "requested": requested, "used": used}
    return {"ok": True, "state": f"ok_{used}", "reason": "", "requested": requested, "used": used}


def _check_run(dist_dir: Path, transcript_soft_fail: bool = False) -> dict:
    metadata = _load_json(dist_dir / "metadata.json")
    manifest = _load_json(dist_dir / "run_manifest.json")
    qa_text = (dist_dir / "QA_REPORT.md").read_text(encoding="utf-8") if (dist_dir / "QA_REPORT.md").exists() else ""
    upload_kit = dist_dir / "upload_kit"
    has_links_file = (upload_kit / "links.txt").exists() and (upload_kit / "links.txt").stat().st_size > 0
    conversion_links = metadata.get("conversion_links", []) if isinstance(metadata, dict) else []
    conversion_link_mode = str(metadata.get("conversion_link_mode", "unknown")).strip().lower()
    cta_variants = metadata.get("cta_variants", []) if isinstance(metadata, dict) else []
    link_lines = _read_lines(upload_kit / "links.txt")
    combined_links = [str(x) for x in conversion_links if str(x).strip()] + link_lines
    live_link_count = sum(1 for link in combined_links if _is_live_url(link))
    qa_pass = bool(manifest.get("checks", {}).get("qa_passed", False))
    final_cut_ok = _final_cut_approved(dist_dir)
    transcript_gate = _transcript_gate(manifest)
    transcript_ok = bool(transcript_gate.get("ok", False))
    transcript_soft_failed = False
    if (not transcript_ok) and transcript_soft_fail:
        transcript_ok = True
        transcript_soft_failed = True
    gate_checks = {
        "qa_passed": qa_pass and "Status: **PASS**" in qa_text,
        "has_conversion_links": bool(conversion_links) or has_links_file,
        "has_live_conversion_links": conversion_link_mode == "live" and live_link_count > 0,
        "has_cta_variants": isinstance(cta_variants, list) and len(cta_variants) >= 2,
        "has_upload_kit": upload_kit.exists(),
        "has_chapters": (upload_kit / "chapters.txt").exists(),
        "final_cut_approved": final_cut_ok,
        "transcript_provider_ok": transcript_ok,
        "transcript_soft_failed": transcript_soft_failed,
    }
    publish_ready = (
        gate_checks["qa_passed"]
        and gate_checks["has_conversion_links"]
        and gate_checks["has_cta_variants"]
        and gate_checks["has_upload_kit"]
        and gate_checks["has_chapters"]
        and gate_checks["final_cut_approved"]
        and gate_checks["transcript_provider_ok"]
    )
    monetization_live_ready = publish_ready and gate_checks["has_live_conversion_links"]
    return {
        "run_id": dist_dir.name,
        "publish_ready": publish_ready,
        "monetization_live_ready": monetization_live_ready,
        "conversion_link_mode": conversion_link_mode,
        "live_link_count": live_link_count,
        "transcript_provider_state": str(transcript_gate.get("state", "unknown")),
        "transcript_provider_reason": str(transcript_gate.get("reason", "")),
        "transcript_provider_requested": str(transcript_gate.get("requested", "auto")),
        "transcript_provider_used": str(transcript_gate.get("used", "none")),
        "transcript_soft_fail_enabled": bool(transcript_soft_fail),
        "checks": gate_checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate publish readiness for recent YouTube runs.")
    parser.add_argument("--window", type=int, default=20)
    parser.add_argument(
        "--include-quarantine-resolved",
        action="store_true",
        help="Include dist/_quarantine_resolved runs in readiness window.",
    )
    parser.add_argument("--transcript-soft-fail", action="store_true", help="Allow publish readiness despite transcript fallback timing.")
    parser.add_argument("--json-out", default="output/autopilot/publish_readiness.json")
    parser.add_argument("--md-out", default="output/autopilot/publish_readiness.md")
    args = parser.parse_args()

    root = _repo_root()
    dist_root = root / "dist"
    run_dirs: list[Path] = []
    if dist_root.exists():
        run_dirs.extend([p for p in dist_root.iterdir() if p.is_dir() and not p.name.startswith("_")])
        if args.include_quarantine_resolved:
            resolved_root = dist_root / "_quarantine_resolved"
            if resolved_root.exists():
                run_dirs.extend([p for p in resolved_root.iterdir() if p.is_dir()])
    run_dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    checks = [_check_run(p, transcript_soft_fail=args.transcript_soft_fail) for p in run_dirs[: max(1, args.window)]]
    ready = [c for c in checks if c["publish_ready"]]
    live_ready = [c for c in checks if c.get("monetization_live_ready")]
    payload = {
        "runs_checked": len(checks),
        "publish_ready_runs": len(ready),
        "publish_ready_rate": round((len(ready) / len(checks)) if checks else 0.0, 3),
        "live_ready_runs": len(live_ready),
        "live_ready_rate": round((len(live_ready) / len(checks)) if checks else 0.0, 3),
        "top_ready_runs": [c["run_id"] for c in ready[:5]],
        "top_live_ready_runs": [c["run_id"] for c in live_ready[:5]],
        "details": checks[:20],
    }

    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Publish Readiness",
        "",
        f"- runs_checked: {payload['runs_checked']}",
        f"- publish_ready_runs: {payload['publish_ready_runs']}",
        f"- publish_ready_rate: {payload['publish_ready_rate']}",
        f"- live_ready_runs: {payload['live_ready_runs']}",
        f"- live_ready_rate: {payload['live_ready_rate']}",
        f"- top_ready_runs: {', '.join(payload['top_ready_runs'])}",
        f"- top_live_ready_runs: {', '.join(payload['top_live_ready_runs'])}",
        "",
        "## Details",
    ]
    for d in payload["details"]:
        state = "READY" if d["publish_ready"] else "BLOCKED"
        live_state = "LIVE_READY" if d.get("monetization_live_ready") else "NOT_LIVE_READY"
        lines.append(f"- {d['run_id']}: {state}/{live_state} ({d['checks']})")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
