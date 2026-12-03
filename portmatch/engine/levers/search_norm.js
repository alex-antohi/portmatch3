// Search normaliser for Romanian shop sites (intent + catalog). Generic. Used by generators; tested by teste/test_search_norm.js.
// Fixes iter-01 classes: plural ('hamuri pentru caini' = 0 hits), diacritics, typo 'ham cainn', multi-word AND, empty result with no message.
const fold = s => s.toLowerCase().replace(/[‐-―]/g, '-').replace(/(\d)\s*[×✕]\s*(\d)/g, '$1x$2').normalize('NFD').replace(/[̀-ͯ]/g, '');   // v20 (L121): «5×112» is typed «5x112»
const STOP = new Set(['pentru', 'de', 'cu', 'si', 'la', 'un', 'o', 'sa', 'vreau', 'caut', 'as', 'vrea', 'ceva', 'imi', 'trebuie', 'pe', 'din', 'in']);
// light RO stemmer: plurals/definite endings; keeps >=3 chars. Not linguistics, just recall.
const stem = w => { if (w.length < 5) return w; for (const suf of ['urile', 'elor', 'ilor', 'uri', 'ele', 'ii', 'ie', 'ei', 'le', 'ul', 'a', 'e', 'i', 'u']) if (w.endsWith(suf) && w.length - suf.length >= 3) return w.slice(0, -suf.length); return w; };
// iter 05 (L61): decimal numbers are ONE token whatever the separator: '2,85' = '2.85' = '285' (query and document alike), so 'filament 2,85 mm' finds '2.85 mm'.
const toks = s => fold(s).replace(/(\d)[.,](\d)/g, '$1$2').split(/[^a-z0-9]+/).filter(t => t && !STOP.has(t)).map(stem);
const ed1 = (a, b) => { if (a === b) return true; if (Math.abs(a.length - b.length) > 1) return false; let i = 0; while (i < a.length && i < b.length && a[i] === b[i]) i++; if (a.length === b.length) return a.slice(i + 1) === b.slice(i + 1) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2)); return a.length > b.length ? a.slice(i + 1) === b.slice(i) : b.slice(i + 1) === a.slice(i); };
// docs: [{id, text}] (text = name + phrases_ro + aliases_ro). Returns [{id, score}] best first; never silently empty: caller shows msg when [].
function search(q, docs) {
  const qt = toks(q); if (!qt.length) return [];
  const out = [];
  for (const d of docs) {
    const dt = toks(d.text); let hit = 0, fuzzy = 0;
    for (const t of qt) { if (dt.some(x => x === t || x.startsWith(t) || (t.length >= 4 && t.startsWith(x) && x.length >= 4))) hit++; else if (t.length >= 4 && dt.some(x => x.length >= 4 && ed1(x, t))) { hit++; fuzzy++; } }
    if (hit) out.push({id: d.id, score: hit / qt.length - fuzzy * 0.01 + (hit === qt.length ? 1 : 0)});
  }
  return out.sort((a, b) => b.score - a.score);
}

// ---- iter 04 (L53): unit-aware size search. 'andrele 4 mm', 'nasturi 22 mm', 'ata 40/2', 'fermoar 20cm' -> words + {value, unit}. The number is a FILTER on the product's size attribute, never a text token
// (else '4' matches any '4' and 'nasturi 22 mm' lists every button). sizeOf(item, unit) -> number|number[]|null; items without the size stay out of 'exact' and are returned in 'unknown'.
const UNIT = '(mm|cm|m|g|gr|kg|ml|l|litri|buc|yd)';
function parseSize(q) {
  const f = fold(q).replace(/(\d),(\d)/g, '$1.$2'); const m = f.match(new RegExp('(\\d+(?:\\.\\d+)?)\\s*' + UNIT + '(?![a-z])'));
  if (!m) return {words: q, value: null, unit: null};
  return {words: f.replace(m[0], ' ').replace(/\s+/g, ' ').trim(), value: parseFloat(m[1]), unit: m[2] === 'gr' ? 'g' : m[2] === 'litri' ? 'l' : m[2]};
}
function searchSized(q, docs, items, sizeOf, opts = {}) {
  const tol = opts.tol ?? 0.5, {words, value, unit} = parseSize(q);
  const kind = words ? search(words, docs) : docs.map(d => ({id: d.id, score: 1}));
  if (value === null) return {kind, exact: [], near: [], unknown: [], value, unit};
  const exact = [], near = [], unknown = [];
  for (const it of items) {
    const v = sizeOf(it, unit); if (v === null || v === undefined || (Array.isArray(v) && !v.length)) { unknown.push(it); continue; }
    const a = Array.isArray(v) ? v : [v];
    if (a.some(x => Math.abs(x - value) < 1e-9)) exact.push(it); else if (a.some(x => Math.abs(x - value) <= tol)) near.push(it);
  }
  return {kind, exact, near, unknown, value, unit};
}
// ---- iter 09 (L89): glued model tokens in a QUERY. 'iphone15pro' -> 'iphone 15 pro', 's24fe' -> 's24 fe', '15promax' -> '15 pro max', 's24+' -> 's24 plus', 'note13pro' -> 'note 13 pro'. Catalog tokens are untouched (call it on the buyer's text only; documents get `ungluedDoc` = both forms).
function unglueQuery(q, extraBrands) {
  let f = fold(q); const br = ['iphone', 'galaxy', 'redmi', 'poco', 'pixel', 'note'].concat(extraBrands || []);
  f = f.replace(new RegExp('\\b(' + br.join('|') + ')(?=\\d)', 'g'), '$1 ');
  f = f.replace(/(?<=[a-z]\d)(?=[a-z]{2,}\b)(?=(?:promax|pro|plus|max|mini|ultra|fe|air|lite)\b)/g, ' ');
  f = f.replace(/(?<=\d)(promax|pro|plus|max|mini|ultra|fe|air|lite)(?![a-z])/g, (m, g) => ' ' + (g === 'promax' ? 'pro max' : g));
  f = f.replace(/(?<![a-z])promax(?![a-z])/g, 'pro max').replace(/(?<=[a-z0-9])\s*\+/g, ' plus ');
  return f.replace(/\s+/g, ' ').trim();
}
// the typed text ALWAYS searches (a host / model filter marks and sorts, it never zeroes the result): search(unglueQuery(q), docs) first; model words are then used to RANK, not to filter.
function searchWithModel(q, docs, modelWords) {
  const base = search(unglueQuery(q), docs); if (!modelWords || !modelWords.length) return base;
  const mw = modelWords.map(fold), score = d => { const t = fold(d.text); return mw.every(w => t.includes(w)) ? 1 : 0; };
  const byId = Object.fromEntries(docs.map(d => [d.id, d])); return base.map(r => ({id: r.id, score: r.score + score(byId[r.id])})).sort((a, b) => b.score - a.score);
}

