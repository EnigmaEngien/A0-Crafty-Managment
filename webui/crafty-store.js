import { createStore } from "/js/AlpineStore.js";
import { callJsonApi } from "/js/api.js";
import {
  toastFrontendError,
  toastFrontendSuccess,
} from "/components/notifications/notification-store.js";

const API_PATH = "/plugins/crafty_manager/crafty";
const TITLE = "Crafty Manager";

function escapeHtml(value) {
  return String(value).replace(/[&<>"\']/g, (c) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[c]);
}

function notify(method, message) {
  Promise.resolve(method(escapeHtml(message), TITLE)).catch(() => {});
}

export const store = createStore("craftyManager", {
  connection: null,
  checking: false,
  servers: [],
  loadingServers: false,
  actionBusy: {},
  logsFor: "",
  logLines: [],
  loadingLogs: false,
  commandText: "",
  sendingCommand: false,
  _refreshTimer: null,

  get summary() {
    const servers = this.servers || [];
    return {
      total: servers.length,
      running: servers.filter((s) => s.running).length,
      players: servers.reduce((acc, s) => acc + (Number(s.players) || 0), 0),
    };
  },

  worldSizeText(server) {
    const ws = server?.world_size;
    if (!ws) return "";
    if (typeof ws === "number") {
      return ws > 1e9 ? `${(ws / 1e9).toFixed(1)} GB` : `${Math.round(ws / 1e6)} MB`;
    }
    return String(ws);
  },

  get anyBusy() {
    return this.checking || this.loadingServers || Object.keys(this.actionBusy).length > 0;
  },

  async testConnection() {
    this.checking = true;
    this.connection = null;
    try {
      const response = await callJsonApi(API_PATH, { action: "test_connection" });
      this.connection = response?.data || null;
      if (response?.ok) {
        const user = this.connection?.user?.username || "?";
        const count = this.connection?.servers_visible ?? 0;
        notify(toastFrontendSuccess, `Connected as ${user}, ${count} server(s) visible`);
      } else {
        notify(toastFrontendError, response?.error || "Connection failed");
      }
    } catch (error) {
      this.connection = { ok: false, error: String(error?.message || error) };
      notify(toastFrontendError, error?.message || "Connection failed");
    } finally {
      this.checking = false;
    }
  },

  async loadServers(silent = false) {
    if (!silent) this.loadingServers = true;
    try {
      const response = await callJsonApi(API_PATH, { action: "servers" });
      if (response?.ok) {
        this.servers = response?.data?.servers || [];
      } else if (!silent) {
        notify(toastFrontendError, response?.error || "Could not load servers");
      }
    } catch (error) {
      if (!silent) notify(toastFrontendError, error?.message || "Could not load servers");
    } finally {
      this.loadingServers = false;
    }
  },

  async doAction(serverId, serverName, action) {
    if (action !== "start") {
      const label = action === "restart" ? "restart" : "stop";
      if (!window.confirm(`${label} server "${serverName}"?`)) return;
    }
    this.actionBusy[serverId] = action;
    try {
      const response = await callJsonApi(API_PATH, {
        action: "action",
        server_id: serverId,
        server_action: action,
      });
      if (response?.ok) {
        notify(toastFrontendSuccess, `${action} sent to "${serverName}"`);
        setTimeout(() => this.loadServers(true), 2500);
      } else {
        notify(toastFrontendError, response?.error || `${action} failed`);
      }
    } catch (error) {
      notify(toastFrontendError, error?.message || `${action} failed`);
    } finally {
      delete this.actionBusy[serverId];
    }
  },

  async showLogs(serverId) {
    this.logsFor = serverId;
    this.logLines = [];
    this.loadingLogs = true;
    try {
      const response = await callJsonApi(API_PATH, {
        action: "logs",
        server_id: serverId,
        lines: 200,
      });
      if (response?.ok) {
        this.logLines = response?.data?.lines || [];
        requestAnimationFrame(() => {
          const out = document.querySelector(".crs-out");
          if (out) out.scrollTop = out.scrollHeight;
        });
      } else {
        notify(toastFrontendError, response?.error || "Could not load logs");
      }
    } catch (error) {
      notify(toastFrontendError, error?.message || "Could not load logs");
    } finally {
      this.loadingLogs = false;
    }
  },

  closeLogs() {
    this.logsFor = "";
    this.logLines = [];
    this.commandText = "";
  },

  async sendCommand() {
    const command = String(this.commandText || "").trim();
    if (!command || !this.logsFor) return;
    this.sendingCommand = true;
    try {
      const response = await callJsonApi(API_PATH, {
        action: "command",
        server_id: this.logsFor,
        command: command,
      });
      if (response?.ok) {
        this.commandText = "";
        setTimeout(() => this.showLogs(this.logsFor), 1200);
      } else {
        notify(toastFrontendError, response?.error || "Command failed");
      }
    } catch (error) {
      notify(toastFrontendError, error?.message || "Command failed");
    } finally {
      this.sendingCommand = false;
    }
  },

  startAutoRefresh() {
    this.stopAutoRefresh();
    this._refreshTimer = setInterval(() => {
      if (!this.anyBusy) this.loadServers(true);
    }, 15000);
  },

  stopAutoRefresh() {
    if (this._refreshTimer) {
      clearInterval(this._refreshTimer);
      this._refreshTimer = null;
    }
  },

  init() {},

  onOpen() {
    this.loadServers(true);
    this.startAutoRefresh();
    if (!this.connection) this.testConnection();
  },

  cleanup() {
    this.stopAutoRefresh();
  },
});
