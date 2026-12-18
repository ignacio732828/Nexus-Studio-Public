import {el, isCodex, node, request, loadState, dateText} from "./ui.js";
import {play, unlock} from "./sounds.js";

const list = el("account-list");
const status = el("identity-status");
const form = el("profile-form");
const add = el("add-profile");
let busy = false;

async function change(path, body) {
    if (busy) return;
    unlock();
    busy = true;
    status.textContent = body.action === "connect" ? "Buscando una sesión oficial…" : "Actualizando…";
    list.inert = form.inert = true;
    try {
        const result = await request("/api/identity/profiles" + path, body);
        await loadState();
        status.textContent = result.message || "Cambios guardados.";
        if (!path) {
            form.reset();
            form.hidden = true;
        }
        play("confirm");
    } catch (error) {
        await loadState();
        status.textContent = error.message;
        play("error");
    } finally {
        list.inert = form.inert = busy = false;
    }
}

function profileCard(profile) {
    const card = node("article", null, "card");
    const verified = profile.auth_state === "verified";
    const codex = isCodex(profile);
    const title = node("div", null, "split");
    title.append(node("h3", profile.name));
    if (profile.active) title.append(node("span", "Seleccionada", "badge"));
    const state = verified ? "Conectada" : profile.auth_state === "expired" ?
        "Conexión por verificar" : "Perfil registrado";
    const provider = codex ? "OpenAI Codex" : profile.provider === "local" ? "Modelos locales" : "Google Gemini";
    const detail = node("p", provider + " · " + state + (codex ? "" : " · Integración pendiente"));
    if (verified) detail.className = "connected";
    const actions = node("div", null, "actions");
    const more = node("details");
    more.append(node("summary", "Detalles y opciones"));
    if (verified && profile.identity_label) more.append(node("p", profile.identity_label));
    more.append(node("p", "Última verificación · " + dateText(profile.last_verified)));
    if (profile.last_error) more.append(node("p", profile.last_error));
    if (verified) {
        more.append(node("p", "Capacidades · " + (profile.capabilities.join(", ") || "Sin datos")));
        more.append(node("p", "Modelos · " + (profile.models.map(m => m.name || m.id).join(", ") || "Sin datos")));
    }
    const options = node("div", null, "actions");
    function action(container, label, key, style = "secondary") {
        const button = node("button", label, style);
        button.onclick = () => {
            const body = {action:key};
            if (key === "rename") {
                body.name = window.prompt("Nombre del perfil", profile.name)?.trim();
                if (!body.name) return;
            }
            if (key === "disconnect" && !window.confirm("¿Cerrar la sesión oficial compartida de Codex en este equipo?")) return;
            change("/" + encodeURIComponent(profile.public_id), body);
        };
        container.append(button);
    }
    if (codex && !verified) action(actions, "Conectar", "connect", "");
    if (!profile.active) action(actions, "Seleccionar cuenta", "select");
    if (codex && verified) {
        action(actions, "Actualizar conexión", "verify");
        action(actions, "Desconectar", "disconnect");
    }
    action(options, "Renombrar", "rename");
    if (profile.auth_state === "pending" && !profile.external_id && !profile.has_budget_history) {
        action(options, "Archivar", "archive");
    }
    more.append(options);
    card.append(title, detail, actions, more);
    return card;
}

add.onclick = () => {
    form.hidden = !form.hidden;
    if (!form.hidden) el("profile-name").focus();
};
form.onsubmit = event => {
    event.preventDefault();
    change("", {provider:el("provider-select").value, name:el("profile-name").value.trim()});
};
document.addEventListener("nexus:state", ({detail:{identity}}) => {
    const {active, profiles, providers} = identity;
    el("profile-info").textContent = active ? (active.auth_state === "verified" ? "Conectada · " : "Perfil · ") + active.name : "Sin cuenta activa";
    if (!el("provider-select").length) {
        for (const item of providers) el("provider-select").add(new Option(item.name, item.id));
    }
    list.replaceChildren(...profiles.map(profileCard));
});
