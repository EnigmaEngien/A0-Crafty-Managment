import { createStore } from "/js/AlpineStore.js";
import { callJsonApi } from "/js/api.js";
import {
  toastFrontendSuccess,
  toastFrontendError,
} from "/components/notifications/notification-store.js";

export const store = createStore("craftyManagerConfig", {
  testing: false,
  result: null,
  showKey: false,

  async test() {
    this.testing = true;
    this.result = null;
    try {
      const response = await callJsonApi("/plugins/crafty_manager/crafty", {
        action: "test_connection",
      });
      this.result = response?.data || null;
      if (response?.ok) {
        toastFrontendSuccess(
          `Connected as ${this.result?.user?.username || "?"} - ${this.result?.servers_visible ?? 0} servers visible`,
          "Crafty Manager",
        );
      } else {
        toastFrontendError(response?.error || "Connection failed", "Crafty Manager");
      }
    } catch (error) {
      this.result = { ok: false, error: error?.message || String(error) };
      toastFrontendError(this.result.error, "Crafty Manager");
    } finally {
      this.testing = false;
    }
  },
});
