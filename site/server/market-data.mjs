// Node-side data access for the site. Used by the Vite plugin (dev server + build) and by `npm run check`.
//
// Source today: JSON files, read on every request, so the dev site shows new data at once.
//   real:   <PORTMATCH_PUBLIC_DIR, else the data folder public/>/<market>/<name>.json
//   sample: site/data/<market>/<name>.sample.json (used only when no real market_gap file exists,
//           or when PORTMATCH_SITE_SAMPLES=1)
// Later a database can replace these readers behind the same HTTP routes.
//
// Only files on the allowlist below are ever read, under a safe market id. The market's index.json
// (index.sample.json for samples) says which extra files exist; the server still opens only allowlisted
// names, with its own file names.
// Contract: docs/DATA_API.md section 1 (market_gap) and docs/DATA_API_MORE.md (fit_funnel, value_sources, index).
import { readFileSync, readdirSync, existsSync, statSync } from "node:fs";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";

export const SITE_DIR = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const REPO_DIR = resolve(SITE_DIR, "..");
export const SAMPLE_DIR = join(SITE_DIR, "data");
// same place as portmatch/paths.py: PORTMATCH2_PUBLIC, else <PORTMATCH2_DATA or ../portmatch3-data>/public
export const PUBLIC_DIR = resolve(process.env.PORTMATCH_PUBLIC_DIR || process.env.PORTMATCH2_PUBLIC
  || join(process.env.PORTMATCH2_DATA || join(REPO_DIR, "..", "portmatch3-data"), "public"));
export const SCHEMA_DIR = resolve(process.env.PORTMATCH_SCHEMA_DIR || join(REPO_DIR, "schema"));

export const MARKET_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/;
export const REAL_FILE = "market_gap.json";
export const SAMPLE_FILE = "market_gap.sample.json";
/** Allowlist: extra public file name -> its schema. Nothing else is ever opened. */
export const EXTRA_FILES = {
  fit_funnel: "fit_funnel.schema.json",
  value_sources: "value_sources.schema.json",
  feed_readiness: "feed_readiness.schema.json",
  related_fit: "related_fit.schema.json",
};
const INDEX_SCHEMA = "public_index.schema.json";
export const MARKET_GAP_VERSIONS = [1, 2]; // 2: per-shop min/median/max may be null under 5 shops
const fileName = (name, isSample) => `${name}${isSample ? ".sample" : ""}.json`;
/** Every file name the server may read (for the dev watcher). */
export const DATA_FILE_NAMES = ["market_gap", "index", ...Object.keys(EXTRA_FILES)].flatMap((n) => [fileName(n, false), fileName(n, true)]);

const forceSamples = () => process.env.PORTMATCH_SITE_SAMPLES === "1";

// ---------- checks ----------

// Compiled schemas, kept per file and rebuilt when the file changes (a schema_version bump needs no server restart).
const validators = new Map(); // schemaFile -> { stamp, validate }
function validatorFor(schemaFile) {
  const path = join(SCHEMA_DIR, schemaFile);
  let stamp = "missing";
  try {
    const st = statSync(path);
    stamp = `${st.mtimeMs}:${st.size}`;
  } catch {
    // no file: no validator
  }
  const cached = validators.get(schemaFile);
  if (cached && cached.stamp === stamp) return cached.validate;
  let validate = null;
  if (stamp !== "missing") {
    try {
      validate = new Ajv2020({ allErrors: true, strict: false }).compile(JSON.parse(readFileSync(path, "utf8")));
    } catch (e) {
      // A schema caught half-written or broken: no file passes until it is fixed. Not cached, so the next read tries again.
      const fail = () => false;
      fail.errors = [{ instancePath: "", message: `schema/${schemaFile} cannot be read (${e.message})` }];
      return fail;
    }
  }
  validators.set(schemaFile, { stamp, validate });
  return validate;
}
const schemaValidator = () => validatorFor("market_gap.schema.json");
export const schemaFound = () => schemaValidator() !== null;

// Strings that would break anonymity: URLs, domains, e-mail addresses.
const LEAK = /(https?:\/\/|www\.|@[a-z0-9-]+\.|\b[a-z0-9-]+\.(ro|com|eu|net|org|shop|store)\b)/i;
const near = (a, b) => Math.abs(a - b) <= 0.051;
const nn = (v) => v !== null && v !== undefined;

