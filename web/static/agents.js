import {el, node, request} from "./ui.js";

const ROLE_LABELS = {proposal:"Propuesta", critic:"Crítica", synthesis:"Síntesis"};
const ROLE_ORDER = ["proposal", "critic", "synthesis"];
let agents = [];
let loading = true;
let missionBusy = false;
let missionId = null;

function message(target, value, kind = "") {
    target.textContent = value;
    target.classList.toggle("error-text", kind === "error");
}

function agentCard(agent, editable = false) {
    const card = node("article", null, "agent-card");
    card.dataset.agentId = agent.id;
    card.append(node("span", ROLE_LABELS[agent.role] || "Rol local", "agent-role"));
    card.append(node("h3", agent.name));
    card.append(node("p", agent.instruction));
    card.append(node("small", "Proveedor · Simulación sintética", "agent-meta"));
    if (editable) {
        const edit = node("button", "Editar configuración", "secondary");
        edit.type = "button";
        edit.onclick = () => openEditor(agent);
        card.append(edit);
    }
    return card;
}

function renderCatalog() {
    const list = el("agent-list");
    list.replaceChildren(...agents.map(agent => agentCard(agent, true)));
    el("overview-agents").replaceChildren(...agents.slice(0, 4).map(agent => agentCard(agent)));
    el("agent-count").textContent = String(agents.length);
    for (const select of document.querySelectorAll("[data-role]")) {
        const role = select.dataset.role;
        const previous = select.value;
        const available = agents.filter(agent => agent.role === role);
        select.replaceChildren(...available.map(agent => new Option(agent.name, agent.id)));
        if (!available.length) select.add(new Option("Crea un agente para este rol", ""));
        select.value = available.some(agent => agent.id === previous) ? previous : available[0]?.id || "";
        select.disabled = loading || missionBusy || !available.length;
    }
    el("mission-run").disabled = loading || missionBusy || ROLE_ORDER.some(role =>
        !agents.some(agent => agent.role === role));
}

async function refreshAgents() {
    loading = true;
    renderCatalog();
    try {
        const result = await request("/api/agents");
        agents = result.agents;
        if (result.mode !== "synthetic") throw new Error("El catálogo local no está en modo sintético.");
        message(el("agent-status"), "Configuración guardada en este equipo.");
    } catch (error) {
        message(el("agent-status"), error.message || "No se pudieron cargar los agentes.", "error");
        message(el("mission-status"), "No se pudo cargar el equipo local.", "error");
    } finally {
        loading = false;
        renderCatalog();
    }
}

function openEditor(agent = null) {
    const form = el("agent-form");
    form.reset();
    el("agent-id").value = agent?.id || "";
    el("agent-name").value = agent?.name || "";
    el("agent-role").value = agent?.role || "proposal";
    el("agent-role").disabled = Boolean(agent);
    el("agent-instruction").value = agent?.instruction || "";
    el("agent-form-title").textContent = agent ? "Editar agente" : "Crear agente";
    el("agent-save").textContent = agent ? "Guardar cambios" : "Crear agente";
    form.hidden = false;
    el("agent-name").focus();
}

el("agent-create").onclick = () => openEditor();
el("agent-cancel").onclick = () => { el("agent-form").hidden = true; };
el("agent-form").onsubmit = async event => {
    event.preventDefault();
    const id = el("agent-id").value;
    const body = id ? {name:el("agent-name").value, instruction:el("agent-instruction").value} : {
        name:el("agent-name").value, role:el("agent-role").value,
        instruction:el("agent-instruction").value
    };
    el("agent-save").disabled = true;
    try {
        await request(id ? "/api/agents/" + encodeURIComponent(id) : "/api/agents", body);
        el("agent-form").hidden = true;
        await refreshAgents();
        message(el("agent-status"), id ? "Agente actualizado." : "Agente creado.");
    } catch (error) {
        message(el("agent-status"), error.message || "No se pudo guardar el agente.", "error");
    } finally {
        el("agent-save").disabled = false;
    }
};

function currentTeam() {
    return ROLE_ORDER.map(role => agents.find(agent => agent.id === el(`mission-${role}`).value));
}

