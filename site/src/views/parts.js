// Small view parts shared by the pages.
import { h, clampPct, pct, date, dateRange } from "../lib/dom.js";
import { CONTACT_EMAIL } from "../contact.js";


/** «Am citit 3 magazine pe 29–30 noiembrie 2026. Actualizat pe 2 decembrie 2026.» */
export function readLine(what, first, last, updated = null) {
  const dates = dateRange(first, last);
  return `Am citit ${what}${dates ? ` pe ${dates}` : ""}.${updated ? ` Actualizat pe ${date(updated)}.` : ""}`;
}

export function sampleBanner() {
  return h(
    "p",
    { class: "banner", role: "note" },
    h("span", { class: "banner__tag" }, "Probă"),
    "Numerele nu vin dintr-o măsurătoare reală. Le folosim doar pentru aspectul paginii.",
  );
}

/** Waffle: 100 cells, one per ~1% of the checks. Empty dashed cells are the missing ones.
 *  The exact number is always printed next to it; the cells are rounded for the picture only. */
export function waffle(missingPct, { cols = 10, size = "" } = {}) {
  const missing = Math.round(clampPct(missingPct));
  const cells = [];
  for (let i = 0; i < 100; i++) {
    // fill row by row; the gap sits at the end, like holes in a shelf
    cells.push(h("i", { class: i >= 100 - missing ? "cell cell--gap" : "cell", style: `--i:${i}` }));
  }
  return h(
    "div",
    { class: `waffle ${size}`.trim(), style: `--cols:${cols}`, role: "img", "aria-label": `${pct(missingPct)} lipsă din verificări` },
    cells,
  );
}

export function waffleKey() {
  return h(
    "p",
    { class: "wkey", "aria-hidden": "true" },
    h("span", {}, h("i", { class: "cell" }), "găsit"),
    h("span", {}, h("i", { class: "cell cell--gap" }), "lipsă"),
    h("span", {}, "1 pătrat ≈ 1%"),
  );
}

/** Gap bar: the striped part is the missing share (all shops pooled).
 *  With a range, a thin line under it shows the per-shop min–max and a dot the per-shop median. */
export function gapbar(value, range = null, size = "") {
  const parts = [h("div", { class: "gap__bar" }, h("span", { class: "gap__miss", style: `width:${clampPct(value)}%` }))];
  if (range) {
    const lo = clampPct(range.min);
    const hi = clampPct(range.max);
    parts.push(
      h(
        "div",
        { class: "gap__spread" },
        h("span", { class: "gap__range", style: `left:${lo}%;width:${Math.max(hi - lo, 0.5)}%` }),
        h("span", { class: "gap__median", style: `left:${clampPct(range.median)}%` }),
      ),
    );
  }
  return h("div", { class: `gap ${size}`.trim(), "aria-hidden": "true" }, parts);
}

/** Key for the gap bar marks, shown once above a figure. */
export function gapKey(withSpread) {
  return h(
    "p",
    { class: "key", "aria-hidden": "true" },
    h("span", { class: "key__item" }, h("i", { class: "key__miss" }), "lipsă, toate magazinele la un loc"),
    withSpread && h("span", { class: "key__item" }, h("i", { class: "key__range" }), "de la un magazin la altul"),
    withSpread && h("span", { class: "key__item" }, h("i", { class: "key__median" }), "mediana magazinelor"),
  );
}

/** Full-width band with the content column inside.
 *  `cls` is a class string, or { cls, labelledby } to name the section for screen readers. */
export const band = (cls, ...children) => {
  const { cls: c = "", labelledby } = typeof cls === "string" ? { cls } : cls;
  return h("section", { class: `band ${c}`.trim(), "aria-labelledby": labelledby }, h("div", { class: "wrap" }, children));
};

/** Closing band with one way to reach us. Shown only when a contact address is set (src/contact.js). */
export function ctaBand() {
  if (!CONTACT_EMAIL) return null;
  const subject = encodeURIComponent("portmatch: magazinul meu");
  return band(
    { cls: "band--cta", labelledby: "cta-title" },
    h(
      "div",
      { class: "cta" },
      h("h2", { id: "cta-title", class: "cta__title" }, "Vrei să vezi cum stă magazinul tău?"),
      h("a", { class: "button", href: `mailto:${CONTACT_EMAIL}?subject=${subject}` }, "Scrie-ne un e-mail"),
    ),
  );
}

export function stateBlock(title, text, action = null) {
  return h("section", { class: "state" }, h("p", { class: "state__mark", "aria-hidden": "true" }, "∅"), h("h1", { class: "state__title" }, title), h("p", {}, text), action);
}

export function homeLink(label = "Înapoi la piețe") {
  return h("a", { class: "button", href: "#/" }, label);
}

/** Small arrow icon (drawn, not a text glyph). */
export function arrowIcon(dir = "right") {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 20 20");
  svg.setAttribute("width", "18");
  svg.setAttribute("height", "18");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", dir === "left" ? "M16 10H5M9 5l-5 5 5 5" : "M4 10h11M11 5l5 5-5 5");
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "currentColor");
  path.setAttribute("stroke-width", "2");
  path.setAttribute("stroke-linecap", "round");
  path.setAttribute("stroke-linejoin", "round");
  svg.append(path);
  return svg;
}

/** Loading skeleton in the shape of the hero. */
export function skeleton() {
  return h(
    "div",
    { class: "skeleton", "aria-busy": "true", "aria-label": "Se încarcă datele" },
    h("div", { class: "skeleton__hero" }, h("span", { class: "sk sk--num" }), h("span", { class: "sk sk--grid" })),
    h("span", { class: "sk sk--line" }),
    h("span", { class: "sk sk--line sk--short" }),
  );
}

export const sr = (text) => h("span", { class: "sr-only" }, text);
