#!/usr/bin/env python3
"""
Test script for Digistore24 API Key validation.
Searches for API key in common locations and validates it.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import requests
except ImportError:
    print("ERROR: requests library not found. Install with: pip install requests")
    sys.exit(1)


def find_digistore24_api_key() -> str | None:
    """
    Search for Digistore24 API key in common locations.
    Search order:
    1. Environment variable DIGISTORE24_API_KEY
    2. Local .env file
    3. Windows credential manager
    4. Desktop file
    5. Home directory
    """

    api_key = None
    found_locations = []

    # 1. Check environment variables
    api_key = os.environ.get("DIGISTORE24_API_KEY")
    if api_key:
        found_locations.append("Environment variable DIGISTORE24_API_KEY")
        return api_key

    # 2. Check .env file
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                if "DIGISTORE24_API_KEY" in line:
                    parts = line.strip().split("=", 1)
                    if len(parts) == 2:
                        api_key = parts[1].strip().strip('"').strip("'")
                        if api_key:
                            found_locations.append(".env file")
                            return api_key

    # 3. Try Windows credential manager (PowerShell)
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                '$cred = Get-StoredCredential -Target "Digistore24" -AsPlainText -ErrorAction SilentlyContinue; if ($cred) { $cred.Password }',
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.stdout.strip():
            api_key = result.stdout.strip()
            found_locations.append("Windows Credential Manager")
            return api_key
    except Exception:
        pass

    # 4. Check Desktop directory (common for Windows)
    home = Path.home()
    desktop = home / "Desktop"

    for filename in ["digistore24_api_key.txt", "digistore24.txt", "api_key.txt", "credentials.json"]:
        file_path = desktop / filename
        if file_path.exists():
            try:
                with open(file_path) as f:
                    content = f.read().strip()
                    if filename.endswith(".json"):
                        data = json.loads(content)
                        api_key = data.get("digistore24_api_key") or data.get("api_key")
                    else:
                        api_key = content

                    if api_key:
                        found_locations.append(f"Desktop file: {filename}")
                        return api_key
            except Exception:
                pass

    # 5. Check home directory
    for filename in [".digistore24", "digistore24_api_key.txt", ".config/digistore24"]:
        file_path = home / filename
        if file_path.exists():
            try:
                with open(file_path) as f:
                    api_key = f.read().strip()
                    if api_key:
                        found_locations.append(f"Home directory: {filename}")
                        return api_key
            except Exception:
                pass

    if found_locations:
        print(f"⚠️  Searched in: {', '.join(found_locations)} - No valid key found")

    return None


def test_digistore24_api(api_key: str) -> dict[str, Any]:
    """
    Test Digistore24 API key validity.
    Uses the official Digistore24 API endpoint to validate the key.
    """

    results = {"valid": False, "status_code": None, "response": None, "error": None, "tests": {}}

    # Test 1: Basic authentication test (get account info)
    print("\n🔍 Test 1: Validating API Key format...")
    if not api_key:
        results["error"] = "API key is empty"
        return results

    if len(api_key) < 10:
        results["error"] = "API key appears to be too short (< 10 characters)"
        return results

    results["tests"]["format_check"] = {"passed": True, "note": f"API key has {len(api_key)} characters"}

    # Test 2: Connect to Digistore24 API
    print("🔍 Test 2: Connecting to Digistore24 API...")

    api_endpoints = {
        "account": "https://www.digistore24.com/api/account",
        "products": "https://www.digistore24.com/api/products",
        "transactions": "https://www.digistore24.com/api/transactions",
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "vo3lkr-api-tester/1.0",
    }

    try:
        # Try the account endpoint first (most basic)
        response = requests.get(api_endpoints["account"], headers=headers, timeout=10)

        results["status_code"] = response.status_code

        if response.status_code == 200:
            results["valid"] = True
            results["response"] = response.json()
            results["tests"]["api_connection"] = {"passed": True, "status": "200 OK", "account_data": response.json()}
            print(f"✅ API Connection successful (Status: {response.status_code})")

        elif response.status_code == 401:
            results["error"] = "Unauthorized - Invalid API key"
            results["tests"]["api_connection"] = {
                "passed": False,
                "status": "401 Unauthorized",
                "reason": "API key is invalid or expired",
            }
            print(f"❌ API Authentication failed (Status: {response.status_code})")

        elif response.status_code == 403:
            results["error"] = "Forbidden - API key might be restricted"
            results["tests"]["api_connection"] = {
                "passed": False,
                "status": "403 Forbidden",
                "reason": "API key permissions issue",
            }
            print(f"❌ API Access forbidden (Status: {response.status_code})")

        else:
            results["error"] = f"Unexpected response: {response.status_code}"
            results["tests"]["api_connection"] = {
                "passed": False,
                "status": f"{response.status_code}",
                "response": response.text[:200],
            }
            print(f"⚠️  Unexpected status: {response.status_code}")

    except requests.exceptions.Timeout:
        results["error"] = "Connection timeout - API endpoint not reachable"
        results["tests"]["api_connection"] = {"passed": False, "error": "timeout"}
        print("❌ Connection timeout")

    except requests.exceptions.ConnectionError:
        results["error"] = "Connection error - Cannot reach Digistore24 API"
        results["tests"]["api_connection"] = {"passed": False, "error": "connection_error"}
        print("❌ Connection error")

    except Exception as e:
        results["error"] = f"Exception: {str(e)}"
        results["tests"]["api_connection"] = {"passed": False, "error": str(e)}
        print(f"❌ Error: {e}")

    return results


def main():
    print("=" * 70)
    print("🔑 DIGISTORE24 API KEY VALIDATOR")
    print("=" * 70)

    # Find API key
    print("\n📂 Searching for Digistore24 API Key...")
    api_key = find_digistore24_api_key()

    if not api_key:
        print("\n❌ No Digistore24 API Key found!")
        print("\n📝 Possible locations to store the key:")
        print("  1. Environment variable: DIGISTORE24_API_KEY")
        print("  2. .env file: DIGISTORE24_API_KEY=...")
        print("  3. Desktop: ~/Desktop/digistore24_api_key.txt")
        print("  4. Home directory: ~/.digistore24")
        print("  5. Windows Credential Manager: Digistore24")

        print("\n💡 To set the API key, run one of:")
        print("  $env:DIGISTORE24_API_KEY='your_api_key'  # PowerShell")
        print("  set DIGISTORE24_API_KEY=your_api_key     # CMD")

        return 1

    print(f"✅ Found API Key (length: {len(api_key)} chars)")
    print(f"   Key preview: {api_key[:10]}...{api_key[-5:]}")

    # Test API key
    print("\n" + "=" * 70)
    print("🧪 TESTING API KEY")
    print("=" * 70)

    results = test_digistore24_api(api_key)

    # Print results
    print("\n" + "=" * 70)
    print("📊 TEST RESULTS")
    print("=" * 70)

    if results["valid"]:
        print("\n✅ API KEY IS VALID")
        print("\nAccount Information:")
        if results["response"]:
            for key, value in results["response"].items():
                if not str(key).startswith("_"):
                    print(f"  {key}: {value}")
        exit_code = 0
    else:
        print("\n❌ API KEY VALIDATION FAILED")
        if results["error"]:
            print(f"\nError: {results['error']}")
        exit_code = 1

    # Print detailed test results
    if results["tests"]:
        print("\nDetailed Test Results:")
        for test_name, test_result in results["tests"].items():
            status = "✅" if test_result.get("passed", False) else "❌"
            print(f"  {status} {test_name}")
            for key, value in test_result.items():
                if key != "passed":
                    print(f"      {key}: {value}")

    return exit_code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Test cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
