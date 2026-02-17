#!/usr/bin/env python3
"""
Digistore24 API Key Validator
Tests the actual Digistore24 API with the provided key
"""

import json
import os
import sys
from urllib.parse import urlencode

import requests


def test_digistore24_api(api_key: str) -> dict:
    """Test Digistore24 API with actual API endpoints."""

    results = {
        "api_key": api_key,
        "length": len(api_key),
        "format_valid": True,
        "tests": [],
        "overall_status": "UNKNOWN",
        "valid": False,
    }

    print("=" * 70)
    print("🔐 DIGISTORE24 API KEY VALIDATOR")
    print("=" * 70)

    print("\n📝 API Key Information:")
    print(f"   Preview: {api_key[:10]}...{api_key[-5:]}")
    print(f"   Length: {len(api_key)} characters")

    # Digistore24 API endpoints
    api_endpoints = [
        {
            "name": "Affiliate Info",
            "url": "https://www.digistore24.com/api/affiliate_info",
            "params": {"api_key": api_key},
            "method": "GET",
        },
        {
            "name": "Affiliate Sales (Last 30 days)",
            "url": "https://www.digistore24.com/api/affiliate_sales",
            "params": {"api_key": api_key, "days": "30"},
            "method": "GET",
        },
        {
            "name": "Products",
            "url": "https://www.digistore24.com/api/products",
            "params": {"api_key": api_key},
            "method": "GET",
        },
        {
            "name": "Account Info",
            "url": "https://www.digistore24.com/api/account",
            "params": {"api_key": api_key},
            "method": "GET",
        },
    ]

    print(f"\n🔍 Testing {len(api_endpoints)} API endpoints...")
    print("-" * 70)

    valid_endpoints = 0

    for endpoint in api_endpoints:
        print(f"\n📌 {endpoint['name']}")

        try:
            # Construct URL with query parameters
            query_string = urlencode(endpoint["params"])
            full_url = f"{endpoint['url']}?{query_string}"

            # For privacy, show truncated URL
            print(f"   URL: {endpoint['url']}?api_key=***&...")

            # Make request
            response = requests.get(
                full_url, timeout=15, allow_redirects=True, headers={"User-Agent": "vo3lkr-api-validator/1.0"}
            )

            status_code = response.status_code
            print(f"   Status: {status_code}", end="")

            # Analyze response
            test_result = {"endpoint": endpoint["name"], "status": status_code, "success": False, "response": None}

            if status_code == 200:
                print(" ✅ SUCCESS")
                valid_endpoints += 1
                test_result["success"] = True
                results["valid"] = True

                # Try to parse JSON response
                try:
                    data = response.json()
                    test_result["response"] = {"type": "json", "size": len(json.dumps(data))}

                    # Print first few fields
                    print(f"   Response: JSON object with {len(data)} fields")
                    for _i, (key, value) in enumerate(list(data.items())[:3]):
                        if isinstance(value, (str, int, float, bool)):
                            print(f"      - {key}: {value}")
                        else:
                            print(f"      - {key}: <{type(value).__name__}>")

                except json.JSONDecodeError:
                    test_result["response"] = {"type": "text", "preview": response.text[:100]}
                    print(f"   Response: Text data ({len(response.text)} bytes)")

            elif status_code == 401:
                print(" ❌ UNAUTHORIZED")
                print("   Reason: Invalid or expired API key")
                test_result["error"] = "Invalid API key"

            elif status_code == 403:
                print(" ⚠️  FORBIDDEN")
                print("   Reason: API key exists but lacks permissions")
                test_result["error"] = "Insufficient permissions"

            elif status_code == 404:
                print(" ⚠️  NOT FOUND")
                print("   Reason: Endpoint may not exist or is disabled")
                test_result["error"] = "Endpoint not found"

            elif status_code == 429:
                print(" ⚠️  RATE LIMITED")
                print("   Reason: Too many requests")
                test_result["error"] = "Rate limit exceeded"

            elif status_code >= 500:
                print(" ❌ SERVER ERROR")
                print(f"   Reason: API server error ({status_code})")
                test_result["error"] = "Server error"

            else:
                print(f" ⚠️  UNEXPECTED ({status_code})")
                test_result["error"] = f"Unexpected status {status_code}"

            results["tests"].append(test_result)

        except requests.exceptions.Timeout:
            print(" ❌ TIMEOUT")
            print("   Reason: Connection timeout (>15 seconds)")
            results["tests"].append({"endpoint": endpoint["name"], "error": "timeout"})

        except requests.exceptions.ConnectionError as e:
            print(" ❌ CONNECTION ERROR")
            print(f"   Reason: {str(e)[:50]}")
            results["tests"].append({"endpoint": endpoint["name"], "error": f"connection_error: {str(e)[:30]}"})

        except Exception as e:
            print(f" ❌ ERROR: {str(e)[:50]}")
            results["tests"].append({"endpoint": endpoint["name"], "error": str(e)})

    # Determine overall status
    print("\n" + "=" * 70)
    print("📊 TEST SUMMARY")
    print("=" * 70)

    if valid_endpoints > 0:
        results["overall_status"] = f"SUCCESS - {valid_endpoints} working endpoint(s) found"
        print("\n✅ API KEY IS VALID AND WORKING")
        print(f"   {valid_endpoints} out of {len(api_endpoints)} endpoints responded successfully")

    elif any(t.get("status") == 401 for t in results["tests"]):
        results["overall_status"] = "INVALID - API key rejected (401)"
        print("\n❌ API KEY IS INVALID OR EXPIRED")
        print("   The API returned 401 Unauthorized")

    else:
        results["overall_status"] = "INCONCLUSIVE - Check network/API status"
        print("\n⚠️  UNABLE TO VERIFY API KEY")
        print("   All endpoints returned errors")
        print("   Possible causes:")
        print("   - Network connectivity issues")
        print("   - Firewall/proxy blocking")
        print("   - Digistore24 API temporarily down")
        print("   - Invalid API key format")

    return results


def main():
    # Get API key from environment
    api_key = os.environ.get("DIGISTORE24_API_KEY", "").strip()

    if not api_key:
        print("❌ DIGISTORE24_API_KEY environment variable not set")
        return 1

    if len(api_key) < 20:
        print(f"❌ API key too short ({len(api_key)} chars) - Check extraction")
        return 1

    # Run test
    results = test_digistore24_api(api_key)

    # Return exit code
    if results["valid"]:
        print("\n✅ API KEY VALIDATION PASSED")
        return 0
    elif any(t.get("status") == 401 for t in results["tests"]):
        print("\n❌ API KEY VALIDATION FAILED - Invalid key")
        return 1
    else:
        print("\n⚠️  API KEY STATUS INCONCLUSIVE")
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nTest cancelled")
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
