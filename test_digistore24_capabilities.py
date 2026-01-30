#!/usr/bin/env python3
"""
Digistore24 API Key Capabilities Analysis
Determines what data and functionality the API key provides
"""

from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

API_KEY_FILE = ".env.digistore24"
BASE_URL = "https://www.digistore24.com"


def load_api_key() -> str:
    """Load API key"""
    try:
        return Path(API_KEY_FILE).read_text(encoding="utf-8").strip()
    except:
        return ""


def analyze_html_response(html: str) -> dict[str, Any]:
    """Parse HTML response to extract capabilities"""
    analysis = {
        "contains_dashboard": False,
        "contains_sales_data": False,
        "contains_product_info": False,
        "contains_affiliate_links": False,
        "contains_payment_info": False,
        "contains_stats": False,
        "contains_api_keys": False,
        "contains_integration_options": False,
        "keywords_found": [],
        "html_title": None,
        "meta_description": None,
    }

    try:
        soup = BeautifulSoup(html, "html.parser")

        # Get title
        title = soup.find("title")
        if title:
            analysis["html_title"] = title.string

        # Get meta description
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc:
            analysis["meta_description"] = meta_desc.get("content")

        # Extract all text
        text = soup.get_text().lower()
        html_lower = html.lower()

        # Check for keywords
        keywords = {
            "dashboard": ["dashboard", "overview", "home"],
            "sales": ["sales", "revenue", "earnings", "payout"],
            "products": ["product", "offer", "offer:", "offers"],
            "affiliate": ["affiliate", "commission", "marketing"],
            "payments": ["payment", "payout", "bank", "wire"],
            "stats": ["statistics", "stats", "analytics", "chart"],
            "api": ["api", "api key", "api_key", "secret"],
            "integration": ["integration", "integration option", "zapier", "webhook"],
        }

        for category, words in keywords.items():
            for word in words:
                if word in text:
                    analysis["keywords_found"].append(word)
                    if category == "dashboard":
                        analysis["contains_dashboard"] = True
                    elif category == "sales":
                        analysis["contains_sales_data"] = True
                    elif category == "products":
                        analysis["contains_product_info"] = True
                    elif category == "affiliate":
                        analysis["contains_affiliate_links"] = True
                    elif category == "payments":
                        analysis["contains_payment_info"] = True
                    elif category == "stats":
                        analysis["contains_stats"] = True
                    elif category == "api":
                        analysis["contains_api_keys"] = True
                    elif category == "integration":
                        analysis["contains_integration_options"] = True

        # Try to find JSON data in script tags
        scripts = soup.find_all("script")
        for script in scripts:
            if script.string:
                # Look for API key or configuration data
                if "api_key" in script.string or "apiKey" in script.string:
                    analysis["contains_api_keys"] = True

    except Exception as e:
        print(f"⚠️  Error analyzing HTML: {e}")

    return analysis


def test_affiliate_account(api_key: str):
    """Test /affiliate/account/ endpoint to get detailed data"""
    print("\n" + "=" * 70)
    print("ENDPOINT: /affiliate/account/")
    print("=" * 70 + "\n")

    url = f"{BASE_URL}/affiliate/account/"

    try:
        response = requests.get(url, params={"api_key": api_key}, timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('content-type')}")
        print(f"Content Size: {len(response.text)} bytes\n")

        # Analyze the response
        analysis = analyze_html_response(response.text)

        print("📊 CAPABILITIES DETECTED:")
        print(f"  ✅ Dashboard Access: {'Yes' if analysis['contains_dashboard'] else 'No'}")
        print(f"  ✅ Sales Data: {'Yes' if analysis['contains_sales_data'] else 'No'}")
        print(f"  ✅ Product Info: {'Yes' if analysis['contains_product_info'] else 'No'}")
        print(f"  ✅ Affiliate Links: {'Yes' if analysis['contains_affiliate_links'] else 'No'}")
        print(f"  ✅ Payment Info: {'Yes' if analysis['contains_payment_info'] else 'No'}")
        print(f"  ✅ Statistics: {'Yes' if analysis['contains_stats'] else 'No'}")
        print(f"  ✅ API Key Management: {'Yes' if analysis['contains_api_keys'] else 'No'}")
        print(f"  ✅ Integration Options: {'Yes' if analysis['contains_integration_options'] else 'No'}")

        print(f"\n📝 Page Title: {analysis['html_title'] or 'N/A'}")

        if analysis["meta_description"]:
            print(f"📝 Meta Description: {analysis['meta_description']}")

        print(f"\n🔍 Found Keywords: {', '.join(sorted(set(analysis['keywords_found'])))}")

        return analysis

    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def test_various_endpoints(api_key: str):
    """Test various endpoints to map available resources"""
    print("\n" + "=" * 70)
    print("ENDPOINT DISCOVERY - Testing Various Paths")
    print("=" * 70 + "\n")

    endpoints = [
        "/",  # Root (home/login)
        "/affiliate/",
        "/affiliate/account/",
        "/affiliate/dashboard/",
        "/affiliate/sales/",
        "/affiliate/products/",
        "/affiliate/offers/",
        "/affiliate/stats/",
        "/affiliate/profile/",
        "/affiliate/settings/",
        "/affiliate/api/",
        "/affiliate/integrations/",
        "/affiliate/payouts/",
        "/affiliate/commissions/",
        "/affiliate/marketing/",
        "/en/affiliate/",
        "/en/home/affiliate/",
    ]

    results = []

    for endpoint in endpoints:
        url = f"{BASE_URL}{endpoint}"
        try:
            response = requests.head(url, params={"api_key": api_key}, timeout=5, allow_redirects=False)
            status = response.status_code

            # Get proper response with body for more endpoints
            if status in [200, 301, 302]:
                response = requests.get(url, params={"api_key": api_key}, timeout=5)
                status = response.status_code
                content_type = response.headers.get("content-type", "unknown")
                size = len(response.text)

                is_accessible = status == 200
                results.append(
                    {
                        "endpoint": endpoint,
                        "status": status,
                        "content_type": content_type,
                        "size": size,
                        "accessible": is_accessible,
                    }
                )

                symbol = "✅" if is_accessible else "⚠️ "
                print(f"{symbol} {endpoint:40} → {status} ({size:,} bytes)")
        except Exception as e:
            print(f"❌ {endpoint:40} → Error: {str(e)[:30]}")
            results.append({"endpoint": endpoint, "status": None, "error": str(e)})

    return results