function strings(value, path, out) {
  if (typeof value === "string") out.push([path, value]);
  else if (Array.isArray(value)) value.forEach((v, i) => strings(v, `${path}[${i}]`, out));
  else if (value && typeof value === "object")
    for (const [k, v] of Object.entries(value)) strings(v, path ? `${path}.${k}` : k, out);
  return out;
}

const leaks = (doc) => strings(doc, "", []).filter(([, s]) => LEAK.test(s)).map(([path]) => `${path} looks like a URL, domain or e-mail`);

/** market_gap checks. @returns {string[]} problems; empty means the document is safe to show. */
export function checkDoc(doc) {
  const validate = schemaValidator();
  if (validate && !validate(doc)) {
    return validate.errors.slice(0, 5).map((e) => `schema ${e.instancePath || "/"} ${e.message}`);
  }
  if (!validate && !MARKET_GAP_VERSIONS.includes(doc?.schema_version)) return ["unknown schema_version"];

  // Every string is shown on the page (method notes too), so every string is checked.
  const problems = leaks(doc);
  if (!doc.publishable) {
    if (doc.headline !== null || doc.ports.length) problems.push("not publishable but has numbers");
    return problems;
  }
  const h = doc.headline;
  const total = doc.ports.reduce((s, p) => s + p.products_should_have, 0);
  const missing = doc.ports.reduce((s, p) => s + p.products_missing, 0);
  if (h.ports_listed !== doc.ports.length) problems.push("headline.ports_listed != ports length");
  if (h.pairs_total !== total) problems.push(`headline.pairs_total ${h.pairs_total} != sum of ports ${total}`);
  if (h.pairs_missing !== missing) problems.push(`headline.pairs_missing ${h.pairs_missing} != sum of ports ${missing}`);
  if (!near(h.missing_pct, (100 * h.pairs_missing) / h.pairs_total)) problems.push("headline.missing_pct does not match pairs");
  for (const p of doc.ports) {
    if (!near(p.missing_pct_pooled, (100 * p.products_missing) / p.products_should_have))
      problems.push(`port ${p.id}: missing_pct_pooled does not match its counts`);
    const spread = [p.missing_pct_min, p.missing_pct_median, p.missing_pct_max];
    // schema v2 gives the median only (min and max would show single shops); an older file has all three or none
    const old = p.missing_pct_min !== undefined || p.missing_pct_max !== undefined;
    if (old && spread.some((v) => !nn(v)) && !spread.every((v) => !nn(v))) problems.push(`port ${p.id}: min/median/max partly null`);
    else if (nn(spread[0]) && !(spread[0] <= spread[1] && spread[1] <= spread[2])) problems.push(`port ${p.id}: min/median/max out of order`);
  }
  return problems;
}

const PLACE_ORDER = ["spec", "title", "desc", "variants", "ai_read", "inferred", "owner", "other"];
const FEED_FIELD_ORDER = ["has_product_markup", "has_product_jsonld", "has_product_microdata", "name", "image", "description", "sku",
  "gtin", "mpn", "brand", "offers", "price_present", "price_currency", "availability", "additional_property"];

