// One market: dark hero with the finding, then plain «X din 10» facts with the «Ce trebuie să știi»
// note, the full numbers folded away, and a short method block. Wording follows docs/DATA_API.md:
// «we found no value», never «the shop does not write it».
import { h, int, pct, plainPct, count, date, dateRange, outOf10, capitalize, clampPct } from "../lib/dom.js";
import { portLabel } from "../labels.js";
import { portMap } from "./portmap.js";
import { band, gapbar, gapKey, waffle, waffleKey, sampleBanner, stateBlock, homeLink, ctaBand, arrowIcon, sr } from "./parts.js";

// With fewer shops, min/median/max are each shop's own value: in effect per-shop rows, which we never show.
// From market_gap schema_version 2 the file itself sends null under 5 shops; both rules apply.
export const MIN_SHOPS_FOR_SPREAD = 5; // docs/DATA_API.md v2: min_shops_for_spread
const hasSpread = (p) => p.shops_counted >= MIN_SHOPS_FOR_SPREAD && p.missing_pct_min != null && p.missing_pct_median != null && p.missing_pct_max != null;
const nn = (v) => v !== null && v !== undefined;

function crumb() {
  return h("nav", { class: "crumb", "aria-label": "Unde ești" }, backLink());
}

/** Clear way back to all markets: a pill with an arrow, at the top and at the end of the page. */
function backLink(cls = "back") {
  return h("a", { class: cls, href: "#/" }, arrowIcon("left"), "Toate piețele");
}

/** End of the page: the other markets and the way back. */
function otherMarkets(doc, markets) {
  const others = markets.filter((m) => m.market !== doc.market && m.publishable && m.headline);
  return band(
    { cls: "band--line", labelledby: "others-title" },
    h("h2", { id: "others-title", class: "sub-title" }, others.length ? "Vezi și celelalte piețe" : "Înapoi la piețe"),
    h(
      "ul",
      { class: "others" },
      others.map((m) => h("li", {}, h("a", { class: "chip", href: `#/piata/${m.market}` }, m.market_name_ro, h("span", { class: "chip__pct" }, ` ${pct(m.headline.missing_pct)} lipsă`)))),
      h("li", {}, backLink("button button--ghost")),
    ),
  );
}

function hero(doc, banner) {
  const hl = doc.headline;
  const m = doc.method;
  const dates = dateRange(m.crawl_date_first, m.crawl_date_last);
  return band(
    { cls: "band--dark hero hero--market", labelledby: "hero-title" },
    crumb(),
    banner,
    h(
      "div",
      { class: "hero__grid" },
      h(
        "div",
        { class: "hero__copy" },
        h(
          "h1",
          { id: "hero-title", class: "hero__title" },
          h("span", { class: "hero__num" }, pct(hl.missing_pct)),
          h("span", { class: "hero__text" }, "din valorile care decid dacă produsele sunt compatibile nu apar pe paginile de produs."),
        ),
        h(
          "p",
          { class: "hero__qual" },
          h("strong", {}, `Adică ${outOf10(hl.missing_pct)}.`),
          ` Am făcut ${count(hl.pairs_total, "verificări", "verificare")} (un produs × o informație) în ${count(m.shop_count, "magazine", "magazin")} din piața „${doc.market_name_ro}”${dates ? `, pe ${dates}` : ""}.`,
        ),
      ),
      h("figure", { class: "hero__pic" }, waffle(hl.missing_pct, { size: "waffle--hero" }), waffleKey()),
    ),
  );
}

/** One plain fact: a big «X din 10» and one sentence about products. */
function fact(p, market, tail) {
  const q = outOf10(p.missing_pct_pooled);
  const lead = q.endsWith("toate") ? "produsele" : "dintre produsele"; // «Aproape toate produsele…», «2 din 10 dintre produsele…»
  return h(
    "li",
    { class: "fact" },
    h("p", { class: "fact__big" }, capitalize(q)),
    h("p", { class: "fact__text" }, `${lead} care au nevoie de ${portLabel(market, p)} nu arată această informație pe pagină. `, tail, h("span", { class: "fact__pct" }, ` Exact: ${pct(p.missing_pct_pooled)}.`)),
  );
}

/** Buyer story from fit_funnel.json (docs/DATA_API_MORE.md §1). A sentence, not a second big number:
 *  the contract says it says nearly the same as the headline. No number when a field is null. */
