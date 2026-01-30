#!/usr/bin/env python3
"""
Digistore24 API Key Tester - Alternative authentication methods
Tests different API endpoint patterns and authentication headers
"""

import json
import os
import sys

try:
    import requests
except ImportError:
    print("ERROR: requests library not found")
    sys.exit(1)


def test_api_key_direct_methods(api_key: str) -> dict:
    """
    Test API key with various Digistore24 API patterns.
    Digistore24 may use different API structures.
    """

    results = {"api_key_valid": False, "tests": [], "authentication_methods": []}

    print("\n" + "=" * 70)
    print("🔐 TESTING DIGISTORE24 API KEY")
    print("=" * 70)

    # Test 1: Query parameter authentication
    print("\n🔍 Test 1: Query Parameter Authentication")
    print("-" * 70)

    test_url = f"https://www.digistore24.com/api/affiliate_info?api_key={api_key}"
    try:
        resp = requests.get(test_url, timeout=10, allow_redirects=False)
        print(f"  URL: {test_url[:60]}...")
        print(f"  Status: {resp.status_code}")

        if resp.status_code in [200, 400]:
            print(f"  Response type: {resp.headers.get('content-type', 'unknown')}")
            if resp.status_code == 200:
                print("  ✅ Endpoint responded to query parameter auth")
                results["authentication_methods"].append("query_parameter")

        results["tests"].append(
            {"method": "query_parameter", "status": resp.status_code, "success": resp.status_code == 200}
        )
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test 2: Basic authentication (API key as password)
    print("\n🔍 Test 2: HTTP Basic Authentication")
    print("-" * 70)

    headers_basic = {"Authorization": f"Basic {api_key}"}

    try:
        resp = requests.get("https://www.digistore24.com/api/affiliate_info", headers=headers_basic, timeout=10)
        print("  Authorization: Basic (API key as password)")
        print(f"  Status: {resp.status_code}")

        results["tests"].append(
            {"method": "basic_auth", "status": resp.status_code, "success": resp.status_code == 200}
        )
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test 3: Bearer token authentication
    print("\n🔍 Test 3: Bearer Token Authentication")
    print("-" * 70)

    headers_bearer = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        resp = requests.get("https://www.digistore24.com/api/affiliate_info", headers=headers_bearer, timeout=10)
        print("  Authorization: Bearer <API_KEY>")
        print(f"  Status: {resp.status_code}")
        print(f"  Response length: {len(resp.text)} bytes")

        if resp.status_code == 200:
            print("  ✅ Successfully authenticated!")
            results["authentication_methods"].append("bearer_token")
            results["api_key_valid"] = True
            try:
                data = resp.json()
                print(f"  Data: {json.dumps(data, indent=2)[:300]}")
            except:
                print(f"  Response: {resp.text[:300]}")
        elif resp.status_code == 401:
            print("  ❌ 401 Unauthorized - Invalid API key")

        results["tests"].append(
            {"method": "bearer_token", "status": resp.status_code, "success": resp.status_code == 200}
        )
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test 4: Custom header authentication (X-API-Key)
    print("\n🔍 Test 4: Custom Header (X-API-Key)")
    print("-" * 70)

    headers_custom = {"X-API-Key": api_key, "Content-Type": "application/json"}

    try:
        resp = requests.get("https://www.digistore24.com/api/affiliate_info", headers=headers_custom, timeout=10)
        print("  Header: X-API-Key: <API_KEY>")
        print(f"  Status: {resp.status_code}")

        if resp.status_code == 200:
            print("  ✅ Successfully authenticated!")
            results["authentication_methods"].append("x_api_key")
            results["api_key_valid"] = True

        results["tests"].append({"method": "x_api_key", "status": resp.status_code, "success": resp.status_code == 200})
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test 5: Try legacy API endpoint format
    print("\n🔍 Test 5: Legacy API Endpoint")
    print("-" * 70)

    legacy_endpoints = [
        f"https://www.digistore24.com/api/account?key={api_key}",
        f"https://api.digistore24.com/affiliate_info?api_key={api_key}",
        f"https://www.digistore24.com/cgi-bin/diga.cgi?action=api&type=affiliate&key={api_key}",
    ]

    for legacy_url in legacy_endpoints:
        try:
            resp = requests.get(legacy_url, timeout=10, allow_redirects=False)
            short_url = legacy_url[:50] + "..." if len(legacy_url) > 50 else legacy_url
            print(f"  URL: {short_url}")
            print(f"  Status: {resp.status_code}")

            if resp.status_code == 200:
                print("  ✅ Found working endpoint!")
                results["authentication_methods"].append(f"legacy_{resp.status_code}")
                results["api_key_valid"] = True
                break

        except Exception:
            pass

    # Test 6: Validate API key format
    print("\n🔍 Test 6: API Key Format Validation")
    print("-" * 70)

    validation_passed = True

    if not api_key.startswith("Digistore24"):
        print("  ⚠️  API key doesn't start with 'Digistore24'")
        validation_passed = False
    else:
        print("  ✅ Correct prefix: 'Digistore24'")

    if len(api_key) != 68:
        print(f"  ⚠️  Unusual length: {len(api_key)} (expected ~68)")
    else:
        print(f"  ✅ Correct length: {len(api_key)} characters")

    if validation_passed:
        results["tests"].append({"method": "format_validation", "status": 200, "success": True})

    return results