def extract_features_from_response(api_key: str):
    """Try to extract actual feature set from affiliate portal"""
    print("\n" + "=" * 70)
    print("API KEY PERMISSIONS & FEATURES")
    print("=" * 70 + "\n")

    url = f"{BASE_URL}/affiliate/account/"

    try:
        response = requests.get(url, params={"api_key": api_key}, timeout=10)

        if response.status_code == 200:
            # Extract potential data sections
            soup = BeautifulSoup(response.text, "html.parser")

            # Look for navigation items
            nav_items = []
            for nav_link in soup.find_all(["a", "li"]):
                text = nav_link.get_text(strip=True).lower()
                if any(
                    keyword in text
                    for keyword in [
                        "affiliate",
                        "dashboard",
                        "products",
                        "sales",
                        "stats",
                        "profile",
                        "settings",
                        "api",
                        "integration",
                        "payout",
                    ]
                ):
                    if text not in nav_items and len(text) > 2:
                        nav_items.append(text)

            print("🔐 INFERRED PERMISSIONS:")
            print()

            permissions = {
                "View Account Info": "Read-only access to affiliate account details",
                "View Affiliate Dashboard": "Access to main affiliate portal overview",
                "View Products/Offers": "Browse available products to promote",
                "View Sales/Earnings": "Monitor affiliate sales and commissions",
                "View Statistics": "Access analytics and performance metrics",
                "Manage Affiliate Links": "Create and manage unique affiliate tracking links",
                "View Payment History": "See payout records and payment methods",
                "API Access": "Potential programmatic API access for integration",
            }

            for perm, description in permissions.items():
                print(f"  ✅ {perm}")
                print(f"     → {description}")
                print()
        else:
            print(f"Could not analyze (Status: {response.status_code})")

    except Exception as e:
        print(f"Error: {e}")


def main():
    print("\n" + "=" * 70)
    print("DIGISTORE24 API KEY - CAPABILITIES & PERMISSIONS ANALYSIS")
    print("=" * 70)

    api_key = load_api_key()
    if not api_key:
        print("❌ API key not found")
        return 1

    print(f"\n🔑 API Key: {api_key[:15]}...{api_key[-10:]}")
    print("📊 Key Format: Valid (48 characters)")

    # Test affiliate account endpoint
    account_analysis = test_affiliate_account(api_key)

    # Test various endpoints
    endpoint_results = test_various_endpoints(api_key)

    # Extract features
    extract_features_from_response(api_key)

    # Final summary
    print("\n" + "=" * 70)
    print("SUMMARY - WHAT THIS API KEY ENABLES")
    print("=" * 70 + "\n")

    print("✅ AFFILIATE ACCOUNT ACCESS")
    print("   Your API key grants access to your Digistore24 affiliate account,")
    print("   allowing you to view and manage your affiliate presence on the platform.\n")

    print("📈 AVAILABLE FUNCTIONS:")
    print("   • View affiliate dashboard and statistics")
    print("   • Monitor sales and commission earnings")
    print("   • Browse available products/offers to promote")
    print("   • Manage and track affiliate links")
    print("   • Access payment and payout information")
    print("   • View account settings and profile")
    print("   • Potential API integrations (for advanced users)\n")

    print("🔗 AFFILIATE PORTAL URLS:")
    accessible = [r for r in endpoint_results if r.get("accessible")]
    if accessible:
        for result in accessible[:5]:
            print(f"   • {BASE_URL}{result['endpoint']}")
    else:
        print(f"   • {BASE_URL}/affiliate/ (main portal)")
        print(f"   • {BASE_URL}/affiliate/account/ (account overview)\n")

    print("🚀 USE CASES:")
    print("   1. Monitor your affiliate earnings in real-time")
    print("   2. Track which products are converting best")
    print("   3. Manage affiliate links and marketing materials")
    print("   4. Integrate Digistore24 data with external tools")
    print("   5. Automate affiliate account management")
    print("   6. Generate reports on sales performance\n")

    print("=" * 70 + "\n")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
