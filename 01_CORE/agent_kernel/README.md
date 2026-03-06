# Agent Kernel

Kleiner lokaler Agent-Laufzeitpfad unter `01_CORE\agent_kernel`.

## Zweck

- Agent-Lifecycle verwalten
- kurze/lange Memory-Snapshots schreiben
- lokale Tool-Ausfuehrung oder Gateway-Delegation kapseln
- einfache Standalone-Smoke-Tests ermoeglichen

## Standalone Smoke Test

Von Repository-Root:

```powershell
python .\01_CORE\agent_kernel\kernel_core.py
```

Erwartung:

- der Lauf erstellt temporaer einen Test-Agenten
- der Kernel fuehrt `read_file` gegen `README.md` aus
- das Ergebnis endet lokal mit `mode=local_fallback`

## Capability Report

Von Repository-Root:

```powershell
python .\01_CORE\agent_kernel\kernel_core.py --capabilities
```

Der Report zeigt kompakt:

- `root`
- `gateway_url`
- `gateway_reachable`
- `local_tools`
- `gateway_tools`
- `allowlist`

## Lokal Verfuegbare Tools

Local Profile:

Diese Tools funktionieren aktuell ohne laufenden MCP-Gateway:

- `read_file`
- `filesystem`
- `browser`

Hinweise:

- `read_file` und `filesystem` bleiben auf den Workspace-Root begrenzt
- `browser` arbeitet im lokalen Safe-Preview-Modus und oeffnet keinen GUI-Browser

## Gateway-Erforderliche Tools

Gateway Profile:

Diese Tools bleiben aktuell gateway-abhaengig:

- `search`
- `playwright`
- `qdrant`
- `vector_query`

Im aktuellen `agent_kernel` gibt es fuer diese Tools bewusst keinen lokalen Fallback.
Das Ergebnis ist deshalb explizit:

- `status = gateway_required`
- `reason = <tool>_not_locally_supported`

## Sensitive Tools

- `sandbox`

`sandbox` ist weiter policy-sensitiv und benoetigt im Guard-Pfad einen Approve-Token.
Im aktuellen `agent_kernel` gibt es dafuer bewusst keinen lokalen Fallback.
Das Ergebnis ist deshalb explizit:

- `status = gateway_required`
- `reason = sandbox_not_locally_supported`

## Capability Model

Der aktuelle `agent_kernel` unterscheidet explizit zwei Tool-Profile:

- `LOCAL_TOOLS`
  - `read_file`
  - `filesystem`
  - `browser`
- `GATEWAY_TOOLS`
  - `search`
  - `playwright`
  - `qdrant`
  - `vector_query`
  - `sandbox`

Die effektive Allowlist ist die Union aus beiden Profilen.

## Root Resolution

Der Kernel loest den Workspace-Root in dieser Reihenfolge:

1. `VO3LKR_ROOT`
2. Repo-lokaler Pfad relativ zu `agent_kernel`

Damit funktionieren Paketmodus und Direktaufruf ohne fest eingebrannten Host-Pfad.
