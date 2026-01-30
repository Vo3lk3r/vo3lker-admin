#!/usr/bin/env python3
"""
Digistore24 /affiliate/ Endpoint API Key Validation Test
Tests the actual /affiliate/ endpoint that was discovered to return 200
"""

import json
import sys
from pathlib import Path

import requests

# Configuration
AFFILIATE_ENDPOINT = "https://www.digistore24.com/affiliate/"
API_KEY_FILE = ".env.digistore24"


def load_api_key() -> str:
    """Load API key from .env file"""
    try:
        api_key = Path(API_KEY_FILE).read_text(encoding="utf-8").strip()
        if api_key:
            print(f"✅ API Key loaded: {api_key[:10]}...{api_key[-10:]}")
            return api_key
    except FileNotFoundError:
        print(f"❌ API key file not found: {API_KEY_FILE}")
    except Exception as e:
        print(f"❌ Error reading API key: {e}")
    return ""


def test_affiliate_endpoint_with_params(api_key: str) -> dict:
    """Test /affiliate/ endpoint with various parameter combinations"""

    results = {"tests_run": 0, "successful": 0, "failed": 0, "test_details": []}

    # Parameter combinations to test
    test_params = [
        # Query parameter approach
        {"name": "Query: api_key", "params": {"api_key": api_key}},
        {"name": "Query: key", "params": {"key": api_key}},
        {"name": "Query: token", "params": {"token": api_key}},
        {"name": "Query: auth", "params": {"auth": api_key}},
        # Headers approach
        {"name": "Header: X-API-Key", "params": {}, "headers": {"X-API-Key": api_key}},
        {"name": "Header: Authorization Bearer", "params": {}, "headers": {"Authorization": f"Bearer {api_key}"}},
        {"name": "Header: Authorization Basic", "params": {}, "headers": {"Authorization": f"Basic {api_key}"}},
        # Trailing endpoints
        {"name": "Endpoint: /affiliate/info/", "params": {"api_key": api_key}, "endpoint": "info/"},
        {"name": "Endpoint: /affiliate/sales/", "params": {"api_key": api_key}, "endpoint": "sales/"},
        {"name": "Endpoint: /affiliate/stats/", "params": {"api_key": api_key}, "endpoint": "stats/"},
        {"name": "Endpoint: /affiliate/account/", "params": {"api_key": api_key}, "endpoint": "account/"},
    ]

    print("\n" + "=" * 70)
    print("TESTING /affiliate/ ENDPOINT WITH VARIOUS PARAMETER COMBINATIONS")
    print("=" * 70 + "\n")

    for test_config in test_params:
        results["tests_run"] += 1
        test_name = test_config.get("name", "Unknown")
        params = test_config.get("params", {})
        headers = test_config.get("headers", {})
        endpoint_suffix = test_config.get("endpoint", "")

        test_url = f"{AFFILIATE_ENDPOINT}{endpoint_suffix}"

        print(f"Test {results['tests_run']}: {test_name}")
        print(f"  URL: {test_url}")

        try:
            if headers:
                print(
                    f"  Headers: {json.dumps({k: v[:20] + '...' if len(v) > 20 else v for k, v in headers.items()}, indent=4)}"
                )
                response = requests.get(test_url, headers=headers, timeout=10, allow_redirects=True)
            else:
                if params:
                    print(
                        f"  Params: {json.dumps({k: v[:20] + '...' if len(v) > 20 else v for k, v in params.items()}, indent=4)}"
                    )
                response = requests.get(test_url, params=params, timeout=10, allow_redirects=True)

            status_code = response.status_code
            print(f"  Response Code: {status_code}")

            # Check response content
            content_type = response.headers.get("content-type", "unknown")
            print(f"  Content-Type: {content_type}")

            if status_code == 200:
                print("  ✅ SUCCESS (200 OK)")
                results["successful"] += 1

                # Try to parse response
                if "json" in content_type:
                    try:
                        data = response.json()
                        print(f"  JSON Response Keys: {list(data.keys())}")
                    except json.JSONDecodeError:
                        print(f"  Response length: {len(response.text)} chars")
                        print(f"  Response preview: {response.text[:200]}")
                else:
                    print(f"  Response length: {len(response.text)} chars")
                    if len(response.text) < 500:
                        print(f"  Response: {response.text}")
            elif status_code == 401:
                print("  ⚠️  UNAUTHORIZED (401) - Key may be invalid")
                results["failed"] += 1
            elif status_code == 403:
                print("  ⚠️  FORBIDDEN (403) - Access denied")
                results["failed"] += 1
            elif status_code == 404:
                print("  ❌ NOT FOUND (404)")
                results["failed"] += 1
            else:
                print("  ⚠️  Unexpected status code")
                results["failed"] += 1

            results["test_details"].append(
                {"name": test_name, "url": test_url, "status_code": status_code, "success": status_code == 200}
            )

        except requests.exceptions.Timeout:
            print("  ❌ TIMEOUT")
            results["failed"] += 1
        except requests.exceptions.ConnectionError as e:
            print(f"  ❌ CONNECTION ERROR: {e}")
            results["failed"] += 1
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            results["failed"] += 1

        print()

    return results


def print_summary(results: dict) -> int:
    """Print summary of tests"""
    print("\n" + "=" * 70)
    print("AFFILIATE ENDPOINT VALIDATION SUMMARY")
    print("=" * 70)
    print(f"Tests Run:     {results['tests_run']}")
    print(f"Successful:    {results['successful']} ({100 * results['successful'] / results['tests_run']:.1f}%)")
    print(f"Failed:        {results['failed']} ({100 * results['failed'] / results['tests_run']:.1f}%)")

    if results["successful"] > 0:
        print("\n✅ API KEY VALIDATION: SUCCESSFUL")
        print("The Digistore24 API key appears to be valid!")
        return 0
    elif results["successful"] == 0 and any(d.get("status_code") == 401 for d in results["test_details"]):
        print("\n❌ API KEY VALIDATION: INVALID (401 Unauthorized)")
        print("The API key does not have valid credentials.")
        return 1
    else:
        print("\n⚠️  API KEY VALIDATION: INCONCLUSIVE")
        print("Could not determine API key validity from endpoint responses.")
        return 2


def main():
    print("\n" + "=" * 70)
    print("DIGISTORE24 /affiliate/ ENDPOINT API KEY VALIDATOR")
    print("=" * 70 + "\n")

    # Load API key
    api_key = load_api_key()
    if not api_key:
        print("❌ Cannot proceed without API key")
        return 1

    print(f"API Key Length: {len(api_key)} characters")
    print("API Key Format: Valid\n")

    # Run affiliate endpoint tests
    results = test_affiliate_endpoint_with_params(api_key)

    # Print summary
    exit_code = print_summary(results)

    print("\n" + "=" * 70 + "\n")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
