// Port schema: which product types need which piece of information, and how often it is missing.
// Product types (left) link to pieces of information (right). Every label and link comes from
// market_gap.json (ports[].roles), so the engine stays free of domain words.
// The lists are real HTML text (they wrap, screen readers read them); the lines are an SVG drawn over them.
import { h, int, pct, count, capitalize, clampPct } from "../lib/dom.js";
import { portLabel } from "../labels.js";
import { sr } from "./parts.js";

const NS = "http://www.w3.org/2000/svg";
export const MOSTLY_MISSING = 50; // a line into a port missing at least this share is dashed

/** Product types with the ports they need. Ordered by the mean row of their ports, so lines cross less. */
function rolesOf(ports) {
  const map = new Map();
  ports.forEach((p, i) => {
    for (const r of p.roles) {
      if (!map.has(r.id)) map.set(r.id, { id: r.id, label: r.label_ro, ports: [] });
      map.get(r.id).ports.push(i);
    }
  });
  const mean = (r) => r.ports.reduce((s, i) => s + i, 0) / r.ports.length;
  return [...map.values()].sort((a, b) => mean(a) - mean(b) || a.label.localeCompare(b.label, "ro"));
}

export function portMap(doc) {
  const ports = doc.ports; // the contract sorts them by missing_pct_pooled, highest first
  const roles = rolesOf(ports);
  if (!roles.length) return null;

  let pinned = null; // { kind, id } after a click or tap
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "pmap__lines");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");

  const node = (kind, id, children, label) =>
    h(
      "button",
      {
        type: "button",
        class: `pmap__node pmap__node--${kind}`,
        "data-kind": kind,
        "data-id": id,
        "aria-pressed": "false",
        "aria-label": label,
        onmouseenter: () => !pinned && light({ kind, id }),
        onmouseleave: () => !pinned && light(null),
        onfocus: () => !pinned && light({ kind, id }),
        onblur: () => !pinned && light(null),
        onclick: () => {
          pinned = pinned && pinned.kind === kind && pinned.id === id ? null : { kind, id };
          light(pinned);
        },
      },
      children,
    );

  const roleList = h(
    "ul",
    { class: "pmap__col pmap__col--roles" },
    roles.map((r) => {
      const needs = r.ports.map((i) => portLabel(doc.market, ports[i]));
      return h("li", {}, node("role", r.id, h("span", { class: "pmap__role" }, r.label), `${r.label}: are nevoie de ${needs.join(", ")}`));
    }),
  );

  const portList = h(
    "ol",
    { class: "pmap__col pmap__col--ports" },
    ports.map((p) => {
      const label = capitalize(portLabel(doc.market, p));
      const mostly = p.missing_pct_pooled >= MOSTLY_MISSING;
      return h(
        "li",
        {},
        node(
          "port",
          p.id,
          [
            h("span", { class: "pmap__plabel" }, label),
            h("span", { class: `pmap__ppct${mostly ? " is-mostly" : ""}` }, pct(p.missing_pct_pooled)),
            h("span", { class: "pmap__bar" }, h("i", { style: `width:${clampPct(p.missing_pct_pooled)}%` })),
            h("span", { class: "pmap__pcount" }, count(p.products_should_have, "produse", "produs")),
          ],
          `${label}: lipsește la ${pct(p.missing_pct_pooled)} din ${count(p.products_should_have, "produse", "produs")}. Cerută de ${p.roles.map((r) => r.label_ro).join(", ")}.`,
        ),
      );
    }),
  );

  const grid = h(
    "div",
    { class: "pmap__grid" },
    h("p", { class: "pmap__head", "aria-hidden": "true" }, "Tipul de produs"),
    h("p", { class: "pmap__head pmap__head--ports", "aria-hidden": "true" }, "Informația și cât lipsește"),
    roleList,
    portList,
    svg,
  );

  const links = []; // { role, port, path }
  for (const r of roles) for (const i of r.ports) links.push({ role: r.id, port: ports[i].id, mostly: ports[i].missing_pct_pooled >= MOSTLY_MISSING });

  function draw() {
    const box = grid.getBoundingClientRect();
    if (!box.width) return;
    svg.setAttribute("viewBox", `0 0 ${box.width} ${box.height}`);
    const at = (kind, id) => grid.querySelector(`.pmap__node[data-kind="${kind}"][data-id="${CSS.escape(id)}"]`)?.getBoundingClientRect();
    svg.replaceChildren();
    for (const l of links) {
      const a = at("role", l.role);
      const b = at("port", l.port);
      if (!a || !b) continue;
      const x1 = a.right - box.left;
      const y1 = a.top + a.height / 2 - box.top;
      const x2 = b.left - box.left;
      const y2 = b.top + Math.min(b.height / 2, 22) - box.top; // the label line, not the middle of the bar
      const mx = (x1 + x2) / 2;
      const path = document.createElementNS(NS, "path");
      path.setAttribute("d", `M${x1} ${y1} C${mx} ${y1} ${mx} ${y2} ${x2} ${y2}`);
      path.setAttribute("class", `pmap__line${l.mostly ? " is-mostly" : ""}`);
      path.dataset.role = l.role;
      path.dataset.port = l.port;
      svg.append(path);
      for (const [cx, cy] of [[x1, y1], [x2, y2]]) {
        const dot = document.createElementNS(NS, "circle");
        dot.setAttribute("cx", cx);
        dot.setAttribute("cy", cy);
        dot.setAttribute("r", 3);
        dot.setAttribute("class", "pmap__dot");
        dot.dataset.role = l.role;
        dot.dataset.port = l.port;
        svg.append(dot);
      }
    }
    light(pinned);
  }

  /** Highlight one product type or one port, with everything linked to it. */
  function light(sel) {
    grid.classList.toggle("is-lit", !!sel);
    const on = new Set();
    if (sel) {
      on.add(`${sel.kind}:${sel.id}`);
      for (const l of links) {
        if ((sel.kind === "role" && l.role === sel.id) || (sel.kind === "port" && l.port === sel.id)) {
          on.add(`role:${l.role}`);
          on.add(`port:${l.port}`);
        }
      }
    }
    for (const b of grid.querySelectorAll(".pmap__node")) {
      const key = `${b.dataset.kind}:${b.dataset.id}`;
      b.classList.toggle("is-on", on.has(key));
      b.setAttribute("aria-pressed", String(!!pinned && pinned.kind === b.dataset.kind && pinned.id === b.dataset.id));
    }
    for (const el of svg.children) {
      const hit = sel && (sel.kind === "role" ? el.dataset.role === sel.id : el.dataset.port === sel.id);
      el.classList.toggle("is-on", !!hit);
    }
  }

  // Redraw when the layout changes. Stop when a re-render removed the figure.
  let seen = false;
  const ro = new ResizeObserver(() => {
    if (grid.isConnected) seen = true;
    else if (seen) return ro.disconnect();
    requestAnimationFrame(draw);
  });
  ro.observe(grid);
  document.fonts?.ready.then(() => requestAnimationFrame(draw));

  return h(
    "figure",
    { class: "pmap" },
    grid,
    h(
      "figcaption",
      { class: "pmap__key" },
      h("span", { class: "pmap__k" }, h("i", { class: "pmap__k-solid", "aria-hidden": "true" }), "tipul de produs are nevoie de informație"),
      h("span", { class: "pmap__k" }, h("i", { class: "pmap__k-dash", "aria-hidden": "true" }), `lipsește la cel puțin ${MOSTLY_MISSING}% din produse`),
      h("span", { class: "pmap__k" }, "Atinge un rând ca să vezi legăturile lui."),
      sr(` ${count(roles.length, "tipuri de produs", "tip de produs")}, ${count(ports.length, "informații", "informație")}, ${int(links.length)} legături.`),
    ),
  );
}

