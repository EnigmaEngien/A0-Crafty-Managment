from __future__ import annotations

from helpers.tool import Tool, Response
from helpers.strings import truncate_text
from usr.plugins.crafty_manager.helpers.crafty import CraftyError
from usr.plugins.crafty_manager.helpers.config import client_from_settings


class CraftyLogs(Tool):
    """Read recent console output of a Crafty server."""

    async def execute(self, server: str = "", lines: int = 60, **kwargs) -> Response:
        server = str(server or "").strip()
        if not server:
            return Response(message="server (name or id) is required.", break_loop=False)
        try:
            lines = max(1, min(int(lines or 60), 500))
        except (TypeError, ValueError):
            lines = 60

        try:
            client = client_from_settings(agent=self.agent)
            server_id = CraftyLogs._resolve(client, server)
            if not server_id:
                return Response(
                    message=f"Server '{server}' not found among servers visible "
                    "to this API key.",
                    break_loop=False,
                )
            log_lines = client.logs(server_id, lines=lines)
        except CraftyError as exc:
            return Response(message=f"Crafty error: {exc}", break_loop=False)

        if not log_lines:
            return Response(
                message=f"No console output returned for '{server}'. "
                "The server may never have started (see crafty_status).",
                break_loop=False,
            )
        text = "\n".join(log_lines)
        return Response(message=truncate_text(text, 12000), break_loop=False)

    @staticmethod
    def _resolve(client, server: str) -> str:
        for s in client.servers():
            if s.get("server_id") == server:
                return s["server_id"]
            if str(s.get("server_name", "")).lower() == server.lower():
                return s.get("server_id")
        return ""