function buyerStory(ff) {
  const f = ff?.funnel;
  if (!f || !nn(f.no_value_pct)) return null;
  return h(
    "p",
    { class: "story" },
    `Pentru ${Math.round(f.no_value_pct)} din 100 de produse care pot fi verificate, cumpărătorul nu poate afla ce i se potrivește: nu am găsit valoarea pe pagină.`,
    h("span", { class: "fact__pct" }, ` Exact: ${pct(f.no_value_pct)}${nn(f.products_checkable) ? ` din ${count(f.products_checkable, "produse", "produs")}` : ""}.`),
  );
}

/** Where the values were written, from value_sources.json (§2). Wording: «scrise în titlu sau în descriere». */
function sourcesFact(vs) {
  const hl = vs?.headline;
  if (!hl || !nn(hl.free_text_pct)) return null;
  const q = outOf10(hl.free_text_pct);
  return h(
    "li",
    { class: "fact" },
    h("p", { class: "fact__big" }, capitalize(q)),
    h(
      "p",
      { class: "fact__text" },
      `${q.endsWith("toate") ? "valorile găsite" : "dintre valorile găsite"} erau scrise doar în titlu sau în descriere. `,
      h("strong", {}, "Un filtru sau un feed (Google, asistenți AI) citește doar câmpuri structurate."),
      h("span", { class: "fact__pct" }, ` Exact: ${pct(hl.free_text_pct)}.`),
    ),
    // Buyer text is Romanian: crawler_note is English, so the site keeps its own text until the file has a _ro field.
    h("p", { class: "fact__note" }, vs.method.crawler_note_ro ?? "Numerele depind de ce a salvat robotul nostru din fiecare pagină: uneori păstrează puține câmpuri de specificații sau o descriere tăiată."),
  );
}

/** Do product pages give the value that decides fit as structured data (Google, AI assistants, filters)?
 *  From feed_readiness.json §4, fit_value_as_property only. General markup (name, price, image) is good news
 *  for the shop and says nothing about fit, so it is not shown. A null count shows no fact.
 *  The «în HTML-ul trimis de server» caveat always shows. Never «magazinul nu apare în Google». */
function feedFact(fr) {
  const fit = fr?.fit_value_as_property;
  if (!fit || !nn(fit.pages)) return null;
  const pages = fr.headline?.pages_total;
  let big;
  let text;
  if (fit.pages === 0) {
    big = "Pe nicio pagină";
    text = "de produs, mărimea care decide potrivirea nu e dată ca proprietate structurată, pe care Google, asistenții AI și filtrele o pot citi.";
  } else {
    if (!nn(fit.pct)) return null;
    const q = outOf10(fit.pct);
    big = fit.pct < 50 ? `Doar ${q}` : capitalize(q);
    text = `${q.endsWith("toate") ? "paginile" : "pagini"} de produs dau mărimea care decide potrivirea ca proprietate structurată, pe care Google, asistenții AI și filtrele o pot citi.`;
  }
  return h(
    "li",
    { class: "fact" },
    h("p", { class: "fact__big" }, big),
    h("p", { class: "fact__text" }, text, nn(fit.pct) ? h("span", { class: "fact__pct" }, ` Exact: ${pct(fit.pct)}${nn(pages) ? ` din ${count(pages, "pagini", "pagină")}` : ""}.`) : ""),
    h("p", { class: "fact__note" }, "Numărat în HTML-ul trimis de server; datele adăugate de un script după încărcare nu sunt văzute."),
  );
}

/** Do the products a shop suggests fit? From related_fit.json (§5). No proof = unknown, never «nu se potrivește».
 *  Always: «o recomandare a magazinului nu este o promisiune de potrivire». Never «magazinul recomandă produse greșite». */
function relatedFact(rf) {
  const p = rf?.pct;
  if (!p || !nn(p.no_proof_pct)) return null;
  const q = outOf10(p.no_proof_pct);
  const pairs = rf.counts?.pairs_with_check;
  return h(
    "li",
    { class: "fact" },
    h("p", { class: "fact__big" }, capitalize(q)),
    h(
      "p",
      { class: "fact__text" },
      `${q.endsWith("toate") ? "produsele recomandate" : "dintre produsele recomandate"} lângă un produs nu au nicio dovadă că se potrivesc: lipsește o măsură pe pagină. `,
      h("strong", {}, "O recomandare a magazinului nu este o promisiune de potrivire."),
      nn(p.block_pct) && p.block_pct > 0 ? ` La ${pct(p.block_pct)}, o regulă a găsit o nepotrivire, fiecare cu un motiv.` : "",
      h("span", { class: "fact__pct" }, ` Exact: ${pct(p.no_proof_pct)}${nn(pairs) ? ` din ${count(pairs, "perechi verificate", "pereche verificată")}` : ""}.`),
    ),
  );
}

