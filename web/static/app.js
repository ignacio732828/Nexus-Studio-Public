import {icon} from "./icons.js";
import {loadState} from "./ui.js";
import "./navigation.js";
import "./preferences.js";
import "./accounts.js";
import "./consumption.js";
import "./diagnostics.js";
import "./agents.js";
import "./chat.js";

for (const element of document.querySelectorAll("[data-icon]")) icon(element);
loadState();

// Live Reload stays scoped to static development assets served by this local backend.
let nexusVersion = null;
async function nexusWatch() {
    try {
        const response = await fetch("/api/dev/version", {cache: "no-store"});
        if (response.ok) {
            const data = await response.json();
            if (!data.enabled) return;
            if (nexusVersion !== null && nexusVersion !== data.version) { window.location.reload(); return; }
            nexusVersion = data.version;
        }
    } catch (_) { /* retry if the local server restarts */ }
    setTimeout(nexusWatch, 2000);
}
nexusWatch();
