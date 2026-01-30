# 🚀 Docker Quick Start Guide

## Schritt 1: Docker Desktop starten

1. Drücke **Windows-Taste**
2. Tippe **"Docker Desktop"**
3. Klicke auf **Docker Desktop** um es zu starten
4. Warte bis unten links steht: **"Docker Desktop is running"** (grüner Status)

⏱️ Dauert ca. 30-60 Sekunden beim ersten Start.

---

## Schritt 2: Services starten (nachdem Docker läuft)

Führe diese Befehle aus:

```powershell
# Wechsel ins Projektverzeichnis
cd c:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check

# Starte Redis + Jaeger
docker compose up -d redis jaeger

# Prüfe Status (sollte "running" zeigen)
docker compose ps
```

✅ Erwartete Ausgabe:
```
NAME              IMAGE                          STATUS
vo3lkr-redis      redis:7-alpine                 Up
vo3lkr-jaeger     jaegertracing/all-in-one       Up
```

---

## Schritt 3: Tests im Container ausführen

```powershell
# Einzelner schneller Test
docker compose run --rm orchestrator pytest tests/test_omega_atomic.py -v

# Property-Based Test (mit Tracing)
docker compose run --rm orchestrator pytest tests/test_omega_properties.py -v
```

**`--rm`**: Container wird nach Test automatisch gelöscht (cleanup).

---

## Schritt 4: Jaeger UI öffnen

```powershell
# Browser öffnen
start http://localhost:16686
```

### Was du siehst:
- **Service**: `vo3lkr-orchestrator`
- **Operations**: `state.set`, `state.set_many`, `alignment.check`, etc.
- **Traces**: Flame-Graphs aller Test-Operationen

### Filter-Beispiele:
```
Service: vo3lkr-orchestrator
Operation: state.set_many
Lookback: Last Hour
```

---

## Troubleshooting

### Docker Desktop startet nicht
```powershell
# Prüfe ob WSL2 läuft
wsl --status

# Neustart erzwingen
Restart-Service com.docker.service
```

### Services starten nicht
```powershell
# Alte Container entfernen
docker compose down -v

# Neu starten
docker compose up -d redis jaeger
```

### Container-Logs ansehen
```powershell
# Redis Logs
docker compose logs redis

# Jaeger Logs
docker compose logs jaeger

# Live folgen
docker compose logs -f jaeger
```

---

## Cleanup (nach Debugging)

```powershell
# Services stoppen
docker compose down

# Alles entfernen (inkl. Volumes)
docker compose down -v
```

---

## Nächster Schritt

**Sobald Docker Desktop läuft**, sag mir Bescheid und ich führe die Tests automatisch aus!