/** The plain facts: the buyer story, what is missing most and least often, and where values are written. */
function facts(doc, extras) {
  const ports = doc.ports; // the contract sorts them by missing_pct_pooled, highest first
  const most = ports[0];
  return h(
    "ul",
    { class: "facts" },
    fact(most, doc.market, h("strong", {}, "Asta lipsește cel mai des.")),
    sourcesFact(extras.value_sources),
    feedFact(extras.feed_readiness),
    relatedFact(extras.related_fit),
  );
}

const HIDDEN_NOTE = "„Ascuns”: prea puține magazine dau acest număr, deci nu îl arătăm.";

/** Horizontal bar rows. `scale` is the 100% width; a null value shows no bar and no number. */
function barRows(rows, scale, unit) {
  return h(
    "ul",
    { class: "bars" },
    rows.map((r) =>
      h(
        "li",
        { class: `bar bar--${r.tone ?? "on"}${r.sub ? " bar--sub" : ""}` },
        h("span", { class: "bar__label" }, r.label),
        h("span", { class: "bar__val" }, nn(r.value) ? unit(r.value) : "ascuns"),
        h("span", { class: "bar__track", "aria-hidden": "true" }, nn(r.value) && scale > 0 && h("i", { style: `width:${Math.max(clampPct((100 * r.value) / scale), r.value > 0 ? 0.6 : 0)}%` })),
      ),
    ),
  );
}

/** What happens to the products we read, from fit_funnel.json. Counts as given; nothing computed. */
function funnelFigure(ff) {
  const f = ff?.funnel;
  if (!f || !nn(f.products_total)) return null;
  return h(
    "figure",
    { class: "fig" },
    h("h3", { class: "fig__title" }, "Ce se întâmplă cu produsele citite"),
    barRows(
      [
        { label: "Toate produsele citite", value: f.products_total },
        { label: "Nu am putut afla tipul de produs", value: f.products_role_unknown, tone: "mute" },
        { label: "Nu avem încă o regulă pentru tipul lor", value: f.products_no_fit_port, tone: "mute" },
        { label: "Pot fi verificate", value: f.products_checkable },
        { label: "Fără nicio valoare de compatibilitate pe pagină", value: f.products_no_value, tone: "gap", sub: true },
        { label: "Cu toate valorile de compatibilitate", value: f.products_all_values, sub: true },
      ],
      f.products_total,
      int,
    ),
    [f.products_role_unknown, f.products_no_fit_port, f.products_checkable, f.products_no_value, f.products_all_values].some((v) => !nn(v)) && h("figcaption", { class: "fig__note" }, HIDDEN_NOTE),
  );
}

// Generic place names (docs/DATA_API_MORE.md §2). Free text = title + description.
const PLACES = {
  spec: { label: "Tabelul de specificații", tone: "on" },
  title: { label: "Doar în titlu", tone: "gap" },
  desc: { label: "Doar în descriere", tone: "gap" },
  variants: { label: "Lista de variante (mărimi de ales)", tone: "on" },
  ai_read: { label: "Citite de AI din text, verificate de cod", tone: "mute" },
  inferred: { label: "Deduse din alte valori", tone: "mute" },
  owner: { label: "Date primite de la magazin", tone: "mute" },
  other: { label: "Alte locuri de pe pagină", tone: "mute" },
};

/** Where the values we found were written, from value_sources.json. Places with 0 are left out; null shows «ascuns». */
function placesFigure(vs) {
  if (!vs?.places?.length) return null;
  const rows = vs.places
    // A hidden minor place adds nothing for the reader; a hidden main place (spec, title, description) shows «ascuns».
    .filter((p) => PLACES[p.id] && (p.values === null ? PLACES[p.id].tone !== "mute" : p.values > 0))
    .map((p) => ({ label: PLACES[p.id].label, value: p.pct, tone: PLACES[p.id].tone }));
  if (!rows.length) return null;
  return h(
    "figure",
    { class: "fig" },
    h("h3", { class: "fig__title" }, "Unde am găsit valorile"),
    barRows(rows, 100, pct),
    h("figcaption", { class: "fig__note" }, nn(vs.headline?.values_total) ? `Din ${count(vs.headline.values_total, "valori găsite", "valoare găsită")}. ` : "", vs.method.crawler_note_ro ?? "Numerele depind de ce a salvat robotul nostru din fiecare pagină.", rows.some((r) => !nn(r.value)) ? ` ${HIDDEN_NOTE}` : ""),
  );
}

