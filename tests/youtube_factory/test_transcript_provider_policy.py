from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import youtube_factory.pipeline.batch_run as batch_run
from tools.youtube_quarantine_recovery import _run_recovery


def test_batch_run_forwards_transcript_provider(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path
    (root / "input").mkdir(parents=True, exist_ok=True)
    (root / "input" / "topics.txt").write_text("Test Topic\n", encoding="utf-8")
    (root / "youtube_factory" / "runs").mkdir(parents=True, exist_ok=True)

    captured: dict[str, list[str]] = {}

    def fake_run(cmd, cwd=None, capture_output=None, text=None):
        captured["cmd"] = cmd
        return SimpleNamespace(returncode=0, stdout="run_id=abc\ndist=x\nqa=PASS\n", stderr="")

    monkeypatch.setattr(batch_run, "_repo_root", lambda: root)
    monkeypatch.setattr(batch_run.subprocess, "run", fake_run)
    monkeypatch.setattr(
        batch_run.sys,
        "argv",
        [
            "batch_run.py",
            "--topics",
            "input/topics.txt",
            "--limit",
            "1",
            "--transcript-provider",
            "whisper",
        ],
    )
    rc = batch_run.main()
    assert rc == 0
    assert "--transcript-provider" in captured["cmd"]
    idx = captured["cmd"].index("--transcript-provider")
    assert captured["cmd"][idx + 1] == "whisper"


def test_quarantine_recovery_passes_transcript_provider(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path
    py = root / ".venv" / "Scripts" / "python.exe"
    py.parent.mkdir(parents=True, exist_ok=True)
    py.write_text("", encoding="utf-8")

    dist_dir = root / "dist" / "20260214_000002"
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "run_manifest.json").write_text('{"checks":{"qa_passed": true}}', encoding="utf-8")

    captured: dict[str, list[str]] = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return SimpleNamespace(returncode=0, stdout="run_id=20260214_000002\n", stderr="")

    monkeypatch.setattr("tools.youtube_quarantine_recovery.subprocess.run", fake_run)
    ok, run_id, reason = _run_recovery(root, "Thema", "tech_authority", timeout_sec=120, transcript_provider="vosk")
    assert ok is True
    assert run_id == "20260214_000002"
    assert reason == ""
    assert "--transcript-provider" in captured["cmd"]
    idx = captured["cmd"].index("--transcript-provider")
    assert captured["cmd"][idx + 1] == "vosk"
