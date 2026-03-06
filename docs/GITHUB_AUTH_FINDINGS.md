# GitHub Auth Findings

Stand: 2026-03-06

## Ergebnis

Im Workspace wurden Hinweise auf GitHub-Anbindung gefunden, aber keine offen lesbaren OAuth- oder Login-Geheimnisse in den geprueften Dateien.

## Fundstellen

- Git-Remote und GitHub-Noreply-Mail stehen in [`.git/config`](/C:/Users/volke/Vo3lk3r/.git/config).
- Die MCP-Konfiguration fuer GitHub steht in [`01_CORE/mcp/servers/github_mcp.json`](/C:/Users/volke/Vo3lk3r/01_CORE/mcp/servers/github_mcp.json).
  Dort steht ausdruecklich, dass Umgebungsvariablen extern gesetzt werden sollen.
- Das Skript [`tools/healthcheck/key_health_and_notify.ps1`](/C:/Users/volke/Vo3lk3r/tools/healthcheck/key_health_and_notify.ps1) erwartet `GITHUB_TOKEN` aus der Umgebung.

## Secret-Pfade

- Ein Secret-Pfad wird indirekt referenziert:
  `01_SYSTEM\SECRETS\clean\.env`
- Dieser Pfad war in der aktuellen Umgebung nicht lesbar.
- Deshalb wurde kein Dateiinhalt geoeffnet und kein Geheimnis offengelegt.

## Einordnung

- GitHub-CLI-Login-Daten liegen oft nicht im Repo selbst.
- Typisch waeren sie eher im Benutzerprofil ausserhalb des Workspaces.
- Innerhalb von Vo3lk3r sehe ich aktuell nur:
  GitHub-Remote-Metadaten,
  Config fuer GitHub-MCP,
  und Hinweise auf env-basierte Tokens.

## Lokale gh-CLI

- `gh` ist lokal installiert.
- `gh auth status` meldet aktuell:
  kein Login auf einem GitHub-Host.
- Die ueblichen lokalen Konfigurationsdateien wurden nicht gefunden:
  `C:\Users\volke\AppData\Roaming\GitHub CLI\hosts.yml`
  `C:\Users\volke\.config\gh\hosts.yml`

Damit gibt es aktuell auch ausserhalb des Repos keinen sichtbaren lokalen `gh`-Login an den Standardorten.

## Weitere Windows-Fundstellen

- Windows Credential Manager wurde geprueft.
  Ergebnis: aktuell `KEINE` gespeicherten Anmeldeinformationen.
- Eine klassische Datei `C:\Users\volke\.git-credentials` wurde nicht gefunden.
- Git Credential Manager-Verzeichnisse wurden nicht gefunden:
  `C:\Users\volke\AppData\Local\GitCredentialManager`
  `C:\Users\volke\AppData\Roaming\GitCredentialManager`
- Globales Git nutzt als Credential-Helper:
  `manager`
  Quelle: `C:/Program Files/Git/etc/gitconfig`
- GitHub Desktop ist lokal installiert und hat App-Datenordner:
  `C:\Users\volke\AppData\Local\GitHubDesktop`
  `C:\Users\volke\AppData\Roaming\GitHub Desktop`
  Diese wurden nur strukturell geprueft, nicht inhaltlich auf geheime Werte ausgelesen.

## Gesamtbild

- Im Repo selbst wurden keine offen lesbaren GitHub-Login-Daten gefunden.
- Bei den typischen lokalen Windows-Orten wurde aktuell ebenfalls kein klarer gespeicherter GitHub-Login sichtbar.
- Wenn irgendwo noch ein Login liegt, dann eher in app-spezifischen internen Daten von GitHub Desktop oder in einem geschuetzten Secret-Speicher, nicht offen als lesbare Datei im Workspace.

## Bestaetigter Key-Status

- Der geschuetzte `.env`-Pfad enthaelt alle 4 erwarteten Eintraege:
  `GITHUB_TOKEN`
  `OPENAI_API_KEY`
  `TELEGRAM_BOT_TOKEN`
  `TELEGRAM_CHAT_ID`
- Der echte API-Funktionstest war erfolgreich:
  GitHub `200`
  OpenAI `200`
  Telegram `200`
- Root-Helfer dafuer:
  [run_load_secret_env.ps1](/C:/Users/volke/Vo3lk3r/run_load_secret_env.ps1)
  [run_key_health.ps1](/C:/Users/volke/Vo3lk3r/run_key_health.ps1)

## Naechster sicherer Schritt

Wenn noetig, kann als Nächstes nur die Struktur von `01_SYSTEM\SECRETS` weiter geprueft werden, ohne Inhalte anzuzeigen.
