from __future__ import annotations

import asyncio

from helpers.tool import Tool, Response
from helpers.strings import truncate_text
from usr.plugins.crafty_manager.helpers.crafty import CraftyError
from usr.plugins.crafty_manager.helpers.config import client_from_settings


class CraftyConsole(Tool):
    """Interactive console access: select a server, send commands, read output."""

    async def execute(
        self,
        server: str = "",
        action: str = "",
        command: str = "",
        lines: int = 40,
        wait: float = 1.5,
        **kwargs,
    ) -> Response:
        action = str(action or "").strip().lower()
        if action not in ("send", "read", "run"):
            return Response(
                message="action must be one of: send, read, run "
                "(run = send, wait, then read the output).",
                break_loop=False,
            )

        server = str(server or "").strip()
        if not server:
            return Response(
                message="server (name or id) is required. Use crafty_status to list servers.",
                break_loop=False,
            )
        try:
            lines = max(5, min(int(lines or 40), 400))
        except (TypeError, ValueError):
            lines = 40
        try:
            wait = max(0.5, min(float(wait or 1.5), 10.0))
        except (TypeError, ValueError):
            wait = 1.5

        try:
            client = client_from_settings(agent=self.agent)
            server_id = self._resolve(client, server)
            if not server_id:
                return Response(
                    message=f"Server '{server}' not found among servers visible "
                    "to this API key.",
                    break_loop=False,
                )

            if action == "read":
                return self._report(server, [], client.logs(server_id, lines=lines), sent=None)

            command = str(command or "").strip()
            if not command:
                return Response(
                    message="command is required for action send/run.",
                    break_loop=False,
                )

            client.send_command(server_id, command)

            if action == "send":
                return Response(
                    message=f"Command sent to '{server}'. Use action read (or run) to see the result.",
                    break_loop=False,
                )

            # action == run: give the server a moment, then read the tail
            await asyncio.sleep(wait)
            return self._report(server, [command], client.logs(server_id, lines=lines), sent=command)

        except CraftyError as exc:
            return Response(message=f"Crafty error: {exc}", break_loop=False)

    @staticmethod
    def _resolve(client, server: str) -> str:
        for s in client.servers():
            if s.get("server_id") == server:
                return s["server_id"]
            if str(s.get("server_name", "")).lower() == server.lower():
                return s.get("server_id")
        return ""

    @staticmethod
    def _report(server: str, commands: list, log_lines: list, sent) -> Response:
        if commands:
            header = f"Console '{server}' - sent: {'; '.join(commands)}"
        else:
            header = f"Console '{server}' - recent output"
        tail = "\n".join(log_lines) if log_lines else "(no output)"
        return Response(
            message=truncate_text(f"{header}\n\n{tail}", 12000),
            break_loop=False,
        )