def print_summary(results: dict) -> int:
    """Print comprehensive summary and return exit code."""

    print("\n" + "=" * 70)
    print("📊 FINAL RESULTS")
    print("=" * 70)

    print("\n🔑 API Key Status:")
    if results["api_key_valid"]:
        print("   ✅ API KEY IS VALID AND WORKING")
        valid_methods = results["authentication_methods"]
        print(f"   Valid authentication methods: {', '.join(valid_methods)}")
        exit_code = 0
    else:
        print("   ⚠️  Could not verify API key validity")
        print("\n   Possible reasons:")
        print("   1. API endpoints may be down or changed")
        print("   2. API key might be invalid (401 errors)")
        print("   3. Network/firewall blocking API access")
        print("   4. Authentication method not supported")
        exit_code = 2

    print("\n📋 Tests Summary:")
    for test in results["tests"]:
        status = "✅" if test.get("success") else "❌"
        print(f"   {status} {test['method']}: {test['status']}")

    return exit_code


def validate_api_key_manually(api_key: str) -> bool:
    """
    Perform basic format validation on the API key.
    """

    # Digistore24 API keys typically:
    # - Start with "Digistore24"
    # - Are 68 characters long (based on observed keys)
    # - Contain alphanumeric characters

    if not api_key:
        return False

    if not api_key.startswith("Digistore24"):
        print("⚠️  API key doesn't start with 'Digistore24'")
        return False

    if len(api_key) < 50:
        print(f"⚠️  API key too short ({len(api_key)} chars)")
        return False

    # Check for only alphanumeric characters
    if not api_key.replace("_", "").replace("-", "").isalnum():
        print("⚠️  API key contains invalid characters")
        return False

    return True


def main():
    print("=" * 70)
    print("🔐 DIGISTORE24 API KEY VALIDATOR")
    print("=" * 70)

    # Get API key
    api_key = os.environ.get("DIGISTORE24_API_KEY")

    if not api_key:
        print("\n❌ DIGISTORE24_API_KEY environment variable not found")
        return 1

    print("\n✅ API Key loaded from environment")
    print(f"   Length: {len(api_key)} characters")
    print(f"   Preview: {api_key[:15]}...{api_key[-5:]}")

    # Basic validation
    if not validate_api_key_manually(api_key):
        print("\n❌ API key format validation failed")
        return 1

    # Run comprehensive tests
    results = test_api_key_direct_methods(api_key)

    # Print summary and return
    return print_summary(results)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Test cancelled")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
