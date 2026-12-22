from __future__ import annotations

from helpers.tool import Tool, Response
from usr.plugins.crafty_manager.helpers.crafty import CraftyError
from usr.plugins.crafty_manager.helpers.config import client_from_settings


class CraftyAction(Tool):
    """Start, stop or restart a Crafty server by name or id."""

    async def execute(self, server: str = "", action: str = "", **kwargs) -> Response:
        action = str(action or "").strip().lower()
        if action not in ("start", "stop", "restart"):
            return Response(
                message="action must be one of: start, stop, restart.",
                break_loop=False,
            )
        server = str(server or "").strip()
        if not server:
            return Response(message="server (name or id) is required.", break_loop=False)

        try:
            client = client_from_settings(agent=self.agent)
            server_id = self._resolve(client, server)
            if not server_id:
                return Response(
                    message=f"Server '{server}' not found among servers visible "
                    "to this API key.",
                    break_loop=False,
                )
            client.action(server_id, action)
        except CraftyError as exc:
            return Response(message=f"Crafty error: {exc}", break_loop=False)

        return Response(
            message=f"Command '{action}' accepted for server '{server}'. "
            "Poll crafty_status to confirm the state change.",
            break_loop=False,
        )

    @staticmethod
    def _resolve(client, server: str) -> str:
        servers = client.servers()
        for s in servers:
            if s.get("server_id") == server:
                return s["server_id"]
            if str(s.get("server_name", "")).lower() == server.lower():
                return s.get("server_id")
        return ""
