import os
import re
from pathlib import Path
from typing import Any

from src.logging_config import get_logger

logger = get_logger(__name__)


class BlindspotScanner:
    """
    Analysiert das Repository auf 'Blindspots' (ungetesteter Code, fehlende Dokumentation,
    komplexe Logik ohne Coverage).
    """

    def __init__(self, root_dir: str | None = None):
        self.root_dir = Path(root_dir or os.getcwd())
        self.src_dir = self.root_dir / "src"
        self.tests_dir = self.root_dir / "tests"

    def scan(self) -> dict[str, Any]:
        """
        Führt einen vollständigen Scan durch.
        """
        logger.info("Starte Blindspot-Scan...")

        untested_files = self._find_untested_files()
        complexity_hotspots = self._analyze_complexity(untested_files)

        results = {
            "untested_files": untested_files,
            "complexity_hotspots": complexity_hotspots,
            "total_blindspots": len(untested_files),
            "critical_areas": [f for f, score in complexity_hotspots.items() if score > 50],
        }

        logger.info(f"Scan abgeschlossen. {len(untested_files)} Blindspots gefunden.")
        return results

    def _find_untested_files(self) -> list[str]:
        """
        Identifiziert Python-Dateien in src/, für die keine entsprechenden Tests in tests/ existieren.
        Verbesserte Suche: Scannt auch Dateiinhalte nach Referenzen.
        """
        src_files = list(self.src_dir.rglob("*.py"))
        test_files = list(self.tests_dir.rglob("*.py")) + list(self.tests_dir.rglob("*.ps1"))

        # Cache Test-Inhalte für schnellere Suche
        test_contents: dict[str, str] = {}
        for tf in test_files:
            try:
                test_contents[str(tf)] = tf.read_text(encoding="utf-8")
            except Exception:
                continue

        untested = []
        for src_file in src_files:
            if src_file.name == "__init__.py" or "egg-info" in str(src_file):
                continue

            module_name = src_file.stem
            module_rel = src_file.relative_to(self.src_dir).with_suffix("")
            module_dotted = ".".join(module_rel.parts)
            found = False

            # 1. Suche nach Dateiname in Test-Dateinamen (z.B. test_module.py oder simulate_module.py)
            for tf_path in test_contents:
                tf_name = Path(tf_path).name
                name_pattern = re.compile(rf"(^|[_\-.]){re.escape(module_name)}([_\-.]|$)", re.IGNORECASE)
                if name_pattern.search(tf_name):
                    found = True
                    break

            if found:
                continue

            # 2. Suche nach Modul-Import oder Erwähnung in Test-Inhalten
            import_pattern = re.compile(
                rf"\b(from|import)\b[^\n#]*(\b{re.escape(module_dotted)}\b|\b{re.escape(module_name)}\b)",
                re.IGNORECASE,
            )
            for content in test_contents.values():
                if import_pattern.search(content):
                    found = True
                    break

            if not found:
                rel_path = src_file.relative_to(self.root_dir)
                untested.append(str(rel_path).replace("\\", "/"))

        return untested

    def _analyze_complexity(self, files: list[str]) -> dict[str, float]:
        """
        Bewertet die 'Wichtigkeit' eines Blindspots basierend auf Dateigröße
        und Anzahl der Funktionen/Klassen.
        """
        hotspots = {}
        for file_path in files:
            full_path = self.root_dir / file_path
            if not full_path.exists():
                continue

            try:
                content = full_path.read_text(encoding="utf-8")

                # Einfache Heuristik für Komplexität
                num_lines = len(content.splitlines())
                num_defs = len(re.findall(r"^\s*(def|class)\s+", content, re.MULTILINE))

                # Score Berechnung (einfach gehalten)
                score = (num_lines * 0.1) + (num_defs * 2.0)
                hotspots[file_path] = round(score, 2)
            except Exception as e:
                logger.error(f"Fehler bei Analyse von {file_path}: {e}")

        # Sortiere nach Score absteigend
        return dict(sorted(hotspots.items(), key=lambda item: item[1], reverse=True))


if __name__ == "__main__":
    scanner = BlindspotScanner()
    report = scanner.scan()
    print(f"Gefundene Blindspots: {report['total_blindspots']}")
    for area in report["critical_areas"]:
        print(f"KRITISCH: {area} (Score: {report['complexity_hotspots'][area]})")
