# Crafty Manager (Agent Zero Plugin)

Manage a [Crafty Controller](https://craftycontrol.com) game server host from
Agent Zero: connection check with permission report, server dashboard with
start/stop/restart, and a live console.

## Setup

1. Install the plugin.
2. Open the plugin settings (Settings > External > Crafty Manager):
   - **Base URL**: full Crafty URL incl. `https://` and port (e.g. `https://192.168.1.10:8443`)
   - **API key**: create in Crafty under *Config > API Keys* (JWT bearer token)
   - **Verify TLS**: keep off for self-signed certificates
3. Open the **Crafty** panel in the right canvas and press **Test**. The plugin
   reports the connected user, visible servers and per-resource permission probes.

## Agent tools

| Tool | Purpose |
|---|---|
| `crafty_status` | List all servers with running state, players, cpu/mem |
| `crafty_action` | Start/stop/restart a server by name or id |
| `crafty_logs` | Read recent console output (diagnose startup failures) |
| `crafty_check` | Connection + permission report for the API key |
| `crafty_console` | Interactive console: send commands, read output (run/send/read) |

## Permission notes (learned the hard way)

- Crafty API keys carry their own permission bits. A key from a superuser
  account without **full access** will see 403s even though the user is
  superuser - the account flag alone is not inherited by the key.
- The plugin surfaces these 403s as actionable messages instead of raw errors.

## Live console

The panel's console view shows the last 200 log lines and can send commands to
the server stdin (needs the key's commands permission).

## Files

- `helpers/crafty.py` - API client (stdlib only), error translation
- `api/crafty.py` - dashboard backend (test_connection, servers, action, logs, command)
- `tools/` - agent tools with `prompts/agent.system.tool.crafty_*.md` contracts
- `webui/` - Alpine store + panel (store-gate pattern, toast notifications)
- `extensions/webui/surfaces_register/` - registers the right-canvas surface

## Testing

`tests/` contains offline unit tests for the error-translation and config
loading paths. Live testing happens against a real Crafty instance.
