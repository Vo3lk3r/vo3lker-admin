from types import SimpleNamespace
from unittest.mock import patch

import pytest

from src.connectors import api_services


def settings_stub(**overrides):
    defaults = {
        "youtube_api_key": None,
        "tiktok_access_token": None,
        "shopify_shop_url": "example.myshopify.com",
        "shopify_access_token": None,
        "meta_access_token": None,
        "meta_ad_account_id": "123456",
        "google_ads_developer_token": None,
        "google_ads_customer_id": "9876543210",
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


@pytest.mark.asyncio
async def test_youtube_upload_video_mock():
    with patch("src.connectors.api_services.settings", settings_stub()):
        connector = api_services.YouTubeConnector()
        result = await connector.upload_video("video.mp4", "Title", "Desc", tags=["tag1"])

    assert result["status"] == "mock_success"
    assert result["video_id"] == "mock_yt_12345"
    assert result["url"].endswith("mock_yt_12345")


@pytest.mark.asyncio
async def test_youtube_stats_mock():
    with patch("src.connectors.api_services.settings", settings_stub()):
        connector = api_services.YouTubeConnector()
        result = await connector.get_video_stats("vid123")

    assert result == {"views": 100, "likes": 10, "comments": 2}


@pytest.mark.asyncio
async def test_tiktok_post_video_mock():
    with patch("src.connectors.api_services.settings", settings_stub()):
        connector = api_services.TikTokConnector()
        result = await connector.post_video("https://example.com/video.mp4", "caption")

    assert result["status"] == "mock_success"
    assert result["publish_id"] == "mock_tt_67890"


@pytest.mark.asyncio
async def test_shopify_create_product_mock():
    with patch("src.connectors.api_services.settings", settings_stub()):
        connector = api_services.ShopifyConnector()
        result = await connector.create_product("Title", "Body", "Vendor", "Type")

    assert result["status"] == "mock_success"
    assert "example.myshopify.com/admin/products/" in result["admin_url"]


@pytest.mark.asyncio
async def test_shopify_metrics_mock():
    with patch("src.connectors.api_services.settings", settings_stub()):
        connector = api_services.ShopifyConnector()
        result = await connector.get_store_metrics()

    assert result["currency"] == "USD"
    assert result["order_count"] == 120


@pytest.mark.asyncio
async def test_meta_ads_create_campaign_mock():
    with patch("src.connectors.api_services.settings", settings_stub()):
        connector = api_services.MetaAdsConnector()
        result = await connector.create_campaign("Test Campaign")

    assert result["status"] == "mock_success"
    assert result["campaign_id"] == "mock_meta_camp_111"


@pytest.mark.asyncio
async def test_google_ads_create_campaign_mock():
    with patch("src.connectors.api_services.settings", settings_stub()):
        connector = api_services.GoogleAdsConnector()
        result = await connector.create_campaign("Test Campaign")

    assert result["status"] == "mock_success"
    assert "customers/9876543210" in result["campaign_resource_name"]


def test_connector_getters_return_instances():
    with patch("src.connectors.api_services.settings", settings_stub()):
        assert isinstance(api_services.get_youtube_connector(), api_services.YouTubeConnector)
        assert isinstance(api_services.get_tiktok_connector(), api_services.TikTokConnector)
        assert isinstance(api_services.get_shopify_connector(), api_services.ShopifyConnector)
        assert isinstance(api_services.get_meta_ads_connector(), api_services.MetaAdsConnector)
        assert isinstance(api_services.get_google_ads_connector(), api_services.GoogleAdsConnector)
