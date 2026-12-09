// Router and render loop. Routes (hash, so any static host works):
//   #/              all markets
//   #/piata/<id>    one market
//   #/metoda        the method
// Every number comes from the API (JSON files today). In dev the page re-renders when a file changes.
import "@fontsource-variable/bricolage-grotesque/standard.css";
import "@fontsource-variable/jetbrains-mono";
import "./style.css";
import { fetchMarkets, fetchMarket, fetchExtras, onDataChange, SUPPORTED_SCHEMA_VERSION, MARKET_GAP_VERSIONS } from "./api.js";
import { overviewView, TABLE_FROM } from "./views/overview.js";
import { marketView } from "./views/market.js";
import { methodView } from "./views/method.js";
import { band, stateBlock, homeLink, skeleton } from "./views/parts.js";
import { h } from "./lib/dom.js";

const app = document.getElementById("app");
const SITE = "portmatch";

function route() {
  const path = window.location.hash.replace(/^#/, "") || "/";
  const market = path.match(/^\/piata\/([a-z0-9_-]+)\/?$/);
  if (market) return { name: "market", id: market[1] };
  if (path === "/metoda") return { name: "method" };
  if (path === "/") return { name: "overview" };
  return { name: "notfound" };
}

function setNav(name) {
  for (const a of document.querySelectorAll("[data-nav]")) {
    if (a.dataset.nav === name) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
}

const notFound = () => band("band--dark", stateBlock("Pagina nu există", "Linkul este greșit sau piața nu mai este listată.", homeLink()));
const versionTooNew = () => band("band--dark", stateBlock("Pagina se actualizează", "Datele au un format nou. Revino curând."));

let renderId = 0;

async function render({ quiet = false } = {}) {
  const id = ++renderId;
  const r = route();
  setNav(r.name === "method" ? "method" : "markets");
  if (!quiet) app.replaceChildren(band("band--dark", skeleton()));

  let nodes;
  let title = SITE;
  try {
    if (r.name === "method") {
      nodes = methodView();
      title = `Metoda · ${SITE}`;
    } else if (r.name === "notfound") {
      nodes = [notFound()];
      title = `Pagina nu există · ${SITE}`;
    } else {
      const index = await fetchMarkets();
      if (!index) throw new Error("no market index");
      if (index.schema_version !== SUPPORTED_SCHEMA_VERSION) nodes = [versionTooNew()];
      else if (r.name === "overview") {
        // Cards also draw each market's schema and one more fact, so they need the market files.
        const shown = index.markets.filter((m) => m.publishable && m.headline);
        const details = {};
        if (shown.length < TABLE_FROM) {
          await Promise.all(
            shown.map(async (m) => {
              const [doc, extras] = await Promise.all([fetchMarket(m.market).catch(() => null), fetchExtras(m.market, m.files)]);
              details[m.market] = { doc: doc && MARKET_GAP_VERSIONS.includes(doc.schema_version) ? doc : null, extras };
            }),
          );
        }
        nodes = overviewView(index, details);
        title = `Ce lipsește din piețele online · ${SITE}`;
      } else {
        const summary = index.markets.find((m) => m.market === r.id);
        const [doc, extras] = summary ? await Promise.all([fetchMarket(r.id), fetchExtras(r.id, summary.files)]) : [null, {}];
        if (!doc) nodes = [notFound()];
        else if (!MARKET_GAP_VERSIONS.includes(doc.schema_version)) nodes = [versionTooNew()];
        else {
          nodes = marketView(doc, summary, extras, index.markets);
          title = `${doc.market_name_ro} · ${SITE}`;
        }
      }
    }
  } catch (err) {
    console.error(err);
    const retry = h("button", { type: "button", class: "button", onclick: () => render() }, "Încearcă din nou");
    nodes = [band("band--dark", stateBlock("Nu am putut încărca datele", "Verifică conexiunea la internet, apoi încearcă din nou.", retry))];
  }
  if (id !== renderId) return; // a newer render started meanwhile
  const scroll = window.scrollY;
  // A live data reload keeps open <details> open.
  const openDetails = quiet ? [...app.querySelectorAll("details")].map((d) => d.open) : [];
  app.classList.toggle("quiet", quiet); // no entry animations on live data updates
  app.replaceChildren(...nodes.flat().filter(Boolean));
  app.querySelectorAll("details").forEach((d, i) => { if (openDetails[i]) d.open = true; });
  document.title = title;
  if (quiet) window.scrollTo(0, scroll);
  else if (moveFocus) app.focus({ preventScroll: true }); // screen readers hear the new page
}

let moveFocus = false;

window.addEventListener("hashchange", () => {
  moveFocus = true;
  render();
  window.scrollTo(0, 0);
});

// The skip link must not change the route.
document.querySelector(".skip")?.addEventListener("click", (e) => {
  e.preventDefault();
  app.focus();
});
onDataChange(() => render({ quiet: true }));
render();