function knowBox(doc) {
  const m = doc.method;
  // The port with the most products weighs most in the pooled headline.
  const top = doc.ports.reduce((a, b) => (b.products_should_have > a.products_should_have ? b : a), doc.ports[0]);
  const topShare = top ? (100 * top.products_should_have) / doc.headline.pairs_total : 0;
  return h(
    "aside",
    { class: "know", "aria-labelledby": "know-title" },
    h("h2", { id: "know-title", class: "know__title" }, "Ce trebuie să știi"),
    h(
      "ul",
      {},
      // missing_definition_ro is announced by the lead; until it exists, the site's own text.
      h("li", {}, m.missing_definition_ro ?? "„Lipsă” înseamnă că nu am găsit valoarea pe pagina produsului (tabel, titlu, descriere). Nu ghicim valori."),
      h("li", {}, "O mică parte din „lipsă” poate fi o scăpare a noastră la citire, nu a magazinului."),
      h(
        "li",
        {},
        `Un magazin intră în calcul pentru o informație doar dacă alt magazin din piață o are la cel puțin ${plainPct(m.others_write_threshold_pct)} din produse. Așa știm că informația se poate scrie.`,
      ),
      topShare > 50 &&
        h("li", {}, `${capitalize(portLabel(doc.market, top))} are ${pct(Math.round(topShare * 10) / 10)} din verificări, deci cântărește cel mai mult în procentul mare.`),
    ),
    h("p", { class: "know__more" }, h("a", { class: "tlink", href: "#/metoda" }, "Citește metoda completă")),
  );
}

function portRow(market, p) {
  const spread = hasSpread(p);
  const labels = p.roles.map((r) => r.label_ro);
  return h(
    "li",
    { class: "port", id: `port-${p.id}` },
    h(
      "div",
      { class: "port__head" },
      h("h3", { class: "port__label" }, capitalize(portLabel(market, p))),
      h("p", { class: "port__pct" }, pct(p.missing_pct_pooled), sr(" lipsă")),
    ),
    gapbar(p.missing_pct_pooled, spread ? { min: p.missing_pct_min, median: p.missing_pct_median, max: p.missing_pct_max } : null),
    h(
      "p",
      { class: "port__count" },
      `${int(p.products_missing)} din ${count(p.products_should_have, "produse", "produs")}, în ${count(p.shops_counted, "magazine", "magazin")}.`,
      spread ? ` Pe magazine: de la ${pct(p.missing_pct_min)} la ${pct(p.missing_pct_max)}, mediana ${pct(p.missing_pct_median)}.`
        : p.missing_pct_median != null ? ` Mediana pe magazine: ${pct(p.missing_pct_median)}.` : "",
      labels.length ? ` Produse: ${labels.join(", ")}.` : "",
    ),
  );
}