// ---- iter 10 (L102): MODEL TOKENS in a query rank the products that NAME the model first; items that do not name it are not hits.
// 'mk4s' / 'a1mini' / 'MK3S+' / 'p1s': the exact token run (mk4s != mk4, a1 mini != a1) must appear in the product's title / model list text. A query made only of model tokens (+ brand words) returns ONLY those products ('model-only');
// a mixed query ('duza mk4s') keeps its text hits but puts the exact-model ones first. modelRun(q) -> {run: ['a1','mini'], rest: [...], only: bool} | null.
const MODEL_TOKEN = /^[a-z]{1,5}\d+(?:\.\d+)?[a-z]?\+?$/, MODEL_TAIL = new Set(['mini', 'plus', 'pro', 'max', 'xl', 'ultra', 'air', 'lite', 'se', 'fe', 'one', 'core', 'l']);
const BRAND_WORDS = new Set(['prusa', 'bambu', 'lab', 'bambulab', 'creality', 'ultimaker', 'craftbot', 'original', 'imprimanta', 'imprimante', 'pentru', 'de']);
function modelRun(q, extraBrands) {
  const f = unglueQuery(q, extraBrands || []).replace(/(\d)[,](\d)/g, '$1.$2'), t = f.split(/[^a-z0-9.]+/).filter(Boolean);
  for (let i = 0; i < t.length; i++) if (MODEL_TOKEN.test(t[i])) {
    const run = [t[i]]; let j = i + 1; while (j < t.length && MODEL_TAIL.has(t[j])) { run.push(t[j]); j++; }
    const rest = t.slice(0, i).concat(t.slice(j)).filter(x => !BRAND_WORDS.has(x)); return {run, rest, only: rest.length === 0};
  }
  return null;
}
function docHasRun(text, run) {
  const d = unglueQuery(text, []).replace(/(\d)[,](\d)/g, '$1.$2').split(/[^a-z0-9.]+/).filter(Boolean).map(x => x.replace(/\.+$/, ''));
  for (let i = 0; i + run.length <= d.length; i++) if (run.every((r, k) => d[i + k] === r) && !(i + run.length < d.length && MODEL_TAIL.has(d[i + run.length]))) return true;   // 'a1' is not 'a1 mini'
  return false;
}
// results: [{id, score}] from search(); docs: [{id, text}] (title + model list). -> {results, run, only, dropped}
function rankByModel(q, results, docs, opts) {
  const mr = modelRun(q, opts && opts.extraBrands); if (!mr) return {results, run: null, only: false, dropped: 0};
  const by = Object.fromEntries(docs.map(d => [d.id, d])), has = r => docHasRun((by[r.id] || {}).text || '', mr.run);
  const named = results.filter(has), other = results.filter(r => !has(r));
  if (mr.only) return {results: named, run: mr.run, only: true, dropped: other.length};
  return {results: named.concat(other), run: mr.run, only: false, dropped: 0};
}
const emptyMsg = 'Nu am găsit nimic pentru căutarea ta. Încearcă un cuvânt mai simplu (de exemplu „hrană câine”, „acvariu”, „cadou”) sau alege una dintre opțiuni.';
if (typeof module !== 'undefined') module.exports = {unglueQuery, searchWithModel, fold, stem, toks, search, emptyMsg, parseSize, searchSized, modelRun, docHasRun, rankByModel};
