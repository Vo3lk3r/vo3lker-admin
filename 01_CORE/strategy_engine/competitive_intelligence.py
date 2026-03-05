from __future__ import annotations

from typing import Dict, List


class CompetitiveIntelligence:
    def analyze(self, competitor_signals: List[Dict[str, object]]) -> Dict[str, object]:
        threats = []
        openings = []
        for sig in competitor_signals:
            pressure = float(sig.get("pressure", 0.0))
            weakness = float(sig.get("weakness", 0.0))
            name = str(sig.get("name", "unknown"))
            if pressure > 0.6:
                threats.append({"competitor": name, "pressure": pressure})
            if weakness > 0.5:
                openings.append({"competitor": name, "weakness": weakness})
        return {
            "threats": threats,
            "openings": openings,
        }
