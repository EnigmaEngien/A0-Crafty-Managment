"""API handler for the Crafty Manager dashboard.

Routes (auth/CSRF defaults kept):
  POST /api/plugins/crafty_manager/crafty

Actions:
  test_connection - validate settings, report permissions
  servers         - all servers with status/stats
  action          - start/stop/restart a server
  logs            - recent console lines
  command         - send a console command
"""
from __future__ import annotations

from helpers.api import ApiHandler, Request, Response
from usr.plugins.crafty_manager.helpers.crafty import CraftyError
from usr.plugins.crafty_manager.helpers.config import client_from_settings


class Crafty(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        action = str(input.get("action") or "").strip().lower()

        if action == "test_connection":
            try:
                client = client_from_settings()
            except CraftyError as exc:
                return {"ok": False, "error": str(exc)}
            report = client.check_connection()
            return {"ok": report.get("ok", False), "data": report}

        try:
            client = client_from_settings()
        except CraftyError as exc:
            return {"ok": False, "error": str(exc)}

        try:
            if action == "servers":
                servers = client.all_stats()
                return {"ok": True, "data": {"servers": servers}}

            if action == "action":
                server_id = str(input.get("server_id") or "").strip()
                act = str(input.get("server_action") or "").strip().lower()
                if not server_id:
                    return {"ok": False, "error": "server_id is required."}
                out = client.action(server_id, act)
                return {"ok": True, "data": {"result": out, "action": act}}

            if action == "logs":
                server_id = str(input.get("server_id") or "").strip()
                try:
                    lines = int(input.get("lines") or 100)
                except (TypeError, ValueError):
                    lines = 100
                lines = max(1, min(lines, 500))
                if not server_id:
                    return {"ok": False, "error": "server_id is required."}
                log_lines = client.logs(server_id, lines=lines)
                return {"ok": True, "data": {"lines": log_lines}}

            if action == "command":
                server_id = str(input.get("server_id") or "").strip()
                command = str(input.get("command") or "").strip()
                if not server_id or not command:
                    return {"ok": False, "error": "server_id and command are required."}
                out = client.send_command(server_id, command)
                return {"ok": True, "data": {"result": out}}

            return {"ok": False, "error": f"Unknown action: {action}"}
        except CraftyError as exc:
            return {"ok": False, "error": str(exc)}
        except Exception:
            return {"ok": False, "error": "Crafty request failed unexpectedly."}
