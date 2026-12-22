"""Plugin settings access for Crafty Manager."""
from __future__ import annotations

from helpers.plugins import get_plugin_config
from usr.plugins.crafty_manager.helpers.crafty import CraftyClient, CraftyError


def get_settings(agent=None) -> dict:
    cfg = get_plugin_config("crafty_manager", agent=agent) or {}
    return {
        "base_url": str(cfg.get("base_url") or "").strip(),
        "api_key": str(cfg.get("api_key") or "").strip(),
        "verify_tls": bool(cfg.get("verify_tls", False)),
    }


def client_from_settings(agent=None) -> CraftyClient:
    s = get_settings(agent=agent)
    return CraftyClient(
        base_url=s["base_url"],
        api_key=s["api_key"],
        verify_tls=s["verify_tls"],
    )
