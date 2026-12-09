// Home: all markets. A dark hero with the finding and the gap picture, then the markets
// as cards (few) or a sortable table (many). Markets measure different ports: never ranked in words.
import { h, int, pct, count, date, dateRange, median, outOf10, capitalize } from "../lib/dom.js";
import { miniMap, mapSize } from "./portmap.js";
import { band, gapbar, waffle, waffleKey, sampleBanner, stateBlock, ctaBand, arrowIcon, sr } from "./parts.js";

export const TABLE_FROM = 6; // with fewer markets, cards read better than a table
const MEDIAN_FROM = 5; // with fewer markets, a median hides more than it shows: show the range
const HERO_WAFFLES_MAX = 4;

const FINDING_TAIL = "din valorile care decid dacă produsele sunt compatibile nu apar pe paginile de produs.";

function heroPicture(shown) {
  if (shown.length === 1) return h("figure", { class: "hero__pic" }, waffle(shown[0].headline.missing_pct, { size: "waffle--hero" }), waffleKey());
  if (shown.length <= HERO_WAFFLES_MAX) {
    return h(
      "figure",
      { class: "hero__pic hero__pic--many" },
      h(
        "div",
        { class: "mini-waffles" },
        shown.map((m) =>
          h("a", { class: "mini", href: `#/piata/${m.market}` }, waffle(m.headline.missing_pct), h("span", { class: "mini__name" }, m.market_name_ro), h("span", { class: "mini__pct" }, pct(m.headline.missing_pct))),
        ),
      ),
      waffleKey(),
    );
  }
  return null; // with many markets the table below is the picture
}

function hero(shown, banner) {
  const values = shown.map((m) => m.headline.missing_pct);
  const pairsTotal = shown.reduce((s, m) => s + m.headline.pairs_total, 0);
  const shops = shown.reduce((s, m) => s + m.shop_count, 0);
  const first = shown.map((m) => m.crawl_date_first).filter(Boolean).sort()[0];
  const last = shown.map((m) => m.crawl_date_last).filter(Boolean).sort().at(-1);
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const dates = dateRange(first, last);
  const where = shown.length === 1 ? `din piața „${shown[0].market_name_ro}”` : `din ${count(shown.length, "piețe", "piață")}`;
  const did = `Am făcut ${count(pairsTotal, "verificări", "verificare")} (un produs × o informație) în ${count(shops, "magazine", "magazin")} ${where}${dates ? `, pe ${dates}` : ""}.`;

  let num;
  let plain;
  if (shown.length === 1) {
    num = pct(values[0]);
    plain = `Adică ${outOf10(values[0])}.`;
  } else if (shown.length < MEDIAN_FROM) {
    num = `${pct(lo)}–${pct(hi)}`;
    plain = "Depinde de piață. Fiecare piață are alte informații, deci nu le comparăm.";
  } else {
    // The median is ours, not the file's: round it to the file's 1 decimal.
    const med = Math.round(median(values) * 10) / 10;
    num = pct(med);
    plain = `Adică ${outOf10(med)}, în piața de la mijloc. În jumătate din piețe lipsește cel puțin atât.`;
  }

  return band(
    { cls: "band--dark hero", labelledby: "hero-title" },
    banner,
    h(
      "div",
      { class: "hero__grid" },
      h(
        "div",
        { class: "hero__copy" },
        h("h1", { id: "hero-title", class: `hero__title${num.length > 8 ? " hero__title--range" : ""}` }, h("span", { class: "hero__num" }, num), h("span", { class: "hero__text" }, FINDING_TAIL)),
        h("p", { class: "hero__qual" }, h("strong", {}, plain), ` ${did}`),
        h(
          "p",
          { class: "hero__meta" },
          "„Lipsă” înseamnă că nu am găsit valoarea pe pagina produsului. ",
          h("a", { class: "tlink", href: "#/metoda" }, "Cum am măsurat"),
        ),
      ),
      heroPicture(shown),
    ),
  );
}

/** One more plain fact for a card, from value_sources.json: values written only as free text. */
function cardFact(extras) {
  const p = extras?.value_sources?.headline?.free_text_pct;
  if (p === null || p === undefined) return null;
  const q = outOf10(p);
  return h("p", { class: "mcard__fact" }, h("strong", {}, capitalize(q)), ` ${q.endsWith("toate") ? "valorile găsite" : "dintre valorile găsite"} erau scrise doar în titlu sau în descriere.`);
}

function marketCard(m, d = {}) {
  const hl = m.headline;
  const size = d.doc && mapSize(d.doc);
  const dates = dateRange(m.crawl_date_first, m.crawl_date_last);
  return h(
    "li",
    {},
    h(
      "a",
      { class: "mcard", href: `#/piata/${m.market}` },
      h("h3", { class: "mcard__name" }, m.market_name_ro),
      h("p", { class: "mcard__pct" }, pct(hl.missing_pct), h("span", { class: "mcard__unit" }, " lipsă"), sr(" din verificări")),
      waffle(hl.missing_pct, { cols: 20, size: "waffle--strip" }),
      cardFact(d.extras),
      size && h("div", { class: "mcard__map" }, miniMap(d.doc), h("p", { class: "mcard__mapcap" }, `${count(size.roles, "tipuri de produs", "tip de produs")} cer ${count(size.ports, "informații", "informație")}`)),
      h(
        "ul",
        { class: "mcard__meta" },
        h("li", {}, `${int(hl.pairs_missing)} din ${count(hl.pairs_total, "verificări", "verificare")}`),
        h("li", {}, count(m.shop_count, "magazine", "magazin")),
        dates && h("li", {}, dates),
      ),
      h("span", { class: "mcard__go" }, arrowIcon()),
    ),
  );
}

