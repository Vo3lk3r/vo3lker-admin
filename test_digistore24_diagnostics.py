#!/usr/bin/env python3
"""
Digistore24 API Diagnostics
Discovers the actual API structure and validates the key
"""

import os
import sys

import requests


def diagnose_api_structure():
    """
    Diagnose the Digistore24 API structure by trying various endpoints.
    """

    print("=" * 70)
    print("🔍 DIGISTORE24 API STRUCTURE DIAGNOSTICS")
    print("=" * 70)

    api_key = os.environ.get("DIGISTORE24_API_KEY", "").strip()

    if not api_key:
        print("\n❌ No API key provided")
        return False

    print(f"\n📝 API Key: {api_key[:10]}...{api_key[-5:]}")
    print(f"   Length: {len(api_key)} chars")

    # Test 1: Check if domain is accessible
    print("\n🔍 Step 1: Testing domain accessibility")
    print("-" * 70)

    domains = ["https://www.digistore24.com", "https://digistore24.com", "https://api.digistore24.com"]

    accessible_domains = []
    for domain in domains:
        try:
            resp = requests.head(domain, timeout=5, allow_redirects=False)
            print(f"  {domain}: {resp.status_code}")
            if resp.status_code < 500:
                accessible_domains.append(domain)
        except Exception as e:
            print(f"  {domain}: ERROR ({str(e)[:30]})")

    if not accessible_domains:
        print("\n❌ No accessible domains found")
        print("   Check your internet connection")
        return False

    print(f"\n✅ {len(accessible_domains)} domain(s) accessible")

    # Test 2: Try different API paths
    print("\n🔍 Step 2: Discovering API endpoints")
    print("-" * 70)

    base_url = accessible_domains[0]

    # Common API path patterns
    api_paths = [
        "/api/",
        "/api/v1/",
        "/api/v2/",
        "/rest/api/",
        "/rest/",
        "/v1/",
        "/affiliate/",
        "/partner/",
        "/merchant/",
        "/cgi-bin/",
    ]

    print(f"  Testing against: {base_url}")

    found_endpoints = []
    for path in api_paths:
        url = f"{base_url}{path}"
        try:
            resp = requests.get(url, params={"api_key": api_key}, timeout=5, allow_redirects=False)

            # 404 means endpoint exists but returns not found
            # 200-299 means endpoint exists and responds
            # 401/403 means authentication/authorization issue

            if resp.status_code != 404:
                print(f"  {path}: {resp.status_code} ✓")
                found_endpoints.append((path, resp.status_code))
            else:
                print(f"  {path}: 404")

        except Exception:
            print(f"  {path}: ERROR")

    if found_endpoints:
        print("\n✅ Found potential API endpoints:")
        for path, status in found_endpoints:
            print(f"   - {path} (Status: {status})")

    # Test 3: Try specific resource names
    print("\n🔍 Step 3: Testing resource endpoints")
    print("-" * 70)

    resources = ["account", "user", "profile", "sales", "earnings", "products", "stats", "dashboard", "info"]

    working_endpoints = []
    for resource in resources:
        url = f"{base_url}/api/{resource}"
        try:
            resp = requests.get(url, params={"api_key": api_key}, timeout=5, allow_redirects=False)

            status = resp.status_code

            if status == 200:
                print(f"  /{resource}: {status} ✅")
                working_endpoints.append(resource)
            elif status == 401:
                print(f"  /{resource}: {status} (Invalid key)")
            elif status == 403:
                print(f"  /{resource}: {status} (Forbidden)")
            elif status != 404:
                print(f"  /{resource}: {status}")

        except Exception:
            pass

    # Test 4: Try query string variations
    print("\n🔍 Step 4: Testing authentication methods")
    print("-" * 70)

    auth_methods = [
        ("Query param (api_key)", {"api_key": api_key}),
        ("Query param (key)", {"key": api_key}),
        ("Query param (token)", {"token": api_key}),
        ("Header Authorization Bearer", {"Authorization": f"Bearer {api_key}"}),
        ("Header X-API-Key", {"X-API-Key": api_key}),
    ]

    url = f"{base_url}/api/account"

    for auth_name, auth_data in auth_methods:
        try:
            if "Query" in auth_name:
                resp = requests.get(url, params=auth_data, timeout=5)
            else:
                resp = requests.get(url, headers=auth_data, timeout=5)

            if resp.status_code == 200:
                print(f"  {auth_name}: {resp.status_code} ✅")
            elif resp.status_code in [401, 403] or resp.status_code != 404:
                print(f"  {auth_name}: {resp.status_code}")

        except Exception:
            pass

    # Test 5: Direct validation endpoint
    print("\n🔍 Step 5: Attempting direct validation")
    print("-" * 70)

    # Try to access a validation endpoint directly
    validation_urls = [
        f"{base_url}/api/verify?api_key={api_key}",
        f"{base_url}/api/validate?api_key={api_key}",
        f"{base_url}/api/check?api_key={api_key}",
    ]

    for url in validation_urls:
        try:
            resp = requests.get(url, timeout=5, allow_redirects=False)
            if resp.status_code == 200:
                print("✅ Found validation endpoint")
                print(f"   Response: {resp.text[:100]}")
                return True
        except:
            pass

    print("\n" + "=" * 70)
    print("📊 DIAGNOSTIC SUMMARY")
    print("=" * 70)

    print(f"\n✅ Accessible domains: {len(accessible_domains)}")
    print(f"⚠️  Found API endpoints: {len(found_endpoints)} (non-404)")
    print(f"✅ Working resources: {len(working_endpoints)}")

    if working_endpoints:
        print(f"\nWorking endpoints: {', '.join(working_endpoints)}")
        return True
    elif found_endpoints or accessible_domains:
        print("\n⚠️  API structure found but key validation inconclusive")
        print("   Try:")
        print("   - Checking Digistore24 dashboard for API key generation")
        print("   - Verifying API key hasn't expired")
        print("   - Checking API key permissions")
        return None
    else:
        print("\n❌ Could not discover Digistore24 API")
        print("   The API may be unavailable or the domain is blocked")
        return False


def main():
    result = diagnose_api_structure()

    if result is True:
        print("\n✅ Validation SUCCESSFUL")
        return 0
    elif result is None:
        print("\n⚠️  Validation INCONCLUSIVE")
        return 2
    else:
        print("\n❌ Validation FAILED")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
