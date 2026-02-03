import json
import os
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Scopes required for YouTube Data API v3
SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]


def verify_oauth_client(json_path):
    print(f"--- Prüfe OAuth2 Client: {json_path} ---")

    if not os.path.exists(json_path):
        print(f"❌ Datei nicht gefunden: {json_path}")
        return False

    try:
        with open(json_path) as f:
            data = json.load(f)

        # Basic Structure Check
        if "installed" not in data and "web" not in data:
            print("❌ Ungültiges Format: Weder 'installed' noch 'web' Key gefunden.")
            return False

        client_type = "installed" if "installed" in data else "web"
        client_id = data[client_type].get("client_id")
        project_id = data[client_type].get("project_id")

        print(f"✅ Format: Google OAuth2 {client_type.capitalize()} Client")
        print(f"✅ Projekt-ID: {project_id}")
        print(f"✅ Client-ID: {client_id[:20]}...")

        return True
    except Exception as e:
        print(f"❌ Fehler beim Lesen der JSON: {e}")
        return False


def check_connectivity(json_path):
    print("\n--- Starte Konnektivitätstest (Lokaler Browser erforderlich) ---")

    creds = None
    token_path = "token.json"

    # The file token.json stores the user's access and refresh tokens
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 Refreshing expired credentials...")
            creds.refresh(Request())
        else:
            print("🔑 Starte Authentifizierungs-Flow...")
            flow = InstalledAppFlow.from_client_secrets_file(json_path, SCOPES)
            # Use a fixed port to avoid issues in some environments
            creds = flow.run_local_server(
                port=0, success_message="Authentifizierung erfolgreich! Sie können dieses Fenster schließen."
            )

        # Save the credentials for the next run
        with open(token_path, "w") as token:
            token.write(creds.to_json())

    try:
        service = build("youtube", "v3", credentials=creds)
        request = service.channels().list(mine=True, part="snippet,contentDetails,statistics")
        response = request.execute()

        if "items" in response:
            channel = response["items"][0]
            print(f"✅ Erfolgreich verbunden mit Kanal: {channel['snippet']['title']}")
            print(
                f"📊 Statistiken: {channel['statistics'].get('viewCount')} Views, {channel['statistics'].get('subscriberCount')} Abonnenten"
            )
            return True
        else:
            print("❌ Keine Kanaldaten gefunden.")
            return False
    except Exception as e:
        print(f"❌ API-Fehler: {e}")
        return False


if __name__ == "__main__":
    client_secret_path = r"C:\Users\volke\Desktop\youtube data api client google auth.json"

    if verify_oauth_client(client_secret_path):
        # We only run connectivity check if specifically requested or if we are in a position to handle the browser flow.
        # For now, we only verify the file structure unless the user confirms they can handle the redirect.
        print("\nStruktur-Check erfolgreich.")
        print("Hinweis: Ein vollständiger Konnektivitätstest öffnet einen Browser zur Anmeldung.")

        # Auto-run if arguments are passed
        if len(sys.argv) > 1 and sys.argv[1] == "--full":
            check_connectivity(client_secret_path)
    else:
        sys.exit(1)
