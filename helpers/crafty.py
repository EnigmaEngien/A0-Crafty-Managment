"""Crafty Controller API client with clear permission/error surfacing.

Session learnings encoded here:
- Bearer token (API key JWT) auth, base /api/v2 prefix
- API keys without full_access silently miss permission checks -> we surface
  which permission failed instead of a cryptic 403
- /servers returns the key-visible servers only
- action endpoint: POST /servers/{id}/action/{start|stop|restart}
- stats endpoint: GET /servers/{id}/stats
- logs: GET /servers/{id}/logs returns {status, data: [...]} or empty data
- Crafty wraps payloads as {status: ok/error, data|error|error_data}
"""
from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass, field

DEFAULT_TIMEOUT = 12


class CraftyError(Exception):
    """User-actionable error with a clear message."""


def _describe_http_error(status: int, body: str) -> str:
    detail = ""
    try:
        parsed = json.loads(body)
        detail = str(parsed.get("error_data") or parsed.get("error") or "")
    except Exception:
        detail = (body or "")[:200]
    if status == 401:
        return (
            "Crafty rejected the API key (401). The key is wrong, expired or was "
            "rotated. Generate a new one in Crafty > Config > API Keys."
        )
    if status == 403:
        return (
            f"Crafty denied this request (403). The API key lacks permission for "
            f"this resource. Detail: {detail or 'missing permissions'}. Note: a "
            "key needs full access or explicit server+crafty permission bits; "
            "superuser alone is not enough."
        )
    if status == 404:
        return f"Crafty endpoint not found (404). {detail}".strip()
    if status == 405:
        return f"Wrong HTTP method for this Crafty endpoint (405). {detail}".strip()
    if status >= 500:
        return (
            f"Crafty internal error ({status}). Detail: {detail}".strip()
        )
    return f"Crafty HTTP {status}. {detail}".strip()


