# Docker-Setup Anleitung

## Voraussetzungen

Docker Desktop muss gestartet sein.

### Status Prüfen
```powershell
docker info
```

Falls Fehler: **"error during connect... pipe/dockerDesktopLinuxEngine"**
→ Docker Desktop ist nicht gestartet.

## Option A: Docker Desktop verwenden

1. **Docker Desktop starten**
   - Öffne Docker Desktop aus dem Startmenü
   - Warte bis "Docker Desktop is running" angezeigt wird

2. **Container starten**
```powershell
# Nur Redis (schnell)
docker compose up -d redis

# Vollständiges System
docker compose up -d

# Tests im Container ausführen
docker compose run orchestrator pytest tests/test_omega_properties.py -v
```

3. **Logs ansehen**
```powershell
docker compose logs -f orchestrator
```

4. **Stoppen**
```powershell
docker compose down
```

## Option B: Lokal bleiben (ohne Docker)

### Einzelne Tests ausführen
```powershell
# Property Tests (funktioniert)
.\.venv\Scripts\pytest.exe tests/test_omega_properties.py -v

# Omega Atomic Test
.\.venv\Scripts\pytest.exe tests/test_omega_atomic.py -v

# Eval Mesh Test (nach cleanup von data/)
.\.venv\Scripts\pytest.exe tests/test_eval_mesh_concurrent.py -v
```

### Vermeiden
```powershell
# ❌ Crasht wegen chromadb auf Windows
.\.venv\Scripts\pytest.exe tests/test_production_safety.py
```

## Empfehlung

Für stabile Tests: **Docker verwenden**
Für schnelles Entwickeln: **Lokal bleiben** (aber production_safety Tests skip)

## Week 5 Roadmap

Falls Docker-Setup zu aufwändig:
- Kann sofort mit Week 5 Planung fortfahren
- Docker bleibt als Option für CI/CD Pipeline
