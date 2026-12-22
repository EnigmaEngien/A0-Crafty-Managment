## crafty_console
interactive console access to a Crafty game server: select one of the consoles, send commands and read the output
- `crafty_console`: args `server` (server name or id), `action` (`run`|`send`|`read`), `command` (needed for send/run), optional `lines` (default 40, max 400) and `wait` (seconds to wait before reading after send, default 1.5)
- actions: `run` sends the command, waits, then returns the console tail with the result - this is the usual choice; `send` only fires the command; `read` only returns the recent output
- use it for things like `list`, `whitelist add <player>`, `say <text>`, `time set day`, `op <player>`, `/gamemode` changes or reading errors after an action
- destructive commands (ban, stop, world edits) only with explicit user confirmation
- a stopped server rejects commands; check crafty_status and start it first