@dataclass
class CraftyClient:
    base_url: str
    api_key: str
    verify_tls: bool = False
    timeout: int = DEFAULT_TIMEOUT
    _last_status: int | None = field(default=None, repr=False)

    def __post_init__(self):
        if not self.base_url:
            raise CraftyError(
                "No Crafty base URL configured. Set it in plugin settings "
                "(e.g. https://10.21.0.6:8443)."
            )
        if not self.api_key:
            raise CraftyError(
                "No Crafty API key configured. Create one in Crafty > Config > "
                "API Keys and paste it into the plugin settings."
            )
        self.base_url = self.base_url.rstrip("/")

    def request(self, method, path, payload=None, timeout=None):
        url = f"{self.base_url}/api/v2{path}"
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method.upper())
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {self.api_key}")
        ctx = None
        if url.startswith("https"):
            ctx = ssl.create_default_context()
            if not self.verify_tls:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout, context=ctx) as resp:
                body = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            raise CraftyError(_describe_http_error(e.code, body)) from e
        except urllib.error.URLError as e:
            raise CraftyError(
                f"Cannot reach Crafty at {self.base_url}: {e.reason}. "
                "Check base URL, port and that Crafty is running."
            ) from e
        except TimeoutError as e:
            raise CraftyError(
                f"Crafty at {self.base_url} did not answer within {timeout or self.timeout}s."
            ) from e
        self._last_status = None
        if not body:
            return {}
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError as e:
            raise CraftyError(
                "Crafty returned non-JSON (wrong base URL? web page instead of API?)."
            ) from e
        if isinstance(parsed, dict) and parsed.get("status") == "error":
            raise CraftyError(
                f"Crafty error: {parsed.get('error')} - {parsed.get('error_data', '')}"
            )
        return parsed

    def whoami(self):
        out = self.request("GET", "/users/@me")
        return out.get("data", out)

    def servers(self):
        out = self.request("GET", "/servers")
        data = out.get("data", [])
        return data if isinstance(data, list) else []

    def server_stats(self, server_id):
        out = self.request("GET", f"/servers/{server_id}/stats")
        return out.get("data", {})

    def all_stats(self):
        result = []
        for srv in self.servers():
            sid = srv.get("server_id")
            entry = {
                "server_id": sid,
                "server_name": srv.get("server_name", "?"),
                "port": srv.get("server_port"),
                "type": srv.get("type"),
                "auto_start": srv.get("auto_start"),
            }
            try:
                st = self.server_stats(sid)
                entry.update({
                    "running": st.get("running", False),
                    "cpu": st.get("cpu_usage"),
                    "mem": st.get("mem_usage"),
                    "mem_percent": st.get("mem_percent"),
                    "players": st.get("online"),
                    "world_size": st.get("world_size"),
                })
            except CraftyError as e:
                entry["stats_error"] = str(e)
            result.append(entry)
        return result

    def action(self, server_id, action):
        if action not in ("start", "stop", "restart", "kill"):
            raise CraftyError(f"Unknown action '{action}'. Allowed: start, stop, restart, kill.")
        return self.request("POST", f"/servers/{server_id}/action/{action}", timeout=25)

    def logs(self, server_id, lines=100):
        out = self.request("GET", f"/servers/{server_id}/logs", timeout=20)
        data = out.get("data", [])
        if isinstance(data, dict):
            data = data.get("log", []) or []
        if not isinstance(data, list):
            data = [str(data)]
        return [str(x) for x in data[-lines:]]

    def send_command(self, server_id, command):
        """Send a console command.

        Crafty expects the command as the RAW request body (plain text), not
        wrapped in JSON - the stdin handler passes request.body straight to the
        server process. A JSON-wrapped command would be typed into the console
        literally ("Unknown command: {\"command\": ...}").
        """
        command = str(command).rstrip("\r\n")
        if not command:
            raise CraftyError("Command is empty.")
        return self.request_raw(
            "POST",
            f"/servers/{server_id}/stdin",
            body=command,
            timeout=20,
        )

    def request_raw(self, method, path, body, timeout=None):
        """Request with a plain-text body (used by the stdin endpoint)."""
        url = f"{self.base_url}/api/v2{path}"
        req = urllib.request.Request(url, data=body.encode("utf-8"), method=method.upper())
        req.add_header("Content-Type", "text/plain; charset=utf-8")
        req.add_header("Authorization", f"Bearer {self.api_key}")
        ctx = None
        if url.startswith("https"):
            ctx = ssl.create_default_context()
            if not self.verify_tls:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
        try:
            with urllib.request.urlopen(
                req, timeout=timeout or self.timeout, context=ctx
            ) as resp:
                body_text = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", "replace")
            raise CraftyError(_describe_http_error(e.code, err_body)) from e
        except urllib.error.URLError as e:
            raise CraftyError(
                f"Cannot reach Crafty at {self.base_url}: {e.reason}."
            ) from e
        if not body_text:
            return {}
        try:
            parsed = json.loads(body_text)
        except json.JSONDecodeError:
            return {"raw": body_text}
        if isinstance(parsed, dict) and parsed.get("status") == "error":
            raise CraftyError(
                f"Crafty error: {parsed.get('error')} - {parsed.get('error_data', '')}"
            )
        return parsed

    def check_connection(self):
        report = {"ok": False, "base_url": self.base_url}
        try:
            me = self.whoami()
            report["user"] = {"username": me.get("username"), "superuser": me.get("superuser")}
        except CraftyError as e:
            report["error"] = str(e)
            return report
        try:
            servers = self.servers()
            report["servers_visible"] = len(servers)
            report["servers"] = [
                {"server_id": s.get("server_id"), "server_name": s.get("server_name")}
                for s in servers
            ]
            report["ok"] = True
            probes = {}
            if servers:
                sid = servers[0].get("server_id")
                for name, fn in (("server_stats", lambda: self.server_stats(sid)), ("server_logs", lambda: self.logs(sid, lines=1))):
                    try:
                        fn()
                        probes[name] = True
                    except CraftyError as e:
                        probes[name] = str(e)
            report["probes"] = probes
        except CraftyError as e:
            report["servers_error"] = str(e)
        return report
