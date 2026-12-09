// DOM and number helpers. Text always goes in as text, never as HTML.

/** Create an element. Children are nodes, strings, arrays or falsy (skipped). */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "style") el.style.cssText = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat(Infinity)) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : String(c));
  }
  return el;
}

const intFmt = new Intl.NumberFormat("ro-RO");
// The file gives percents with 1 decimal. Show them as given; never round to whole numbers.
const pctFmt = new Intl.NumberFormat("ro-RO", { minimumFractionDigits: 1, maximumFractionDigits: 2 });
const plainFmt = new Intl.NumberFormat("ro-RO", { maximumFractionDigits: 2 });
const dateFmt = new Intl.DateTimeFormat("ro-RO", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

export const int = (n) => intFmt.format(n);
export const pct = (n) => `${pctFmt.format(n)}%`;
/** For settings such as a 20% threshold: no forced decimal. */
export const plainPct = (n) => `${plainFmt.format(n)}%`;
/** "2026-11-29" or an ISO time -> "29 noiembrie 2026". */
export const date = (s) => dateFmt.format(new Date(s.length === 10 ? `${s}T00:00:00Z` : s));

/** Romanian count: "1 magazin", "3 magazine", "20 de magazine" (00 or 20–99 at the end, n ≥ 20, takes «de»). */
export function count(n, plural, singular = plural) {
  if (n === 1) return `1 ${singular}`;
  const r = n % 100;
  const de = n >= 20 && (r === 0 || r >= 20);
  return `${int(n)} ${de ? "de " : ""}${plural}`;
}

const dayFmt = new Intl.DateTimeFormat("ro-RO", { day: "numeric", timeZone: "UTC" });
const dayMonthFmt = new Intl.DateTimeFormat("ro-RO", { day: "numeric", month: "long", timeZone: "UTC" });

/** "29–30 noiembrie 2026", "28 noiembrie – 2 decembrie 2026", one date, or "" when unknown. */
export function dateRange(first, last) {
  if (!first || !last) return "";
  if (first === last) return date(first);
  const [a, b] = [new Date(`${first}T00:00:00Z`), new Date(`${last}T00:00:00Z`)];
  if (a.getUTCFullYear() !== b.getUTCFullYear()) return `${date(first)} – ${date(last)}`;
  if (a.getUTCMonth() !== b.getUTCMonth()) return `${dayMonthFmt.format(a)} – ${date(last)}`;
  return `${dayFmt.format(a)}–${date(last)}`;
}

export const clampPct = (n) => Math.max(0, Math.min(100, n));

/** A percent in words a buyer reads at a glance: 54.8 -> "peste 5 din 10", 58 -> "aproape 6 din 10",
 *  50 -> "5 din 10", 98.5 -> "aproape toate", 3 -> "sub 1 din 10". The exact percent stays on the page. */
export function outOf10(p) {
  const v = clampPct(p);
  if (v > 0 && v < 5) return "sub 1 din 10";
  if (v >= 95) return v === 100 ? "toate" : "aproape toate";
  const n = Math.round(v / 10);
  const off = v - n * 10;
  const prefix = Math.abs(off) < 0.5 ? "" : off > 0 ? "peste " : "aproape ";
  return `${prefix}${n} din 10`;
}

export const capitalize = (s) => s.charAt(0).toLocaleUpperCase("ro-RO") + s.slice(1);

export function median(values) {
  const v = [...values].sort((a, b) => a - b);
  const mid = Math.floor(v.length / 2);
  return v.length % 2 ? v[mid] : (v[mid - 1] + v[mid]) / 2;
}
