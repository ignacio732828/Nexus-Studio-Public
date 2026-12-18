import {el, node, request, isCodex} from "./ui.js";
import {unlock, play} from "./sounds.js";

const provider = el("chat-provider");
const model = el("chat-model");
const prompt = el("chat-prompt");
const cancel = el("chat-cancel");
const status = el("chat-status");
const conversation = el("conversation");
let account;
let busy = false;
let operationId;

// Static, interleaved elliptical contours form the Nexus mark.
const silk = el("orb").querySelector("g");
for (let i = 0; i < 62; i++) {
    const ring = document.createElementNS(silk.namespaceURI, "ellipse");
    const angle = i * Math.PI / 62;
    ring.setAttribute("rx", 44 + 3 * Math.sin(6 * angle));
    ring.setAttribute("ry", 24 + 9 * Math.sin(4 * angle));
    ring.setAttribute("transform", "rotate(" + i * 180 / 62 + ")");
    silk.append(ring);
}

function controls() {
    const demo = provider.value === "synthetic";
    const catalog = demo ? [{id:"echo", name:"Eco local"}] :
        isCodex(account) && account.auth_state === "verified" ? account.models : [];
    const key = "nexus.model." + (account?.public_id || "synthetic");
    let previous;
    try { previous = localStorage.getItem(key); } catch { previous = null; }
    model.replaceChildren(...catalog.map(item => new Option(item.name || item.id, item.id)));
    if (!catalog.length) model.add(new Option("Sin catálogo verificado", ""));
    const defaultSelection = demo ? "echo" : null;
    if (catalog.length && !catalog.some(item => item.id === previous)) {
        model.insertBefore(new Option("Selecciona un modelo", ""), model.firstChild);
        model.value = defaultSelection || "";
    } else if (previous) model.value = previous;
    const selected = catalog.find(item => item.id === model.value);
    el("chat-send").disabled = busy || !demo || !selected;
    const reasoning = el("reasoning");
    reasoning.replaceChildren(new Option("Predeterminado", ""));
    for (const effort of selected?.reasoning_efforts || []) reasoning.add(new Option(effort, effort));
    reasoning.disabled = busy || !selected?.reasoning_efforts?.length;
    model.disabled = !catalog.length;
    el("picker").querySelector("span").textContent = demo ? "Eco local" :
        "Codex · " + (account?.name || "Cuenta activa") + " · " +
        (selected?.name || "Modelo sin seleccionar");
    el("availability").textContent = demo ? "El simulador devuelve tu texto sin enviarlo a un modelo." :
        "Ejecución real bloqueada. Los modelos detectados se muestran solo para consulta.";
    el("picker").disabled = el("new-chat").disabled = busy;
    el("chat-send").hidden = busy;
    cancel.hidden = !busy;
    cancel.disabled = !operationId;
    prompt.disabled = !demo;
    for (const button of document.querySelectorAll("[data-fill]")) button.disabled = busy || !demo;
    prompt.readOnly = busy;
    el("chat-budget").querySelector("span").textContent = demo ?
        "Simulación local · Sin consumo de créditos" : "Codex · Ejecución real bloqueada";
}
el("picker").onclick = () => el("models").showModal();
el("close-models").onclick = el("done-models").onclick = () => el("models").close();
provider.onchange = model.onchange = event => {
    status.textContent = "";
    if (event.target === model && model.value) {
        try { localStorage.setItem("nexus.model." + (account?.public_id || "synthetic"), model.value); } catch {}
    }
    controls();
};
document.addEventListener("nexus:state", event => {
    account = event.detail.identity.active;
    controls();
});
function showConversation(value) {
    el("welcome").hidden = el("suggestions").hidden = value;
    conversation.hidden = !value;
    el("chat").classList.toggle("talking", value);
}
document.addEventListener("nexus:new", () => {
    conversation.replaceChildren();
    prompt.value = status.textContent = "";
    showConversation(false);
    provider.value = "synthetic";
    controls();
    prompt.focus();
});
el("new-chat").onclick = () => document.dispatchEvent(new Event("nexus:new"));
for (const button of document.querySelectorAll("[data-fill]")) {
    button.onclick = () => {
        prompt.value = (button.dataset.fill + prompt.value).slice(0, prompt.maxLength);
        prompt.focus();
    };
}
prompt.onkeydown = event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        el("chat-form").requestSubmit();
    }
};
el("chat-form").onsubmit = async event => {
    event.preventDefault();
    if (busy || provider.value !== "synthetic") return;
    const text = prompt.value.trim();
    if (!text) {
        status.textContent = "Escribe una solicitud para continuar.";
        return;
    }
    unlock();
    busy = true;
    controls();
    status.textContent = "Comprobando condiciones…";
    try {
        let result = await request("/api/direct", {provider:provider.value, model:model.value, prompt:text});
        operationId = result.id;
        cancel.disabled = false;
        showConversation(true);
        conversation.append(node("p", text, "question"));
        conversation.scrollTop = conversation.scrollHeight;
        prompt.value = "";
        while (["checking", "running"].includes(result.state)) {
            if (!cancel.disabled) status.textContent = "Simulando solicitud…";
            await new Promise(resolve => setTimeout(resolve, 200));
            result = await request("/api/direct/" + operationId);
        }
        if (result.state === "completed" && result.simulated) {
            conversation.append(node("small", "Eco local · Simulación"), node("p", result.response, "answer"));
            conversation.scrollTop = conversation.scrollHeight;
            status.textContent = "";
            play("complete");
        } else if (result.state === "cancelled") {
            status.textContent = "Solicitud cancelada.";
        } else {
            throw new Error(result.error || "No se pudo completar la simulación.");
        }
    } catch (error) {
        status.textContent = error.message;
        play("error");
    } finally {
        busy = false;
        operationId = undefined;
        controls();
        if (!el("chat").hidden) prompt.focus();
    }
};
cancel.onclick = async () => {
    cancel.disabled = true;
    status.textContent = "Cancelando…";
    try {
        await request("/api/direct/" + operationId + "/cancel", {});
    } catch (error) {
        status.textContent = error.message;
        cancel.disabled = false;
    }
};
controls();
