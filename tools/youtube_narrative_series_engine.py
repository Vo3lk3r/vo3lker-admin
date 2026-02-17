from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HOOK_TERMS = ("warum", "fakt", "unglaublich", "wahrheit", "frage", "?")
SETUP_TERMS = ("problem", "kontext", "ausgangslage", "heute", "frueher", "früher")
PAYOFF_TERMS = ("loesung", "lösung", "ergebnis", "schritt", "system", "so geht")
CTA_TERMS = ("kommentar", "link", "abonniere", "abonnier", "cta", "nächster schritt", "naechster schritt")


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_manifests(dist_root: Path, window: int) -> list[dict]:
    pairs: list[tuple[float, Path]] = []
    for p in dist_root.glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    for p in (dist_root / "_quarantine").glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    pairs.sort(key=lambda x: x[0], reverse=True)
    out: list[dict] = []
    for _, p in pairs[: max(1, window)]:
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
            m["_manifest_path"] = str(p)
            out.append(m)
        except Exception:
            continue
    return out


def _analyze_script(script_text: str) -> dict[str, object]:
    lines = [ln.strip() for ln in script_text.splitlines() if ln.strip()]
    if not lines:
        return {"narrative_ok": False, "hook_ok": False, "setup_ok": False, "payoff_ok": False, "cta_ok": False}
    first = lines[0].lower()
    last_chunk = " ".join(lines[-3:]).lower()
    whole = " ".join(lines).lower()
    hook_ok = any(t in first for t in HOOK_TERMS) and 12 <= len(lines[0]) <= 140
    setup_ok = any(t in whole for t in SETUP_TERMS)
    payoff_ok = any(t in whole for t in PAYOFF_TERMS)
    cta_ok = any(t in last_chunk for t in CTA_TERMS)
    sentence_count = len([s for s in re.split(r"[.!?]\s+", whole) if s.strip()])
    arc_density_ok = sentence_count >= 5
    narrative_ok = hook_ok and setup_ok and payoff_ok and cta_ok and arc_density_ok
    return {
        "narrative_ok": narrative_ok,
        "hook_ok": hook_ok,
        "setup_ok": setup_ok,
        "payoff_ok": payoff_ok,
        "cta_ok": cta_ok,
        "arc_density_ok": arc_density_ok,
        "sentence_count": sentence_count,
    }


def _build(manifests: list[dict]) -> dict:
    rows: list[dict] = []
    for m in manifests:
        mp = Path(str(m.get("_manifest_path", "")))
        run_id = str(m.get("run_id", mp.parent.name))
        script_path = mp.parent / "script.txt"
        script_text = script_path.read_text(encoding="utf-8", errors="ignore") if script_path.exists() else ""
        row = _analyze_script(script_text)
        row["run_id"] = run_id
        row["style"] = str(m.get("inputs", {}).get("style", "unknown"))
        rows.append(row)

    total = len(rows)
    ok = sum(1 for r in rows if bool(r.get("narrative_ok", False)))
    readiness = round((ok / max(1, total)) * 100.0, 1)
    decision = "scale" if readiness >= 80 else "optimize"
    actions = [
        "enforce_hook_setup_payoff_cta_template",
        "add_episode_arc_with_cliffhanger",
        "retest_narrative_after_next_batch",
    ]
    if readiness < 80:
        actions.insert(0, "block_scale_until_narrative_readiness_80")

    return {
        "runs_analyzed": total,
        "narrative_readiness": readiness,
        "decision": decision,
        "ok_runs": ok,
        "failed_runs": total - ok,
        "actions": actions,
        "details": rows[:20],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# YouTube Narrative Series Engine",
        "",
        f"- runs_analyzed: {payload.get('runs_analyzed', 0)}",
        f"- narrative_readiness: {payload.get('narrative_readiness', 0)}",
        f"- decision: {payload.get('decision', 'unknown')}",
        f"- ok_runs: {payload.get('ok_runs', 0)}",
        f"- failed_runs: {payload.get('failed_runs', 0)}",
        "",
        "## Actions",
    ]
    for a in payload.get("actions", []):
        lines.append(f"- {a}")
    lines.extend(["", "## Details"])
    for d in payload.get("details", []):
        lines.append(
            f"- {d['run_id']} [{d['style']}]: narrative_ok={d['narrative_ok']}, hook={d['hook_ok']}, setup={d['setup_ok']}, payoff={d['payoff_ok']}, cta={d['cta_ok']}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Assess narrative quality for episodic faceless videos.")
    parser.add_argument("--window", type=int, default=30)
    parser.add_argument("--json-out", default="output/autopilot/narrative_series.json")
    parser.add_argument("--md-out", default="output/autopilot/narrative_series.md")
    args = parser.parse_args()

    root = _repo_root()
    payload = _build(_collect_manifests(root / "dist", args.window))
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
