"""Lifecycle hooks for Crafty Manager.

The plugin uses only the Python standard library (urllib, ssl, json) inside the
framework runtime, so there are no dependencies to install and no background
processes to stop. Settings (base URL, API key) are user data stored through
the plugin config and deliberately survive plugin removal.
"""

from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path

PLUGIN_PACKAGE = "usr.plugins.crafty_manager"


def install() -> None:
    """No external dependencies; clear stale bytecode. Safe to rerun."""
    _clear_plugin_bytecode()
    _clear_loaded_modules()


def pre_update() -> None:
    _clear_loaded_modules()


def uninstall() -> None:
    """Release imported modules; keep user settings for reinstall."""
    _clear_loaded_modules()


def _clear_loaded_modules() -> None:
    for module_name in list(sys.modules):
        if module_name == PLUGIN_PACKAGE or module_name.startswith(f"{PLUGIN_PACKAGE}."):
            sys.modules.pop(module_name, None)
    importlib.invalidate_caches()


def _clear_plugin_bytecode() -> None:
    root = Path(__file__).resolve().parent
    for cache_dir in root.rglob("__pycache__"):
        shutil.rmtree(cache_dir, ignore_errors=True)
