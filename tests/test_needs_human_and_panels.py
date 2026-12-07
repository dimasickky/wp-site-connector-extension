"""Tests for SDK 6.18.1 needs_human auth contract and redesigned WP Site Connector panels."""
import pytest
from imperal_sdk.testing import MockContext

import app  # noqa: F401
import handlers_read
import handlers_wp_cli
import panels
import storage
from models import SiteIdParams, ListContentParams, ManagePluginParams


@pytest.mark.asyncio
async def test_unconnected_site_emits_needs_human():
    ctx = MockContext(user_id="user-1")
    res = await handlers_read.list_posts(ctx, ListContentParams(site_id="missing-site"))
    assert res.status == "error"
    assert res.error_code == "WP_SITE_NOT_CONNECTED"
    d = res.to_dict()
    assert d.get("needs_human") is not None
    assert d["needs_human"]["kind"] == "means"
    assert "WordPress" in d["needs_human"]["what"]


@pytest.mark.asyncio
async def test_wp_rest_401_maps_to_auth_expired_with_needs_human():
    ctx = MockContext(user_id="user-1")
    await storage.save_site_record(ctx, {
        "id": "demo-com", "name": "demo.com", "url": "https://demo.com",
        "username": "admin", "status": "connected",
    })
    await storage.set_credential(ctx, "demo-com", "bad-pass")
    ctx.http.mock_get("https://demo.com/wp-json/wp/v2/posts", {"code": "rest_forbidden"}, 401)
    res = await handlers_read.list_posts(ctx, ListContentParams(site_id="demo-com"))
    assert res.status == "error"
    assert res.error_code == "AUTH_EXPIRED"
    d = res.to_dict()
    assert d.get("needs_human") is not None
    assert d["needs_human"]["kind"] == "means"


@pytest.mark.asyncio
async def test_ssh_not_configured_emits_needs_human():
    ctx = MockContext(user_id="user-1")
    res = await handlers_wp_cli.manage_plugin(
        ctx, ManagePluginParams(site_id="demo-com", plugin="akismet", action="update")
    )
    assert res.status == "error"
    assert res.error_code == "WP_SSH_NOT_CONFIGURED"
    d = res.to_dict()
    assert d.get("needs_human") is not None
    assert d["needs_human"]["kind"] == "means"
    assert "SSH" in d["needs_human"]["what"]


@pytest.mark.asyncio
async def test_redesigned_sidebar_shows_onboarding_and_badges():
    empty_ctx = MockContext(user_id="user-empty")
    empty_tree = await panels.sidebar(empty_ctx)
    assert "Two ways to connect" in str(empty_tree.to_dict())

    ctx = MockContext(user_id="user-sites")
    await storage.save_site_record(ctx, {
        "id": "rest-site", "name": "rest.example", "url": "https://rest.example",
        "status": "connected", "pending_updates": 2, "ssh_host": "1.2.3.4",
    })
    await storage.save_site_record(ctx, {
        "id": "err-site", "name": "err.example", "url": "https://err.example",
        "status": "error",
    })
    tree = await panels.sidebar(ctx, active_site_id="rest-site")
    text = str(tree.to_dict())
    assert "Site needs attention" in text
    assert "2 upd" in text
    assert "Healthy" in text
