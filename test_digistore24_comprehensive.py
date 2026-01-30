#!/usr/bin/env python3
"""
Enhanced Digistore24 API Key Tester - Tests multiple API endpoints
"""

import json
import os
import sys

try:
    import requests
except ImportError:
    print("ERROR: requests library not found. Install with: pip install requests")
    sys.exit(1)


def test_digistore24_api_comprehensive(api_key: str) -> dict:
    """
    Test Digistore24 API key with multiple known endpoints.
    """

    results = {
        "api_key": f"{api_key[:10]}...{api_key[-5:]}",
        "length": len(api_key),
        "format_valid": False,
        "endpoints_tested": [],
        "any_endpoint_valid": False,
        "valid_endpoints": [],
        "tests_summary": {},
    }

    # Validate format
    print("\n🔍 Step 1: API Key Format Validation")
    print("-" * 60)

    if len(api_key) < 20:
        print("❌ API key too short")
        results["tests_summary"]["format"] = "FAILED"
        return results

    if api_key.startswith("Digistore24"):
        print("✅ Correct prefix format (starts with 'Digistore24')")
        results["format_valid"] = True
    else:
        print("⚠️  Unusual prefix (expected 'Digistore24')")

    results["tests_summary"]["format"] = "PASSED"

    # Test multiple known Digistore24 API endpoints
    print("\n🔍 Step 2: Testing Digistore24 API Endpoints")
    print("-" * 60)

    # Known Digistore24 API endpoints (various versions)
    endpoints = {
        "affiliate_info": {
            "url": "https://www.digistore24.com/api/affiliate_info",
            "method": "GET",
            "description": "Affiliate account information",
        },
        "affiliate_sales": {
            "url": "https://www.digistore24.com/api/affiliate_sales",
            "method": "GET",
            "description": "Affiliate sales data",
        },
        "account": {
            "url": "https://www.digistore24.com/api/account",
            "method": "GET",
            "description": "Account information",
        },
        "user": {"url": "https://www.digistore24.com/api/user", "method": "GET", "description": "User information"},
        "stats": {"url": "https://www.digistore24.com/api/stats", "method": "GET", "description": "Sales statistics"},
        "products": {
            "url": "https://www.digistore24.com/api/products",
            "method": "GET",
            "description": "Products list",
        },
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "vo3lkr-digistore-tester/2.0",
    }

    for endpoint_name, endpoint_info in endpoints.items():
        url = endpoint_info["url"]
        description = endpoint_info["description"]

        print(f"\n  Testing: {endpoint_name}")
        print(f"  URL: {url}")
        print(f"  Description: {description}")

        try:
            response = requests.get(url, headers=headers, timeout=10, allow_redirects=True)

            status_code = response.status_code
            print(f"  Status: {status_code}", end="")

            endpoint_result = {"status": status_code, "valid": False, "response_type": None, "data": None}

            if status_code == 200:
                print(" ✅ SUCCESS")
                endpoint_result["valid"] = True
                results["any_endpoint_valid"] = True
                results["valid_endpoints"].append(endpoint_name)

                try:
                    data = response.json()
                    endpoint_result["response_type"] = "json"
                    endpoint_result["data"] = data
                    print(f"  Response: {json.dumps(data, indent=4)[:200]}...")
                except:
                    endpoint_result["response_type"] = "text"
                    endpoint_result["data"] = response.text[:100]

            elif status_code == 401:
                print(" ❌ UNAUTHORIZED (Invalid API key)")
                print(f"  Response: {response.text[:100]}")

            elif status_code == 403:
                print(" ⚠️  FORBIDDEN (Key may lack permissions)")

            elif status_code == 404:
                print(" ⚠️  NOT FOUND (Endpoint may not exist)")

            elif status_code == 429:
                print(" ⚠️  RATE LIMIT")

            else:
                print(" ⚠️  UNEXPECTED STATUS")

            results["endpoints_tested"].append(endpoint_result)

        except requests.exceptions.Timeout:
            print("  ❌ TIMEOUT")
            endpoint_result = {"status": "timeout", "valid": False}
            results["endpoints_tested"].append(endpoint_result)

        except requests.exceptions.ConnectionError as e:
            print(f"  ❌ CONNECTION ERROR: {str(e)[:50]}")
            endpoint_result = {"status": "connection_error", "valid": False}
            results["endpoints_tested"].append(endpoint_result)

        except Exception as e:
            print(f"  ❌ ERROR: {str(e)[:50]}")
            endpoint_result = {"status": f"error: {str(e)[:30]}", "valid": False}
            results["endpoints_tested"].append(endpoint_result)

    # Determine overall test result
    if results["any_endpoint_valid"]:
        results["tests_summary"]["overall"] = "PASSED - API key is VALID"
    elif any(e.get("status") == 401 for e in results["endpoints_tested"]):
        results["tests_summary"]["overall"] = "FAILED - Invalid API key (401 Unauthorized)"
    else:
        results["tests_summary"]["overall"] = "INCONCLUSIVE - No valid endpoints reached (check network/firewall)"

    return results


def print_results(results: dict) -> int:
    """Print test results and return exit code."""

    print("\n" + "=" * 70)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 70)

    print("\n🔑 API Key Information:")
    print(f"   Length: {results['length']} characters")
    print(f"   Format: {'✅ VALID' if results['format_valid'] else '❌ INVALID'}")
    print(f"   Preview: {results['api_key']}")

    print("\n🌐 Endpoint Tests:")
    print(f"   Total endpoints tested: {len(results['endpoints_tested'])}")
    print(f"   Valid endpoints found: {len(results['valid_endpoints'])}")

    if results["valid_endpoints"]:
        print("   ✅ Working endpoints:")
        for ep in results["valid_endpoints"]:
            print(f"      - {ep}")

    print("\n📋 Overall Result:")
    print(f"   {results['tests_summary'].get('overall', 'UNKNOWN')}")

    # Exit code logic
    if results["any_endpoint_valid"]:
        print("\n✅ DIGISTORE24 API KEY IS VALID AND WORKING")
        return 0
    elif any(e.get("status") == 401 for e in results["endpoints_tested"]):
        print("\n❌ API KEY IS INVALID OR EXPIRED (401 Unauthorized)")
        return 1
    else:
        print("\n⚠️  INCONCLUSIVE - Cannot verify API key (network/API issues)")
        print("   Please check:")
        print("   - Internet connection")
        print("   - Firewall/proxy settings")
        print("   - Digistore24 API status")
        return 2


def main():
    print("=" * 70)
    print("🔐 DIGISTORE24 API KEY VALIDATOR (v2.0)")
    print("=" * 70)

    # Get API key from environment
    api_key = os.environ.get("DIGISTORE24_API_KEY")

    if not api_key:
        print("\n❌ DIGISTORE24_API_KEY environment variable not set")
        return 1

    print(f"\n✅ Found API key in environment (length: {len(api_key)})")

    # Run comprehensive test
    results = test_digistore24_api_comprehensive(api_key)

    # Print and return results
    return print_results(results)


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
