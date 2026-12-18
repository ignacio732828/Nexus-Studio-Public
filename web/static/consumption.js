import {el, node, dateText, loadState, request, isCodex} from "./ui.js";
import {play, unlock} from "./sounds.js";

const modes = {NORMAL:"Normal", OPTIMIZADO:"Optimizado", ECONOMICO:"Económico",
    "PAUSA PREVENTIVA":"Pausa preventiva"};
const percent = new Intl.NumberFormat("es", {maximumFractionDigits:2});
let state;
let received;
let failed = false;

function available(used) {
    return Number.isFinite(used) && used >= 0 && used <= 100 ? 100 - used : null;
}
function title(duration, index) {
    if (duration === 300) return "Límite de 5 horas";
    if (duration === 10080) return "Límite semanal";
    if (Number.isFinite(duration) && duration > 0) return "Límite de " + duration + " min";
    return "Límite " + index + " · Duración desconocida";
}
function showWindow(key, window, index) {
    const remaining = available(window.used_percent);
    const box = el(key + "-window");
    box.replaceChildren(node("h3", title(window.duration_minutes, index)));
    if (remaining === null) box.append(node("strong", "No disponible"));
    else {
        const bar = node("progress");
        bar.id = key;
        bar.max = 100;
        bar.value = remaining;
        bar.setAttribute("aria-label", title(window.duration_minutes, index) + " disponible");
        box.append(node("strong", percent.format(remaining) + "%"), node("span", "disponible"), bar);
    }
    const reset = window.resets_at;
    box.append(node("small", Number.isFinite(reset) && reset > 0 ?
        "Se restablece el " + dateText(reset * 1000) : "Restablecimiento sin confirmar"));
}

function tick() {
    if (!state) return;
    const data = state.budget;
    const age = Number.isFinite(data.age_seconds) ?
        data.age_seconds + Math.floor((Date.now() - received) / 1000) : null;
    const fresh = data.fresh && age !== null && age >= 0 && age <= state.budget_settings.max_age_seconds;
    const duration = age === null || age < 0 ? "" : age < 60 ? age + " s" :
        age < 3600 ? Math.floor(age / 60) + " min" : Math.floor(age / 3600) + " h";
    const historical = failed || state.identity.active?.auth_state !== "verified";
    const label = historical ? "Histórica" : fresh ? "Vigente" : "Desactualizada";
    el("last-updated").textContent = data.observed_at ?
        label + " · Última actualización " + dateText(data.observed_at) + (duration ? " · Hace " + duration : "")
        : "Sin lecturas registradas";
    el("mode").textContent = el("protection").textContent =
        fresh && !historical ? modes[data.mode] : "Pausa preventiva";
    el("budget-reason").textContent = failed ? "No se pudo actualizar. Se conserva la última lectura." :
        data.observed_at && !fresh ? "Actualiza el consumo para comprobar los límites actuales." :
        data.reason || "Selecciona una cuenta y actualiza su conexión.";
}

function historyRows() {
    const history = el("budget-history");
    const audit = el("decision-history");
    history.replaceChildren();
    audit.replaceChildren();
    for (const entry of state.budget_history) {
        const limits = entry.payload?.rateLimits;
        const summary = ["primary","secondary"].map((key, index) => {
            const raw = limits?.[key];
            const value = available(raw?.usedPercent);
            return title(raw?.windowDurationMins, index+1) + " · " +
                (value === null ? "Sin datos" : percent.format(value) + "% disponible");
        });
        const profile = state.identity.profiles.find(item => item.public_id === entry.profile_id);
        const row = node("div", null, "record");
        row.append(node("b", (profile?.name || entry.provider) + " · " + dateText(entry.observed_at)),
            node("small", summary.join(" / ")));
        history.append(row);
    }
    if (!history.children.length) history.append(node("p", "Sin lecturas anteriores."));
    for (const entry of state.budget_decisions) {
        const row = node("div", null, "record");
        row.append(node("b", entry.allowed ? "Condiciones cumplidas" : "Pausa preventiva"),
            node("small", entry.reason));
        audit.append(row);
    }
}

document.addEventListener("nexus:state", event => {
    state = event.detail;
    received = Date.now();
    failed = false;
    el("status").textContent = el("check-result").textContent = "";
    const active = state.identity.active;
    const data = state.budget;
    el("budget-account").textContent = active?.name || "Selecciona un perfil en Mis cuentas.";
    el("refresh").disabled = !isCodex(active);
    el("balance").textContent = data.balance_unlimited ? "Sin límite" : data.balance == null ?
        "No disponible" : Number(data.balance).toLocaleString("es", {maximumFractionDigits:2});
    el("reserve").textContent = "Reserva de cuota · " + data.reserve_percent + "%";
    showWindow("primary", data.windows.primary, 1);
    showWindow("secondary", data.windows.secondary, 2);
    tick();
    historyRows();
});
setInterval(tick, 1000);
el("refresh").onclick = async () => {
    unlock();
    el("refresh").disabled = true;
    el("status").textContent = "Consultando el consumo…";
    try {
        await loadState(await request("/api/budget/refresh", {}));
        el("status").textContent = "Consumo actualizado.";
    } catch (error) {
        await loadState();
        failed = true;
        tick();
        el("status").textContent = error.message;
        play("error");
    } finally {
        el("refresh").disabled = !isCodex(state?.identity.active);
    }
};
el("check-gate").onclick = async () => {
    try {
        const decision = await request("/api/authorization/check", {operation:"short"});
        await loadState();
        el("check-result").textContent = decision.reason;
    } catch (error) {
        el("check-result").textContent = error.message;
    }
};
