import {el, node, request, loadState} from "./ui.js";
import {icon} from "./icons.js";
import {enableSound, unlock, play} from "./sounds.js";

const fields = [
    ["warning_threshold","Aviso al consumir (%)",1,100],
    ["economic_threshold","Modo económico (%)",1,100],
    ["pause_threshold","Pausa al consumir (%)",1,100],
    ["reserve_percent","Reserva de cuota (%)",0,50],
    ["max_age_seconds","Vigencia (segundos)",30,3600],
];
const names = {saving:"Ahorro máximo", balanced:"Equilibrado", performance:"Alto rendimiento",
    custom:"Personalizado"};
const form = el("budget-settings");
let state;
let saving = false;
for (const [id, title, min, max] of fields) {
    const label = node("label", title);
    const input = node("input");
    Object.assign(input, {id, type:"number", min, max, required:true});
    label.append(input);
    el("fields").append(label);
}
function theme(value) {
    document.documentElement.dataset.theme = el("appearance").value = value;
    icon(el("theme"), value === "dark" ? "sun" : "moon");
}

function display(data) {
    state = data;
    theme(data.theme);
    el("sounds").checked = data.sounds;
    enableSound(data.sounds);
    const focused = document.activeElement?.dataset.preset;
    el("efficiency").replaceChildren();
    for (const [id, name] of Object.entries(names)) {
        const choice = node("button", name, "secondary");
        const preset = data.presets[id];
        choice.append(node("small", preset ?
            "Aviso al " + preset.warning_threshold + "% · Reserva " + preset.reserve_percent + "%" :
            "Tus ajustes manuales"));
        choice.setAttribute("aria-pressed", String(data.efficiency === id));
        choice.dataset.preset = id;
        choice.onclick = () => save({efficiency:id});
        el("efficiency").append(choice);
        if (focused === id) choice.focus({preventScroll:true});
    }
    for (const [key] of fields) el(key).value = data.budget_settings[key];
}
async function save(value, advanced = false) {
    if (saving) return;
    saving = true;
    unlock();
    const panel = el("settings");
    panel.setAttribute("aria-busy", "true");
    try {
        if (advanced) {
            await request("/api/budget/settings", value);
            await loadState();
        } else {
            await loadState(await request("/api/preferences", value));
        }
        el("settings-status").textContent = "Preferencias guardadas.";
        if (value.sounds === undefined) play("confirm");
    } catch (error) {
        el("settings-status").textContent = error.message;
        el("sounds").checked = state?.sounds === true;
        play("error");
    } finally {
        panel.removeAttribute("aria-busy");
        saving = false;
    }
}
async function changeTheme(value) {
    try {
        await request("/api/theme", {theme:value});
        theme(value);
    } catch {
        el("appearance").value = document.documentElement.dataset.theme;
        el("global-error").hidden = false;
        el("global-error").textContent = "No se pudo guardar el tema.";
    }
}
el("appearance").onchange = event => changeTheme(event.target.value);
el("theme").onclick = () => changeTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
el("sounds").onchange = event => save({sounds:event.target.checked});
form.onsubmit = event => {
    event.preventDefault();
    save(Object.fromEntries(fields.map(([key]) => [key, el(key).valueAsNumber])), true);
};
document.addEventListener("nexus:state", event => display(event.detail));
