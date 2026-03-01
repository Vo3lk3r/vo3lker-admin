# Vo3lk3r Context Recovery – Runbook (DE)
Stand: 2026-02-25

## Zweck
Diese Anleitung stellt **Kontext wieder her**, wenn ein Agent/Modell:
- „vergisst“, wo es war
- falsche Annahmen trifft
- im Loop hängt
- nach Crash/Neustart weiterarbeiten soll
- zu viel/zu wenig Kontext hat

**Ziel:** In < 10 Minuten ein sauberes **Recovery Packet** erzeugen, das jeder Agent sicher weiterverwenden kann.

---

## Trigger (wann anwenden?)
- Ergebnis wirkt „aus dem Nichts“ (falsches Projekt, falscher Ordner, falsches Datum/Zeiten)
- Agent fragt Dinge, die schon klar waren
- Tools laufen, aber Inputs fehlen (Pfad/Schema/Token)
- Git/Repo-Zustand unklar (dirty tree, nicht gepullt, Konflikte)
- Nach Pause/Wechsel Laptop↔Handy

---

## 1-Minuten Quick Recovery (Minimal)
1. **STOP / Freeze**
   - Autopilot aus: `AUTOPILOT_OFF`
2. **3 Fakten notieren**
   - Was war das Ziel?
   - Was war der letzte sichere Schritt?
   - Was ist der nächste Schritt?
3. **Evidence sammeln (nur 3 Dinge)**
   - `git status`
   - letzter Log/SUMMARY (neueste Datei)
   - betroffene Datei/Pfad
4. **Recovery Packet füllen** (Template unten) und weiterarbeiten.

---

## 10-Minuten Standard Recovery (empfohlen)
### A) Zustand einfrieren
- Autopilot/Batch-Jobs pausieren
- Keine weiteren Writes, bis Context sauber ist

### B) Evidence einsammeln (checklist)
- Repo: Branch + `git status`
- Letzte Commits: `git log -5 --oneline`
- Letzter Report/SUMMARY: neueste Datei in `logs/` oder `reports/`
- Betroffene Pfade: Datei/Ordnerliste (max. 10 Einträge)
- Umgebungsstatus: welche `.env`-Variante aktiv? (nur **Namen**, keine Secrets)

### C) Recovery Packet bauen
- **Goal** (1 Satz)
- **Last Known Good** (was war definitiv korrekt?)
- **Current Symptom** (was ist falsch?)
- **Constraints** (darf nicht: Secrets/Upload/Deletes)
- **Open Questions** (max. 5)
- **Next Actions** (max. 7)

### D) Rehydrate (gezielt Kontext laden)
- Nur relevante Dateien laden (nicht den ganzen Verlauf)
- Wenn lang: **komprimieren**
  - 10 Bullet Points
  - 1 Tabelle „Fakt / Quelle / Stand“
- Widersprüche markieren und auflösen

### E) Resume (mit Gate)
- 1 kleiner Schritt, dann Check
- Danach erst wieder Autopilot an

---

## Recovery Packet Template (RECOVERY_PACKET.md)
Siehe Datei im Pack.

---

## Definition of Done (DoD)
- Ziel ist 1-satz-klar
- Letzter sicherer Zustand dokumentiert
- Evidenz verlinkt (Pfad/Dateiname)
- Offene Fragen max. 5
- Nächste Schritte max. 7
- Kein Secret im Text