// Romanian Excel expects «;» between cells. Guard cells that a spreadsheet would run as a formula.
function toCsv(doc) {
  const cols = ["id", "label_ro", "roles", "shops_counted", "products_should_have", "products_missing",
    "missing_pct_pooled", "missing_pct_min", "missing_pct_median", "missing_pct_max"];
  const cell = (v) => {
    let s = String(v);
    if (/^[=+\-@]/.test(s)) s = `'${s}`;
    return /[";\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const value = (p, c) => {
    if (c === "roles") return p.roles.map((r) => r.label_ro).join(", ");
    if (c === "label_ro") return portLabel(doc.market, p);
    if (typeof p[c] === "number" && !Number.isInteger(p[c])) return String(p[c]).replace(".", ",");
    return p[c];
  };
  const rows = doc.ports.map((p) => cols.map((c) => cell(value(p, c))).join(";"));
  return "﻿" + [cols.join(";"), ...rows].join("\r\n") + "\r\n";
}

let lastCsvUrl = null;

/** Every piece of information with its numbers, folded: most readers stop at the plain facts. */
function allNumbers(doc, extras) {
  const m = doc.method;
  if (lastCsvUrl) URL.revokeObjectURL(lastCsvUrl); // the page re-renders on live data changes
  const csvUrl = (lastCsvUrl = URL.createObjectURL(new Blob([toCsv(doc)], { type: "text/csv;charset=utf-8" })));
  const anySpread = doc.ports.some(hasSpread);
  return h(
    "details",
    { class: "all" },
    h("summary", {}, `Toate cifrele: ${count(doc.ports.length, "informații", "informație")}, una câte una`),
    gapKey(anySpread),
    h("ol", { class: "ports" }, doc.ports.map((p) => portRow(doc.market, p))),
    h(
      "div",
      { class: "fig-foot" },
      h("p", {}, `Sursa: portmatch. Actualizat pe ${date(m.generated_at)}.`),
      h(
        "p",
        { class: "downloads" },
        h("a", { class: "chip", href: csvUrl, download: `portmatch_${doc.market}_lipsa.csv` }, "Descarcă CSV"),
        h("a", { class: "chip", href: `api/markets/${doc.market}.json`, download: `portmatch_${doc.market}_market_gap.json` }, "Descarcă JSON"),
      ),
    ),
  );
}

function method(doc) {
  const m = doc.method;
  return band(
    { cls: "band--line", labelledby: "method-title" },
    h(
      "div",
      { class: "method-grid" },
      h(
        "div",
        {},
        h("h2", { id: "method-title", class: "sub-title" }, "Cum am măsurat"),
        h(
          "p",
          { class: "method__text" },
          m.fit_definition_ro ?? "O informație decide compatibilitatea când ea spune dacă două produse merg împreună.",
          ` Arătăm o informație doar dacă cel puțin ${count(m.min_shops_per_port, "magazine", "magazin")} intră în calcul.`,
        ),
        h("p", {}, h("a", { class: "tlink", href: "#/metoda" }, "Citește metoda completă")),
      ),
      h(
        "div",
        {},
        h(
          "details",
          { class: "tech", lang: "en" },
          h("summary", {}, "Technical details (English)"),
          h(
            "dl",
            {},
            h("dt", {}, "Missing"),
            h("dd", {}, m.missing_definition),
            h("dt", {}, "Matters for fit"),
            h("dd", {}, m.fit_definition),
            m.notes.length > 0 && [h("dt", {}, "Notes"), h("dd", {}, h("ul", {}, m.notes.map((n) => h("li", {}, n))))],
            h("dt", {}, "Data source"),
            h("dd", {}, m.data_source),
            h("dt", {}, "Build"),
            h("dd", {}, h("code", {}, m.build_commit), " · ", m.generated_at),
          ),
        ),
        h("p", { class: "cite" }, h("strong", {}, "Cum citezi: "), `portmatch, „${doc.market_name_ro}: valori lipsă pe paginile de produs”, actualizat ${date(m.generated_at)}.`),
      ),
    ),
  );
}

function mapBand(doc) {
  const map = portMap(doc);
  return map && band({ cls: "band--line", labelledby: "map-title" }, h("h2", { id: "map-title", class: "sec-title sec-title--solo" }, "Ce informații cere fiecare tip de produs"), map);
}

function flowBand(doc, extras) {
  const figs = [funnelFigure(extras.fit_funnel), placesFigure(extras.value_sources)].filter(Boolean);
  return band(
    { cls: "band--line", labelledby: "flow-title" },
    h("h2", { id: "flow-title", class: "sec-title sec-title--solo" }, figs.length ? "De la produs la valoare" : "Toate cifrele"),
    figs.length > 0 && h("div", { class: "figs" }, figs),
    allNumbers(doc, extras),
  );
}

/** @param doc market_gap document, @param summary its row from api/markets.json (for is_sample) */
export function marketView(doc, summary, extras = {}, markets = []) {
  const banner = summary?.is_sample && sampleBanner();
  if (!doc.publishable || !doc.headline) {
    return [band("band--dark", crumb(), banner, stateBlock("Încă nu avem destule date pentru această piață", "Citim mai multe magazine. Revino curând.", homeLink()))];
  }
  return [
    hero(doc, banner),
    band(
      { labelledby: "facts-title" },
      h("div", { class: "split" }, h("div", {}, h("h2", { id: "facts-title", class: "sec-title sec-title--solo" }, "Pe scurt"), buyerStory(extras.fit_funnel), facts(doc, extras)), knowBox(doc)),
    ),
    mapBand(doc),
    flowBand(doc, extras),
    method(doc),
    otherMarkets(doc, markets),
    ctaBand(),
  ];
}
