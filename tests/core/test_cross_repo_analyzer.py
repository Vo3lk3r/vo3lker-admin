from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.utils import cross_repo_analyzer as cra


def _make_analyzer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = tmp_path / "mainrepo"
    root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(cra, "get_settings", lambda: SimpleNamespace(repo_root=root))
    return cra.CrossRepoAnalyzer(), root


def test_normalize_dependency_name():
    assert cra.CrossRepoAnalyzer._normalize_dependency_name("vo3lkr-core>=1.2.0") == "vo3lkr-core"
    assert cra.CrossRepoAnalyzer._normalize_dependency_name("'vo3lkr-core'") == "vo3lkr-core"
    assert cra.CrossRepoAnalyzer._normalize_dependency_name("git+https://x#egg=vo3lkr-core") == "vo3lkr-core"
    assert cra.CrossRepoAnalyzer._normalize_dependency_name("  ") == ""


def test_discover_neighbors_and_analyze_graph(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    analyzer, root = _make_analyzer(tmp_path, monkeypatch)
    dep_repo = root.parent / "dep_repo"
    dep_repo.mkdir()
    (dep_repo / ".git").mkdir()
    (root / "requirements.txt").write_text("dep_repo>=0.1\n", encoding="utf-8")
    (dep_repo / "requirements.txt").write_text(f"{root.name}==1.0\n", encoding="utf-8")

    analyzer.neighbor_repos = []
    analyzer._discover_neighbors()
    graph = analyzer.analyze_dependency_graph()
    assert graph["root"] == root.name
    assert "dep_repo" in graph["dependencies"]
    assert "dep_repo" in graph["dependents"]


def test_get_repo_dependencies_dedupes_and_ignores_comments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    analyzer, root = _make_analyzer(tmp_path, monkeypatch)
    (root / "requirements.txt").write_text(
        "# comment\nrequests>=2.0\nrequests==2.1\nlocal_pkg ; python_version >= '3.11'\n",
        encoding="utf-8",
    )
    deps = analyzer._get_repo_dependencies(root)
    assert deps == ["requests", "local_pkg"]


def test_predict_impact_uses_dependents(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    analyzer, _ = _make_analyzer(tmp_path, monkeypatch)
    monkeypatch.setattr(
        analyzer,
        "analyze_dependency_graph",
        lambda: {"root": "mainrepo", "dependencies": [], "dependents": ["repo_a", "repo_b"]},
    )
    out = analyzer.predict_impact(["src/x.py"])
    assert out["modified_files"] == ["src/x.py"]
    assert out["potentially_impacted_repos"] == ["repo_a", "repo_b"]


def test_discover_neighbors_handles_iterdir_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    analyzer, root = _make_analyzer(tmp_path, monkeypatch)

    class _BrokenPath(type(root)):
        def iterdir(self):  # type: ignore[override]
            raise OSError("denied")

    analyzer.repo_root = _BrokenPath(root)
    analyzer.neighbor_repos = []
    analyzer._discover_neighbors()
    assert analyzer.neighbor_repos == []
