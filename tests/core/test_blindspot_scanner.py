from __future__ import annotations

from pathlib import Path

from src.utils.blindspot_scanner import BlindspotScanner


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_find_untested_files_uses_filename_and_import_matching(tmp_path: Path):
    _write(tmp_path / "src" / "utils" / "alpha.py", "def x():\n    return 1\n")
    _write(tmp_path / "src" / "core" / "beta.py", "class A:\n    pass\n")
    _write(tmp_path / "tests" / "test_alpha.py", "def test_alpha():\n    assert True\n")
    _write(tmp_path / "tests" / "test_beta_import.py", "from src.core.beta import A\n")

    scanner = BlindspotScanner(root_dir=str(tmp_path))
    untested = scanner._find_untested_files()
    assert "src/utils/alpha.py" not in untested
    assert "src/core/beta.py" not in untested


def test_find_untested_files_avoids_substring_false_positive(tmp_path: Path):
    _write(tmp_path / "src" / "utils" / "log.py", "def run():\n    return 1\n")
    _write(tmp_path / "tests" / "test_logging_only.py", "import logging\n")

    scanner = BlindspotScanner(root_dir=str(tmp_path))
    untested = scanner._find_untested_files()
    assert "src/utils/log.py" in untested


def test_analyze_complexity_scores_and_sorting(tmp_path: Path):
    _write(tmp_path / "src" / "a.py", "def a():\n    pass\n")
    _write(tmp_path / "src" / "b.py", "class B:\n    pass\n\ndef c():\n    pass\n")
    scanner = BlindspotScanner(root_dir=str(tmp_path))

    scores = scanner._analyze_complexity(["src/a.py", "src/b.py", "src/missing.py"])
    keys = list(scores.keys())
    assert keys[0] == "src/b.py"
    assert "src/missing.py" not in scores
    assert scores["src/b.py"] > scores["src/a.py"]


def test_scan_returns_expected_shape(tmp_path: Path):
    _write(tmp_path / "src" / "heavy.py", "\n".join(["def x():\n    pass"] * 30))
    _write(tmp_path / "tests" / "test_other.py", "def test_ok():\n    assert True\n")

    scanner = BlindspotScanner(root_dir=str(tmp_path))
    result = scanner.scan()
    assert set(result.keys()) == {"untested_files", "complexity_hotspots", "total_blindspots", "critical_areas"}
    assert result["total_blindspots"] == len(result["untested_files"])
