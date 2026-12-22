from __future__ import annotations

from helpers.tool import Tool, Response
from usr.plugins.crafty_manager.helpers.crafty import CraftyError
from usr.plugins.crafty_manager.helpers.config import client_from_settings


class CraftyStatus(Tool):
    """List all Crafty servers with running state and basic stats."""

    async def execute(self, **kwargs) -> Response:
        try:
            client = client_from_settings(agent=self.agent)
            servers = client.all_stats()
        except CraftyError as exc:
            return Response(message=f"Crafty error: {exc}", break_loop=False)

        if not servers:
            return Response(
                message=(
                    "No servers visible to this API key. If you expected "
                    "servers, the key likely lacks permissions for them. "
                    "Use crafty_check for a permission report."
                ),
                break_loop=False,
            )

        lines = []
        for s in servers:
            state = "RUNNING" if s.get("running") else "STOPPED"
            players = s.get("players")
            players_s = str(players) if players is not None else "?"
            cpu = s.get("cpu")
            mem = s.get("mem")
            stats = f"cpu={cpu}% mem={mem}%" if cpu is not None else "stats n/a"
            if isinstance(s.get("stats_error"), str):
                stats = f"stats error: {s['stats_error']}"
            lines.append(
                f"- {s.get('server_name')} [{state}] port={s.get('port')} "
                f"players={players_s} {stats} (id={s.get('server_id')})"
            )
        return Response(message="\n".join(lines), break_loop=False)
