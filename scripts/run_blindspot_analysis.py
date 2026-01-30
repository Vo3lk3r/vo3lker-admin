import json
import os
import sys

# Füge Projekt-Root zum Pfad hinzu
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(root_dir)

from src.utils.blindspot_scanner import BlindspotScanner


def run_analysis():
    scanner = BlindspotScanner(root_dir=root_dir)
    results = scanner.scan()

    print("\n" + "=" * 60)
    print("SYSTEM BLINDSPOT ANALYSIS RESULTS")
    print("=" * 60)

    print(f"\nTotal Blindspots (Untested Files): {results['total_blindspots']}")

    print("\nTop 10 Complexity Hotspots (Untested):")
    sorted_hotspots = sorted(results["complexity_hotspots"].items(), key=lambda x: x[1], reverse=True)
    for file, score in sorted_hotspots[:10]:
        status = "CRITICAL" if score > 50 else "WARNUNG"
        print(f"- [{status}] {file} (Score: {score})")

    print("\nCritical Untested Files (Needs Action):")
    for area in results["critical_areas"]:
        print(f"- {area}")

    # Speichere Ergebnisse für späteren Report
    with open(os.path.join(root_dir, "logs", "blindspot_report.json"), "w") as f:
        json.dump(results, f, indent=4)


if __name__ == "__main__":
    run_analysis()
