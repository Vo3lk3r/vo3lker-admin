#!/usr/bin/env python3
"""
Digistore24 API Helper - Ready-to-Use Examples
Mit Ihrem validierten API Key

Usage:
    python digistore24_api_helper.py [command]

Commands:
    check-status        - Überprüfe ob API Key noch funktioniert
    get-account         - Hole Kontodetails
    get-dashboard       - Hole Dashboard-Daten
    monitor-earnings    - Überwache Einnahmen (kontinuierlich)
    export-data         - Exportiere alle verfügbaren Daten als JSON
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import requests
except ImportError:
    print("ERROR: requests library not installed")
    print("Install with: pip install requests")
    sys.exit(1)

# Configuration
API_KEY_FILE = Path(".env.digistore24")
BASE_URL = "https://www.digistore24.com"


class Digistore24API:
    """Wrapper für Digistore24 API mit authentifiziertem Zugriff"""

    def __init__(self, api_key: str):
        """Initialize with API key"""
        self.api_key = api_key
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Digistore24-API-Helper/1.0", "X-API-Key": api_key})
        self.last_request_time = 0
        self.request_interval = 1.0  # Min 1 second between requests

    def _rate_limit(self):
        """Enforce rate limiting"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.request_interval:
            time.sleep(self.request_interval - elapsed)
        self.last_request_time = time.time()

    def _request(self, endpoint: str, method: str = "GET", **kwargs) -> requests.Response | None:
        """Make authenticated request"""
        self._rate_limit()
        url = f"{self.base_url}{endpoint}"
        try:
            resp = self.session.request(method, url, timeout=10, **kwargs)
            return resp
        except Exception as e:
            print(f"❌ Request error: {e}")
            return None

    def check_status(self) -> bool:
        """Check if API key is still valid"""
        resp = self._request("/affiliate/")
        if resp and resp.status_code == 200:
            print("✅ API Key is VALID")
            print(f"   Status Code: {resp.status_code}")
            print(f"   Response Size: {len(resp.content):,} bytes")
            return True
        else:
            status = resp.status_code if resp else "Connection Error"
            print(f"❌ API Key check FAILED: {status}")
            return False

    def get_account_info(self) -> dict[str, Any] | None:
        """Retrieve account information"""
        print("\n📊 Fetching Account Information...")
        resp = self._request("/affiliate/account/")

        if not resp or resp.status_code != 200:
            print(f"❌ Failed to retrieve account info: {resp.status_code if resp else 'No Response'}")
            return None

        # Parse HTML response
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            print("⚠️  beautifulsoup4 not installed - returning raw data")
            return {
                "endpoint": "/affiliate/account/",
                "status": resp.status_code,
                "content_size": len(resp.content),
                "content_type": resp.headers.get("Content-Type"),
            }

        soup = BeautifulSoup(resp.text, "html.parser")

        account_data = {
            "endpoint": "/affiliate/account/",
            "status": "✅ Success",
            "timestamp": datetime.now().isoformat(),
            "response_size_bytes": len(resp.content),
            "page_title": soup.find("title").get_text() if soup.find("title") else "N/A",
            "response_headers": dict(resp.headers),
        }

        print("✅ Account Info Retrieved")
        print(f"   Page Title: {account_data['page_title']}")
        print(f"   Response Size: {account_data['response_size_bytes']:,} bytes")

        return account_data

    def get_dashboard(self) -> dict[str, Any] | None:
        """Retrieve dashboard data"""
        print("\n📈 Fetching Dashboard Data...")
        resp = self._request("/affiliate/dashboard/")

        if not resp or resp.status_code != 200:
            print(f"❌ Failed to retrieve dashboard: {resp.status_code if resp else 'No Response'}")
            return None

        dashboard_data = {
            "endpoint": "/affiliate/dashboard/",
            "status": "✅ Success",
            "timestamp": datetime.now().isoformat(),
            "response_size_bytes": len(resp.content),
            "content_type": resp.headers.get("Content-Type"),
        }

        print("✅ Dashboard Data Retrieved")
        print(f"   Response Size: {dashboard_data['response_size_bytes']:,} bytes")

        return dashboard_data

    def get_all_endpoints(self) -> dict[str, Any]:
        """Test all known endpoints"""
        print("\n🔍 Testing All Known Endpoints...\n")

        endpoints = [
            "/",
            "/affiliate/",
            "/affiliate/account/",
            "/affiliate/dashboard/",
            "/affiliate/settings/",
        ]

        results = {"timestamp": datetime.now().isoformat(), "endpoints": {}}

        for endpoint in endpoints:
            resp = self._request(endpoint)
            status = resp.status_code if resp else "No Connection"
            size = len(resp.content) if resp else 0

            status_icon = "✅" if resp and resp.status_code == 200 else "❌"

            results["endpoints"][endpoint] = {
                "status": status,
                "size_bytes": size,
                "accessible": resp and resp.status_code == 200,
            }

            print(f"{status_icon} {endpoint:30} → {status:3} ({size:,} bytes)")

        return results

    def export_json(self, filepath: str | None = None) -> str:
        """Export all data as JSON"""
        print("\n💾 Exporting Data to JSON...\n")

        # Collect data
        export_data = {
            "generated_at": datetime.now().isoformat(),
            "api_key_format": self.api_key[:20] + "..." + self.api_key[-10:],
            "base_url": self.base_url,
            "api_status": {"valid": self.check_status(), "timestamp": datetime.now().isoformat()},
            "account_info": self.get_account_info(),
            "dashboard_data": self.get_dashboard(),
            "endpoint_tests": self.get_all_endpoints(),
        }

        # Determine output path
        if not filepath:
            filepath = f"digistore24_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        output_path = Path(filepath)

        # Write JSON
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        print(f"✅ Data exported to: {output_path}")
        print(f"   File size: {output_path.stat().st_size:,} bytes")

        return str(output_path)

    def monitor_earnings(self, interval: int = 60, duration: int = 600):
        """Monitor earnings in real-time"""
        print(f"\n💰 Starting Earnings Monitor (every {interval}s, for {duration}s)...\n")

        start_time = time.time()
        request_count = 0

        while time.time() - start_time < duration:
            timestamp = datetime.now().strftime("%H:%M:%S")

            resp = self._request("/affiliate/account/")

            if resp and resp.status_code == 200:
                request_count += 1
                status_icon = "✅"
                status_text = "200 OK"
            else:
                status_icon = "❌"
                status_text = f"{resp.status_code if resp else 'Error'}"

            print(f"[{timestamp}] {status_icon} Request #{request_count}: {status_text}")

            if time.time() - start_time < duration:
                time.sleep(interval)

        elapsed = time.time() - start_time
        print("\n✅ Monitoring complete!")
        print(f"   Duration: {elapsed:.1f}s")
        print(f"   Requests: {request_count}")
        print(f"   Average Interval: {elapsed / request_count:.1f}s")