/** Checks for the extra files (docs/DATA_API_MORE.md). @returns {string[]} problems */
export function checkExtra(name, doc, market) {
  const schemaFile = EXTRA_FILES[name];
  if (!schemaFile) return [`${name} is not on the allowlist`];
  const validate = validatorFor(schemaFile);
  if (!validate) return [`schema/${schemaFile} not found`];
  if (!validate(doc)) return validate.errors.slice(0, 5).map((e) => `schema ${e.instancePath || "/"} ${e.message}`);
  const problems = leaks(doc);
  if (doc.market !== market) problems.push(`market "${doc.market}" does not match its folder "${market}"`);

  if (name === "fit_funnel") {
    if (!doc.publishable) {
      if (doc.funnel !== null || doc.checks !== null) problems.push("not publishable but has numbers");
      return problems;
    }
    const f = doc.funnel;
    if (f) {
      const parts = [f.products_role_unknown, f.products_no_fit_port, f.products_checkable];
      if (nn(f.products_total) && parts.every(nn) && parts.reduce((a, b) => a + b, 0) !== f.products_total)
        problems.push("funnel: role_unknown + no_fit_port + checkable != total");
      if ([f.products_no_value, f.products_all_values, f.products_checkable].every(nn) && f.products_no_value + f.products_all_values > f.products_checkable)
        problems.push("funnel: no_value + all_values > checkable");
      if ([f.no_value_pct, f.products_no_value, f.products_checkable].every(nn) && f.products_checkable > 0 && !near(f.no_value_pct, (100 * f.products_no_value) / f.products_checkable))
        problems.push("funnel: no_value_pct does not match its counts");
    }
    const c = doc.checks;
    if (c && [c.fits, c.warn, c.block, c.decided].every(nn) && c.fits + c.warn + c.block !== c.decided) problems.push("checks: fits + warn + block != decided");
  } else if (name === "value_sources") {
    if (!doc.publishable) {
      if (doc.headline !== null || doc.conflicts !== null || doc.places.length || doc.ports.length) problems.push("not publishable but has numbers");
      return problems;
    }
    const hl = doc.headline;
    if (hl && [hl.free_text_pct, hl.free_text_values, hl.values_total].every(nn) && hl.values_total > 0 && !near(hl.free_text_pct, (100 * hl.free_text_values) / hl.values_total))
      problems.push("headline: free_text_pct does not match its counts");
    if (doc.places.map((p) => p.id).join() !== PLACE_ORDER.join()) problems.push("places: not the 8 places in contract order");
  } else if (name === "feed_readiness") {
    if (!doc.publishable) {
      if (doc.headline !== null || doc.fit_value_as_property !== null || (doc.fields && doc.fields.length)) problems.push("not publishable but has numbers");
      return problems;
    }
    const hl = doc.headline;
    if (hl && [hl.pages_total, hl.pages_with_markup].every(nn)) {
      if (hl.pages_with_markup > hl.pages_total) problems.push("headline: pages_with_markup > pages_total");
      if (nn(hl.markup_pct) && hl.pages_total > 0 && !near(hl.markup_pct, (100 * hl.pages_with_markup) / hl.pages_total))
        problems.push("headline: markup_pct does not match its counts");
    }
    if (doc.fields && doc.fields.map((f) => f.id).join() !== FEED_FIELD_ORDER.join()) problems.push("fields: not the contract fields in contract order");
  } else if (name === "related_fit") {
    if (!doc.publishable) {
      if (doc.counts !== null || doc.pct !== null || (doc.blocks && doc.blocks.length)) problems.push("not publishable but has numbers");
      return problems;
    }
    const c = doc.counts;
    const p = doc.pct;
    if (c) {
      if ([c.links_total, c.links_target_in_build, c.links_target_not_in_build].every(nn) && c.links_target_in_build + c.links_target_not_in_build !== c.links_total)
        problems.push("counts: links in build + not in build != links_total");
      const verdicts = [c.pairs_fits, c.pairs_warn, c.pairs_no_proof, c.pairs_block];
      if (nn(c.pairs_with_check) && verdicts.every(nn) && verdicts.reduce((a, b) => a + b, 0) !== c.pairs_with_check)
        problems.push("counts: fits + warn + no_proof + block != pairs_with_check");
      if ([c.pages_with_block, c.pages_total].every(nn) && c.pages_with_block > c.pages_total) problems.push("counts: pages_with_block > pages_total");
      if (p) {
        const share = (part, whole, value, label) => {
          if ([part, whole, value].every(nn) && whole > 0 && !near(value, (100 * part) / whole)) problems.push(`pct: ${label} does not match its counts`);
        };
        share(c.pages_with_block, c.pages_total, p.pages_with_block_pct, "pages_with_block_pct");
        share(c.pairs_fits, c.pairs_with_check, p.fits_pct, "fits_pct");
        share(c.pairs_warn, c.pairs_with_check, p.warn_pct, "warn_pct");
        share(c.pairs_no_proof, c.pairs_with_check, p.no_proof_pct, "no_proof_pct");
        share(c.pairs_block, c.pairs_with_check, p.block_pct, "block_pct");
      }
    }
  }
  return problems;
}

/** The extra files of one market that its index lists and that pass every check.
 *  @param f {{market, isSample, path}} the market_gap file of that market
 *  @returns {{files: Record<string, object>, problems: string[]}} */