/** «14 tipuri de produs · 16 informații» for cards. */
export function mapSize(doc) {
  return { roles: rolesOf(doc.ports).length, ports: doc.ports.length };
}

/** A small picture of the same schema for a market card: dots and lines, no text (the card says the sizes). */
export function miniMap(doc) {
  const ports = doc.ports;
  const roles = rolesOf(ports);
  if (!roles.length) return null;
  const W = 240;
  const H = 96;
  const pad = 6;
  const y = (i, n) => (n === 1 ? H / 2 : pad + (i * (H - 2 * pad)) / (n - 1));
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "minimap");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const add = (tag, attrs) => {
    const el = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    svg.append(el);
  };
  roles.forEach((r, ri) => {
    for (const pi of r.ports) {
      const y1 = y(ri, roles.length);
      const y2 = y(pi, ports.length);
      const mostly = ports[pi].missing_pct_pooled >= MOSTLY_MISSING;
      add("path", { d: `M${pad} ${y1} C${W / 2} ${y1} ${W / 2} ${y2} ${W - pad} ${y2}`, class: `minimap__line${mostly ? " is-mostly" : ""}` });
    }
  });
  roles.forEach((r, ri) => add("circle", { cx: pad, cy: y(ri, roles.length), r: 2.5, class: "minimap__dot" }));
  ports.forEach((p, pi) => add("circle", { cx: W - pad, cy: y(pi, ports.length), r: 3.5, class: `minimap__dot${p.missing_pct_pooled >= MOSTLY_MISSING ? " is-mostly" : ""}` }));
  return svg;
}
