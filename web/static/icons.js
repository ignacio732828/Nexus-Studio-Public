const paths = {
    sidebar: "M5 4H19Q21 4 21 6V18Q21 20 19 20H5Q3 20 3 18V6Q3 4 5 4ZM9 4V20",
    chat: "M21 11.5A9 8.5 0 0 1 8 19.1L3 21L4.6 16A9 8.5 0 1 1 21 11.5Z",
    work: "M5 7H19Q21 7 21 9V18Q21 20 19 20H5Q3 20 3 18V9Q3 7 5 7ZM9 7V4H15V7M3 12Q12 15 21 12M12 12V15",
    code: "M7 7L2 12L7 17M17 7L22 12L17 17M14 4L10 20",
    agents: "M5 7H19Q21 7 21 10V17Q21 20 18 20H6Q3 20 3 17V10Q3 7 5 7ZM12 7V3H9M8 12V14M16 12V14M1 12V15M23 12V15",
    terminal: "M5 4H19Q21 4 21 6V18Q21 20 19 20H5Q3 20 3 18V6Q3 4 5 4ZM7 9L10 12L7 15M13 15H17",
    grid: "M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z",
    workflow: "M6 4V10M6 10L18 17M6 10L18 6M18 4A2 2 0 1 1 18 8A2 2 0 0 1 18 4ZM6 2A2 2 0 1 1 6 6A2 2 0 0 1 6 2ZM18 15A2 2 0 1 1 18 19A2 2 0 0 1 18 15Z",
    chart: "M3 19V13M9 19V5M15 19V10M21 19V3",
    gear: "M9 4L10 2H14L15 4L18 6L20 6L22 10L20 12L22 15L20 18L17 18L15 20L14 22H10L9 20L6 18H4L2 15L4 12L2 9L4 6H7ZM16 12A4 4 0 1 1 8 12A4 4 0 1 1 16 12",
    person: "M16 8A4 4 0 1 1 8 8A4 4 0 1 1 16 8M4 21A8 7 0 0 1 20 21",
    plus: "M12 5V19M5 12H19", right: "M9 6L15 12L9 18", down: "M6 9L12 15L18 9",
    sun: "M17 12A5 5 0 1 1 7 12A5 5 0 1 1 17 12M12 1V3M12 21V23M1 12H3M21 12H23M4 4L5.5 5.5M18.5 18.5L20 20M20 4L18.5 5.5M5.5 18.5L4 20",
    moon: "M21 14A9.3 9.3 0 0 1 10 3A9.3 9.3 0 1 0 21 14Z",
    close: "M6 6L18 18M6 18L18 6", arrow: "M12 20V4M5 11L12 4L19 11",
    layers: "M12 3L22 8L12 13L2 8ZM2 12L12 17L22 12M2 16L12 21L22 16",
    book: "M12 6Q8 3 2 5V19Q8 17 12 20Q16 17 22 19V5Q16 3 12 6V20",
    calendar: "M3 5H21V21H3ZM3 10H21M8 3V7M16 3V7",
    bulb: "M9 17C9 14 5 14 5 9A7 7 0 0 1 19 9C19 14 15 14 15 17ZM10 21H14",
    shield: "M12 2L21 6C21 16 17 19 12 22C7 19 3 16 3 6ZM8 12L11 15L16 9",
    refresh: "M3 11A9 9 0 0 1 19 6L21 9M21 4V9H16M21 13A9 9 0 0 1 5 18L3 15M3 20V15H8",
};

export function icon(node, name = node.dataset.icon) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const path = document.createElementNS(svg.namespaceURI, "path");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    path.setAttribute("d", paths[name]);
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", "currentColor");
    path.setAttribute("stroke-width", "1.7");
    path.setAttribute("stroke-linejoin", "round");
    path.setAttribute("stroke-linecap", "round");
    svg.append(path);
    node.replaceChildren(svg);
}
