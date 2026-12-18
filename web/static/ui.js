export const el = id => document.getElementById(id);
export function node(tag, text, style) {
    const element = document.createElement(tag);
    if (text != null) element.textContent = text;
    if (style) element.className = style;
    return element;
}

export async function request(path, body) {
    const response = await fetch(path, body === undefined ? {cache: "no-store"} : {
        method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "No se pudo completar la operación.");
    return data;
}

export const isCodex = profile => ["openai_codex","openai","codex"].includes(profile?.provider);
export const dateText = stamp => stamp && Number.isFinite(new Date(stamp).getTime())
    ? new Date(stamp).toLocaleString("es", {dateStyle:"medium", timeStyle:"short"}) : "No disponible";

let revision = 0;
export async function loadState(value) {
    const current = ++revision;
    try {
        const state = value ?? await request("/api/state");
        if (current !== revision) return;
        el("global-error").hidden = true;
        document.dispatchEvent(new CustomEvent("nexus:state", {detail:state}));
    } catch {
        el("global-error").textContent = "No se pudo leer el estado de Nexus. Comprueba el servidor local y recarga la página.";
        el("global-error").hidden = false;
    }
}
