import {el} from "./ui.js";

const mobile = matchMedia("(max-width:780px)");
const links = [...document.querySelectorAll("nav a")];

function sidebar(open) {
    document.body.classList.toggle("collapsed", !open && !mobile.matches);
    document.body.classList.toggle("open", open && mobile.matches);
    el("scrim").hidden = !open || !mobile.matches;
    document.querySelector("main").inert = !el("scrim").hidden;
    if (open) el("collapse").focus();
    else el("expand").focus();
}
el("collapse").onclick = el("scrim").onclick = () => sidebar(false);
el("expand").onclick = () => sidebar(true);
mobile.onchange = () => sidebar(!mobile.matches);
document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !el("scrim").hidden) sidebar(false);
    if (event.ctrlKey && event.key.toLowerCase() === "k" && !el("models").open) {
        event.preventDefault();
        el("new-mission").click();
    }
});

function navigate() {
    const target = !location.hash || location.hash === "#workspace" ? "#overview" : location.hash;
    const active = links.find(link => link.hash === target) || links[0];
    document.body.classList.toggle("chat-hidden", active.hash !== "#chat");
    if (mobile.matches) sidebar(false);
    links.forEach(link => link.removeAttribute("aria-current"));
    active.setAttribute("aria-current", "page");
    for (const view of document.querySelectorAll(".view")) view.hidden = "#" + view.id !== active.hash;
    const title = active.id === "profile" ? "Mis cuentas" : active.textContent;
    el("page-title").textContent = title;
    document.title = title + " · Nexus Studio";
    document.querySelector("main").scrollTop = 0;
    el("page-title").focus({preventScroll:true});
}
document.addEventListener("click", event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (link.hash !== location.hash) history.pushState(null, "", link.hash);
    navigate();
});
window.addEventListener("hashchange", navigate);
navigate();

el("new-mission").onclick = () => {
    if (location.hash !== "#missions") history.pushState(null, "", "#missions");
    navigate();
    document.dispatchEvent(new Event("nexus:new-mission"));
};