export function extrasOf(f) {
  const dir = dirname(f.path);
  const indexPath = join(dir, fileName("index", f.isSample));
  const out = { files: {}, problems: [] };
  if (!existsSync(indexPath)) return out;
  let index;
  try {
    index = JSON.parse(readFileSync(indexPath, "utf8"));
  } catch (e) {
    out.problems.push(`index: cannot read JSON (${e.message})`);
    return out;
  }
  const validate = validatorFor(INDEX_SCHEMA);
  if (!validate) {
    out.problems.push(`index: schema/${INDEX_SCHEMA} not found`);
    return out;
  }
  if (!validate(index)) {
    out.problems.push(`index: schema ${validate.errors[0].instancePath || "/"} ${validate.errors[0].message}`);
    return out;
  }
  if (index.market !== f.market) {
    out.problems.push(`index: market "${index.market}" does not match its folder`);
    return out;
  }
  for (const entry of index.files) {
    if (!EXTRA_FILES[entry.name]) continue; // market_gap is read on its own; unknown names are never opened
    const path = join(dir, fileName(entry.name, f.isSample)); // our own file name, never the index's
    if (!existsSync(path)) {
      out.problems.push(`${entry.name}: listed in the index but missing`);
      continue;
    }
    try {
      const doc = JSON.parse(readFileSync(path, "utf8"));
      const problems = checkExtra(entry.name, doc, f.market);
      if (problems.length) out.problems.push(...problems.map((p) => `${entry.name}: ${p}`));
      else out.files[entry.name] = doc;
    } catch (e) {
      out.problems.push(`${entry.name}: cannot read JSON (${e.message})`);
    }
  }
  return out;
}

// ---------- files ----------

function marketDirs(root) {
  if (!existsSync(root)) return [];
  return readdirSync(root, { withFileTypes: true })
    .filter((d) => d.isDirectory() && MARKET_ID.test(d.name))
    .map((d) => d.name)
    .sort();
}

function filesIn(root, file, isSample) {
  return marketDirs(root)
    .map((market) => ({ market, path: join(root, market, file), isSample }))
    .filter((f) => existsSync(f.path));
}

/** The market_gap files the site uses now: real ones if any exist, else the samples. Never a mix. */
export function activeFiles() {
  const real = forceSamples() ? [] : filesIn(PUBLIC_DIR, REAL_FILE, false);
  return real.length ? real : filesIn(SAMPLE_DIR, SAMPLE_FILE, true);
}

/** Every market_gap file the check should look at (real and sample). */
export function allFiles() {
  return [...filesIn(PUBLIC_DIR, REAL_FILE, false), ...filesIn(SAMPLE_DIR, SAMPLE_FILE, true)];
}

/** Reads and checks one market_gap file. @returns {{market, isSample, path, doc, problems, mtime}} */
export function readFile(f) {
  let doc = null;
  let problems;
  try {
    doc = JSON.parse(readFileSync(f.path, "utf8"));
    problems = checkDoc(doc);
  } catch (e) {
    problems = [`cannot read JSON (${e.message})`];
  }
  return { ...f, doc, problems, mtime: statSync(f.path).mtime.toISOString() };
}

// ---------- the API answers ----------

/** GET api/markets.json: a short summary per market for the overview. Bad files are left out. */
export function listMarkets() {
  const read = activeFiles().map(readFile);
  const markets = read
    .filter((r) => r.problems.length === 0)
    .map((r) => ({
      market: r.market,
      market_name_ro: r.doc.market_name_ro,
      publishable: r.doc.publishable,
      headline: r.doc.headline,
      shop_count: r.doc.method.shop_count,
      crawl_date_first: r.doc.method.crawl_date_first,
      crawl_date_last: r.doc.method.crawl_date_last,
      generated_at: r.doc.method.generated_at,
      is_sample: r.isSample,
      files: Object.keys(extrasOf(r).files), // extra files that passed their checks
    }));
  const rejected = read.flatMap((r) => {
    const problems = r.problems.length ? r.problems : extrasOf(r).problems;
    return problems.length ? [{ market: r.market, problems }] : [];
  });
  return { body: { schema_version: 1, markets }, rejected };
}

/** GET api/markets/<id>.json: the market_gap file as it is, or null when unknown or not safe. */
export function readMarket(market) {
  if (!MARKET_ID.test(market)) return null;
  const f = activeFiles().find((x) => x.market === market);
  if (!f) return null;
  const r = readFile(f);
  return r.problems.length ? null : r.doc;
}

/** GET api/markets/<id>/<name>.json: one checked extra file, or null. */
export function readExtra(market, name) {
  if (!MARKET_ID.test(market) || !Object.hasOwn(EXTRA_FILES, name)) return null;
  const f = activeFiles().find((x) => x.market === market);
  if (!f) return null;
  return extrasOf(f).files[name] ?? null;
}