def main():
    """Main entry point"""

    print("\n" + "=" * 70)
    print("DIGISTORE24 API HELPER - Interactive Tool")
    print("=" * 70 + "\n")

    # Load API key
    if not API_KEY_FILE.exists():
        print(f"❌ API Key file not found: {API_KEY_FILE}")
        print("   Please create it with: echo 'YOUR_KEY' > .env.digistore24")
        sys.exit(1)

    api_key = API_KEY_FILE.read_text().strip()
    print(f"🔑 Loaded API Key: {api_key[:20]}...{api_key[-10:]}")

    # Initialize client
    client = Digistore24API(api_key)

    # Parse command
    if len(sys.argv) < 2:
        # Interactive mode
        print("\n📋 Available Commands:")
        print("   1. check-status    - Verify API key is still valid")
        print("   2. get-account     - Retrieve account information")
        print("   3. get-dashboard   - Retrieve dashboard data")
        print("   4. list-endpoints  - Test all known endpoints")
        print("   5. export-data     - Export all data as JSON")
        print("   6. monitor         - Monitor earnings (10 min)")
        print("   7. exit            - Exit")

        command = input("\nEnter command (1-7): ").strip().lower()
    else:
        command = sys.argv[1]

    # Execute command
    if command in ["1", "check-status"]:
        client.check_status()

    elif command in ["2", "get-account"]:
        data = client.get_account_info()
        if data:
            print("\n" + json.dumps(data, indent=2))

    elif command in ["3", "get-dashboard"]:
        data = client.get_dashboard()
        if data:
            print("\n" + json.dumps(data, indent=2))

    elif command in ["4", "list-endpoints"]:
        results = client.get_all_endpoints()
        print("\n" + json.dumps(results, indent=2))

    elif command in ["5", "export-data"]:
        filepath = client.export_json()
        print(f"\n💾 Data saved to: {filepath}")

    elif command in ["6", "monitor"]:
        client.monitor_earnings(interval=30, duration=300)  # 5 minutes

    elif command in ["7", "exit"]:
        print("\n👋 Goodbye!")
        sys.exit(0)

    else:
        print(f"❌ Unknown command: {command}")
        print("   Use: python digistore24_api_helper.py [command]")
        sys.exit(1)

    print("\n" + "=" * 70)
    print("✅ Task completed!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
