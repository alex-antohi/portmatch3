// Client for the read-only market API (served by the Vite plugin in dev, static files in dist/).
// A database can later answer the same routes; the page code does not change.

export const SUPPORTED_SCHEMA_VERSION = 1; // api/markets.json
export const MARKET_GAP_VERSIONS = [1, 2]; // 2: per-shop min/median/max may be null
export const EXTRA_VERSIONS = { fit_funnel: [1], value_sources: [1], feed_readiness: [1], related_fit: [1] };

async function getJson(path) {
  const res = await fetch(path, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${path}`);
  return res.json();
}

/** @returns {Promise<{schema_version:number, markets:object[]}>} */
export const fetchMarkets = () => getJson("api/markets.json");

/** @returns {Promise<object|null>} one market_gap document, or null when unknown */
export const fetchMarket = (id) => getJson(`api/markets/${encodeURIComponent(id)}.json`);

/** The extra files the summary lists for a market, with a version this page knows. A failed file is left out. */
export async function fetchExtras(id, names = []) {
  const out = {};
  await Promise.all(
    names
      .filter((n) => Object.hasOwn(EXTRA_VERSIONS, n))
      .map(async (n) => {
        try {
          const doc = await getJson(`api/markets/${encodeURIComponent(id)}/${n}.json`);
          if (doc && EXTRA_VERSIONS[n].includes(doc.schema_version) && doc.publishable) out[n] = doc;
        } catch (err) {
          console.warn(err); // the market page still shows without this file
        }
      }),
  );
  return out;
}

/** Calls fn when the data files change (dev server only). */
export function onDataChange(fn) {
  if (import.meta.hot) import.meta.hot.on("market-data:changed", fn);
}
