from __future__ import annotations

import json

from helpers.tool import Tool, Response
from usr.plugins.crafty_manager.helpers.crafty import CraftyError
from usr.plugins.crafty_manager.helpers.config import client_from_settings


class CraftyCheck(Tool):
    """Check the Crafty connection and report which permissions the key has."""

    async def execute(self, **kwargs) -> Response:
        try:
            client = client_from_settings(agent=self.agent)
        except CraftyError as exc:
            return Response(message=f"Configuration error: {exc}", break_loop=False)

        try:
            report = client.check_connection()
        except CraftyError as exc:
            return Response(message=f"Crafty error: {exc}", break_loop=False)

        return Response(message=json.dumps(report, indent=2), break_loop=False)
