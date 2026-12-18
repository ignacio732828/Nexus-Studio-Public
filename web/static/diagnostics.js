import {el, request} from "./ui.js";

let report;
document.addEventListener("nexus:state", event => {
    const active = event.detail.identity.active;
    el("diagnose-provider").hidden = !active ||
        !["openai_codex", "openai", "codex"].includes(active.provider);
});

el("diagnose").onclick = async () => {
    const button = el("diagnose");
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    el("diagnostic-result").textContent = "Comprobando Nexus en este equipo…";
    try {
        report = await request("/api/diagnostics", {});
        el("diagnostic-result").textContent = report.checks.map(check =>
            [check.status.toUpperCase(), check.name,
             check.module ? "(" + check.module + ")" : "",
             check.latency_ms == null ? "" : check.latency_ms + " ms",
             check.detail].filter(Boolean).join(" · ")).join("\n");
        el("copy-diagnostic").hidden = false;
    } catch (error) {
        el("diagnostic-result").textContent = error.message;
    } finally {
        button.disabled = false;
        button.removeAttribute("aria-busy");
    }
};
el("copy-diagnostic").onclick = async () => {
    if (!report) return;
    const text = JSON.stringify(report, null, 2);
    try {
        await navigator.clipboard.writeText(text);
    } catch {
        const file = new Blob([text], {type:"application/json"});
        const link = document.createElement("a");
        link.href = URL.createObjectURL(file);
        link.download = "nexus-diagnostico.json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 0);
    }
    el("settings-status").textContent = "Informe sanitizado copiado o descargado.";
};

el("diagnose-provider").onclick = async () => {
    const button = el("diagnose-provider");
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    el("diagnostic-result").textContent = "Consultando el proveedor oficial…";
    try {
        const result = await request("/api/diagnostics", {provider:"openai_codex"});
        el("diagnostic-result").textContent = "APROBADO · Sesión oficial verificada · " +
            new Date(result.observed_at).toLocaleString();
    } catch (error) {
        el("diagnostic-result").textContent = "FALLIDO · " + error.message;
    } finally {
        button.disabled = false;
        button.removeAttribute("aria-busy");
    }
};
