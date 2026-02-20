from __future__ import annotations

from pathlib import Path

from vo3lkr_local_system.src.jobs.content_factory import run_job_once


def _write_yaml(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_content_factory_creates_publish_package_and_manual_gate(tmp_path: Path) -> None:
    base = tmp_path / "vo3lkr_local_system"
    inbox = base / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "post1.txt").write_text("YouTube publish: neue Folge\nHook\nNutzen\nCTA", encoding="utf-8")
    (inbox / "post2.txt").write_text("Interne Notiz ohne Risiko", encoding="utf-8")

    _write_yaml(
        base / "config/paths.yml",
        f"""version: 1
paths:
  inbox: "{(base / 'inbox').as_posix()}"
  out_root: "{(base / 'out').as_posix()}"
  manual_review: "{(base / 'out/_MANUAL_REVIEW').as_posix()}"
  publish_ready: "{(base / 'out/_PUBLISH_READY').as_posix()}"
  archive: "{(base / 'out/_ARCHIVE').as_posix()}"
  logs: "{(base / 'logs').as_posix()}"
""",
    )
    _write_yaml(
        base / "config/router_rules.yml",
        """version: 1
risk_triggers:
  public: ["youtube", "publish"]
  legal: []
  money: []
""",
    )
    _write_yaml(
        base / "config/publish_policy.yml",
        """version: 1
blocklisted_paths: []
blocklisted_extensions: []
""",
    )

    out = run_job_once(base)
    assert out["packaged"] == 2
    assert out["manual_gate"] == 1
    pkg_root = base / "out/_PUBLISH_READY"
    pkgs = list(pkg_root.glob("pkg-*/GATE.json"))
    assert len(pkgs) == 2
    manual = list((base / "out/_MANUAL_REVIEW").glob("*/APPROVE.txt"))
    assert len(manual) == 1

    out2 = run_job_once(base)
    assert out2["packaged"] == 0
    assert out2["skipped_cached"] == 2