function pendingCard(m) {
  return h("li", {}, h("div", { class: "mcard mcard--pending" }, h("h3", { class: "mcard__name" }, m.market_name_ro), h("p", { class: "mcard__wait" }, "Încă nu avem destule date pentru această piață.")));
}

// ---------- table for many markets ----------

const COLUMNS = [
  { key: "name", label: "Piață", get: (m) => m.market_name_ro, num: false },
  { key: "pct", label: "Lipsă", get: (m) => m.headline.missing_pct, num: true },
  { key: "pairs", label: "Verificări", get: (m) => m.headline.pairs_total, num: true },
  { key: "shops", label: "Magazine", get: (m) => m.shop_count, num: true },
  { key: "date", label: "Ultima citire", get: (m) => m.crawl_date_last || "", num: false },
];

function marketTable(shown) {
  let sortKey = "name";
  let desc = false;
  const wrap = h("div", { class: "table-wrap" });

  const draw = (focusKey = null) => {
    const col = COLUMNS.find((c) => c.key === sortKey);
    const rows = [...shown].sort((a, b) => {
      const x = col.get(a);
      const y = col.get(b);
      const r = col.num ? x - y : String(x).localeCompare(String(y), "ro");
      return desc ? -r : r;
    });
    const head = h(
      "tr",
      {},
      COLUMNS.map((c) =>
        h(
          "th",
          { scope: "col", class: c.num ? "num" : "", "aria-sort": c.key === sortKey ? (desc ? "descending" : "ascending") : "none" },
          h(
            "button",
            {
              type: "button",
              class: "sort",
              "data-key": c.key,
              onclick: () => {
                desc = c.key === sortKey ? !desc : c.num;
                sortKey = c.key;
                draw(c.key);
              },
            },
            c.label,
            h("span", { class: "sort__arrow", "aria-hidden": "true" }, c.key === sortKey ? (desc ? "↓" : "↑") : "↕"),
          ),
        ),
      ),
    );
    const body = rows.map((m) =>
      h(
        "tr",
        {},
        h("th", { scope: "row" }, h("a", { href: `#/piata/${m.market}` }, m.market_name_ro)),
        h("td", { class: "num cell-bar" }, h("span", { class: "cell-bar__val" }, pct(m.headline.missing_pct)), gapbar(m.headline.missing_pct, null, "gap--slim")),
        h("td", { class: "num" }, int(m.headline.pairs_total)),
        h("td", { class: "num" }, int(m.shop_count)),
        h("td", { class: "date" }, m.crawl_date_last ? date(m.crawl_date_last) : "—"),
      ),
    );
    wrap.replaceChildren(
      h("table", { class: "table" }, h("caption", { class: "sr-only" }, "Piețele măsurate. Apasă pe un titlu de coloană ca să sortezi."), h("thead", {}, head), h("tbody", {}, body)),
    );
    if (focusKey) wrap.querySelector(`button[data-key="${focusKey}"]`)?.focus(); // keep keyboard focus after a sort
  };
  draw();
  return wrap;
}

function marketsSection(shown, pending, details) {
  const byName = [...shown].sort((a, b) => a.market_name_ro.localeCompare(b.market_name_ro, "ro"));
  return band(
    { labelledby: "markets-title" },
    h("h2", { id: "markets-title", class: "sec-title sec-title--solo" }, byName.length === 1 ? "Piața măsurată" : "Piețele măsurate"),
    byName.length >= TABLE_FROM ? marketTable(byName) : h("ul", { class: `mcards mcards--n${Math.min(byName.length, 3)}` }, byName.map((m) => marketCard(m, details[m.market]))),
    byName.length > 1 && h("p", { class: "note" }, "Fiecare piață are alte informații, deci procentele nu se compară între ele."),
    pending.length > 0 && [h("h2", { class: "sub-title" }, "În lucru"), h("ul", { class: "mcards mcards--pending" }, pending.map(pendingCard))],
  );
}

export function overviewView(index, details = {}) {
  const all = index.markets;
  const shown = all.filter((m) => m.publishable && m.headline);
  const pending = all.filter((m) => !(m.publishable && m.headline));
  const banner = all.some((m) => m.is_sample) && sampleBanner();

  if (shown.length === 0) {
    return [band("band--dark", banner, stateBlock("Încă nu avem date publice", "Citim primele piețe. Revino curând."))];
  }
  return [hero(shown, banner), marketsSection(shown, pending, details), ctaBand()];
}