function renderSteps(operation, team) {
    const contributions = operation.contributions || [];
    const cards = team.map((agent, index) => {
        const contribution = contributions[index];
        let state = contribution ? "completed" : "pending";
        let stateLabel = contribution ? "Completado · sintético" : "Pendiente";
        if (!contribution && operation.state === "running" && operation.current_step === index + 1) {
            state = "running";
            stateLabel = "En curso · sintético";
        } else if (!contribution && ["denied", "failed", "timed_out"].includes(operation.state)
                && operation.current_step === index + 1) {
            state = operation.state;
            stateLabel = operation.state === "denied" ? "Bloqueado" : "No completado";
        } else if (!contribution && operation.state === "cancelled" && operation.current_step === index + 1) {
            state = "cancelled";
            stateLabel = "Cancelado";
        }
        const card = node("article", null, "mission-step");
        card.dataset.state = state;
        const header = node("div", null, "step-header");
        const title = node("div");
        title.append(node("span", ROLE_LABELS[agent.role], "agent-role"), node("h3", agent.name));
        header.append(title, node("span", stateLabel, "step-state"));
        card.append(header);
        if (contribution) card.append(node("pre", contribution.text));
        return card;
    });
    el("mission-steps").replaceChildren(...cards);
}

function stateMessage(operation) {
    return ({
        checking:"Comprobando la admisión local…",
        running:`Coordinando etapa ${operation.current_step} de ${operation.step_limit}…`,
        completed:"Misión completada en modo sintético.",
        denied:"La misión se bloqueó por las condiciones de admisión.",
        failed:"La misión no pudo completarse.",
        cancelled:"Misión cancelada.",
        timed_out:"La misión superó el tiempo permitido."
    })[operation.state] || "Estado de misión desconocido.";
}

el("mission-form").onsubmit = async event => {
    event.preventDefault();
    if (missionBusy || loading) return;
    const team = currentTeam();
    if (team.some(agent => !agent)) {
        message(el("mission-status"), "Selecciona un agente para cada etapa.", "error");
        return;
    }
    const body = {objective:el("mission-objective").value,
                  agents:team.map(agent => agent.id)};
    missionBusy = true;
    renderCatalog();
    el("mission-result").hidden = true;
    el("mission-steps").replaceChildren();
    el("mission-cancel").hidden = false;
    el("mission-cancel").disabled = true;
    message(el("mission-status"), "Iniciando misión sintética…");
    try {
        let operation = await request("/api/missions", body);
        missionId = operation.id;
        el("mission-cancel").disabled = false;
        renderSteps(operation, team);
        while (["checking", "running"].includes(operation.state)) {
            message(el("mission-status"), stateMessage(operation));
            await new Promise(resolve => setTimeout(resolve, 80));
            operation = await request("/api/missions/" + encodeURIComponent(missionId));
            renderSteps(operation, team);
        }
        message(el("mission-status"), stateMessage(operation), operation.state === "completed" ? "" : "error");
        if (operation.state === "completed" && operation.simulated) {
            el("mission-answer").textContent = operation.response || "La misión terminó sin resultado.";
            el("mission-result").hidden = false;
        }
    } catch (error) {
        message(el("mission-status"), error.message || "No se pudo iniciar la misión.", "error");
    } finally {
        missionBusy = false;
        missionId = null;
        el("mission-cancel").hidden = true;
        el("mission-cancel").disabled = true;
        renderCatalog();
    }
};

el("mission-cancel").onclick = async () => {
    if (!missionId || el("mission-cancel").disabled) return;
    el("mission-cancel").disabled = true;
    message(el("mission-status"), "Cancelando misión…");
    try {
        await request("/api/missions/" + encodeURIComponent(missionId) + "/cancel", {});
    } catch (error) {
        message(el("mission-status"), error.message || "No se pudo cancelar la misión.", "error");
        el("mission-cancel").disabled = false;
    }
};

document.addEventListener("nexus:new-mission", () => {
    el("mission-objective").value = "";
    el("mission-steps").replaceChildren();
    el("mission-result").hidden = true;
    message(el("mission-status"), "");
    el("mission-objective").focus();
});

refreshAgents();
