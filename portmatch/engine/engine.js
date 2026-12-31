/* gen/engine.js - ONE GENERIC SITE ENGINE (levers v13, L107).
   Inputs (consts defined before this file by build_site.py): DATA (products, roles, groups, intents, hosts), PACK (the domain pack: engine rules, aliases, series, gift hints, section rules, calc), SITE (domain text, slots, search words).
   Embedded before this file, byte for byte: CompatList SiteUX RecipeCalc GiftSafety SearchNorm.
   NO DOMAIN RULE LIVES HERE: every rule, threshold, message, role list and word comes from PACK.engine / SITE. The engine only interprets the rule KINDS (table, range_fit, requires, enum_fit; schema in RULE_KINDS.md; cart sums: engine.cart_checks) and calls the levers. */
const E = PACK.engine || {}, P = DATA.P, ROLE = DATA.ROLE || {}, GROUPS = DATA.GROUPS || [], INT = DATA.INT || [];
const LV = {block: 3, warn: 2, unknown: 1, fits: 0};
const MAIN = new Set(E.main_slots || []);
const $ = id => document.getElementById(id);
const esc = s => String(s === null || s === undefined ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const fold = SearchNorm.fold;
const get = (o, path) => { let v = o; const ks = String(path).split('.'); for (let i = 0; i < ks.length; i++) { const k = ks[i]; if (v === null || v === undefined) return undefined; if (k === '*') { if (!Array.isArray(v)) return undefined; const rest = ks.slice(i + 1).join('.'); return rest ? v.map(x => get(x, rest)) : v; } v = v[k]; } return v; };   // '*' maps over an array: sp.tube.e.*.mm
const fmtN = v => String(Math.round(v * 100) / 100).replace('.', ',');
const cut = (q, n) => { q = (q || '').replace(/\s+/g, ' ').trim(); n = n || 110; return q.length > n ? q.slice(0, n - 1) + '…' : q; };
const ALIAS_IDX = CompatList.aliasIndex(((PACK.model_aliases || {}).groups) || []);
const keyOf = CompatList.keyOf;
const aliasKeys = tok => new Set([keyOf(tok || '')].concat(ALIAS_IDX[keyOf(tok || '')] || []));

// ---------- templates and predicates (the rule language of the pack)
const FILTERS = {
  cut: (v, a) => cut(v, +a), fmt: v => (v === undefined || v === null || v === '' ? '' : fmtN(+v)), join: v => [].concat(v || []).join(', '),
  joinand: v => [].concat(v || []).map(x => fmtN(+x)).join(' și '), up: v => String(v === undefined || v === null ? '' : v).toUpperCase(), dims: v => (v || []).map(fmtN).join(' x '),
  lab: (v, a) => { const m = (E.labels || {})[a] || {}; return m[v] !== undefined ? m[v] : v; }, first: (v, a) => [].concat(v || []).slice(0, +a).join(', '),
  or: (v, a) => (v === undefined || v === null || v === '' ? a : v), plural: (v, a) => RecipeCalc.pluralRo(+v, a.split('/')[0], a.split('/')[1])
};
function tpl(s, ctx) {
  return String(s === undefined || s === null ? '' : s).replace(/\{([^{}]+)\}/g, (m, body) => {
    const parts = body.split('|'); let v = get(ctx, parts[0].trim());
    for (const f of parts.slice(1)) { const i = f.indexOf(':'), n = (i < 0 ? f : f.slice(0, i)).trim(), a = i < 0 ? '' : f.slice(i + 1), fn = FILTERS[n]; if (fn) v = fn(v, a); }
    return v === undefined || v === null ? '' : (typeof v === 'number' ? fmtN(v) : String(v));
  });
}
// a predicate value: a literal, or {path} read from ctx; {path, add: n} = that number plus n (a missing value stays missing)
const val = (x, ctx) => { if (!(x && typeof x === 'object' && !Array.isArray(x) && 'path' in x)) return x; const v = get(ctx, x.path); return x.add === undefined || v === undefined || v === null || v === '' ? v : +v + x.add; };
const isEmpty = v => v === undefined || v === null || v === '' || (Array.isArray(v) && !v.length);
function test(c, ctx) {
  if (c === undefined || c === null || c === true) return true;
  if (c.all) return c.all.every(x => test(x, ctx)); if (c.any) return c.any.some(x => test(x, ctx)); if ('not' in c) return !test(c.not, ctx);
  const v = get(ctx, c.p);
  for (const op of Object.keys(c)) {
    if (op === 'p') continue; const a = c[op], w = val(a, ctx);
    switch (op) {
      case 'eq': if (v === undefined || v === null || String(v) !== String(w)) return false; break;
      case 'ne': if (v !== undefined && v !== null && String(v) === String(w)) return false; break;
      case 'in': if (!(a || []).map(String).includes(String(v))) return false; break;
      case 'nin': if ((a || []).map(String).includes(String(v))) return false; break;
      case 'truthy': if (!!v !== !!a) return false; break;
      case 'falsy': if (!!v === !!a) return false; break;
      case 'empty': if (isEmpty(v) !== !!a) return false; break;
      case 'lt': if (!(+v < +w) || isEmpty(v) || isEmpty(w)) return false; break;
      case 'lte': if (!(+v <= +w) || isEmpty(v) || isEmpty(w)) return false; break;
      case 'gt': if (!(+v > +w) || isEmpty(v) || isEmpty(w)) return false; break;
      case 'gte': if (!(+v >= +w) || isEmpty(v) || isEmpty(w)) return false; break;
      case 'includes': if (!(Array.isArray(v) ? v.map(String).includes(String(w)) : (typeof v === 'string' && w !== undefined && v.includes(String(w))))) return false; break;
      case 'in_set': if (!((E.sets || {})[a] || []).map(String).includes(String(v))) return false; break;
      case 're': if (!new RegExp(a, 'i').test(String(v === undefined || v === null ? '' : v))) return false; break;
      default: break;
    }
  }
  return true;
}
// basis -> severity (SKILL 4): physical / standard / safety / identity may block; practice only warns; a list-based block needs a page quote; premise never blocks
const BASIS = Object.assign({physical: 'block', standard: 'block', safety: 'block', identity: 'block', list: 'block', practice: 'warn', premise: 'warn'}, E.basis_policy || {});
function capBasis(basis, lvl, quote) {
  if (!basis || lvl !== 'block') return lvl; const m = BASIS[basis] || 'unknown';
  if (m === 'warn') return 'warn'; if (m === 'unknown') return 'unknown'; if (basis === 'list' && !quote) return 'unknown'; return lvl;
}

// ---------- hosts (the device / system the buyer owns)
const HC = SITE.hosts || {};
const RAWHOSTS = HC.source ? (DATA[HC.source] || []) : [];
const hostValue = r => String(r[HC.value_field || 'k']) + (HC.variant_field && r[HC.variant_field] ? '|' + r[HC.variant_field] : '');
const HOSTLIST = RAWHOSTS.map(r => ({value: hostValue(r), k: String(r[HC.value_field || 'k']), v: HC.variant_field ? (r[HC.variant_field] || null) : null, label: String(r[HC.label_field || 'n']), tok: HC.token_field ? r[HC.token_field] : null, brand: HC.brand_field ? r[HC.brand_field] : null, group: HC.group_field ? r[HC.group_field] : '', raw: r}));
const HOSTBY = {}; HOSTLIST.forEach(h => { HOSTBY[h.value] = h; });
const hostLabelFor = (k, v) => { const h = HOSTBY[k + (v ? '|' + v : '')]; return h ? h.label : k; };
function hostEntry(sel) {
  if (!sel) return null; const s = String(sel), h = HOSTBY[s] || HOSTLIST.find(x => x.label === s || x.k === s.toLowerCase());
  if (h) return h; const a = s.split('|'); return {value: s, k: a[0], v: a[1] || null, label: hostLabelFor(a[0], a[1] || null), tok: null, brand: null, group: '', raw: {}};
}
const DER = E.derive || {};
function prepHost(h0) {
  const h = Object.assign({}, h0 || {}), out = Object.assign({}, h), conflicts = [], used = {}, idSlot = HC.slot || 'model';
  const H = hostEntry(h[idSlot] || (HC.slot_aliases || []).map(a => h[a]).find(Boolean)); out.H = H; out[idSlot] = H ? H.value : null;
  if (H) {
    (DER.from_host || []).forEach(F => {   // attributes written in the host table of the pack data (manufacturer table)
      const raw = get(H.raw, F.field); if (raw === null || raw === undefined) return; let dv = raw, ds = raw;
      if (F.kind === 'bool_yesno') { dv = raw ? 'yes' : 'no'; ds = dv; }
      const t = h[F.slot], same = Array.isArray(dv) ? (t && t.length === dv.length && t.every((x, i) => x === dv[i])) : String(t) === String(dv);
      if (!isEmpty(t) && !same) { conflicts.push({attr: F.slot, typed: t, derived: dv, ro: tpl(F.ro, {typed: Array.isArray(t) ? t.join(' x ') : (t === 'yes' ? 'da' : t === 'no' ? 'nu' : t), derived: Array.isArray(dv) ? dv.join(' x ') : dv, who: H.label, H, typedlab: (F.typed_labels || (E.labels || {})[F.slot] || {})[t] || t, derivedlab: (F.derived_labels || (E.labels || {})[F.slot] || {})[dv] || dv})}); used[F.slot] = 'conflict'; } else used[F.slot] = 'derivat';
      out[F.slot] = Array.isArray(dv) ? dv.slice() : dv;
    });
    (DER.copy_from_host || []).forEach(F => { out[F.slot] = get(H.raw, F.field); });
  }
  out._conflicts = conflicts; out._src = used; return out;
}
const SLOTIDS = Object.keys(SITE.slots || {});
const hostFilled = h => !!(h.H || SLOTIDS.some(id => id !== (HC.slot || 'model') && !isEmpty(h[id])));

const vq = v => (v && typeof v === 'object' && !Array.isArray(v) && 'v' in v) ? v.v : v;   // v15: a data value that carries its quote, {v, q}
const vqQuote = v => (v && typeof v === 'object' && !Array.isArray(v) && 'v' in v && v.q) ? String(v.q) : null;
const KIND = {
  table(r, ctx, add) {
    for (const c of r.cases || []) {
      if (!test(c.when, ctx)) continue;
      if (c.lvl) add(c.slot || r.slot, c.lvl, tpl(c.msg, ctx), c.quote ? get(ctx, c.quote) : null, c.basis || r.basis);
      if (r.mode !== 'all') break;
    }
  },
  range_fit(r, ctx, add) {   // v13: a value inside a range, with a tolerance band and an edge caveat; severity from the basis
    const M = r.msgs || {}, T = (k, ex) => tpl(M[k] !== undefined ? M[k] : DEFMSG.range[k], Object.assign({}, ctx, ex || {}));
    let x, missHost = false, missProd = false, xq = null; const env = {};
    if (r.x && r.x.expr) { for (const k of Object.keys(r.x.vars || {})) { const v = vq(pick(r.x.vars[k], ctx)); if (isEmpty(v) || isNaN(+v)) { if (isHostPath(r.x.vars[k])) missHost = true; else missProd = true; } else env[k] = +v; } if (!missHost && !missProd) { try { x = RecipeCalc.evalExpr(r.x.expr, env); } catch (e) { return; } } }
    else { const raw = pick(r.x, ctx), v = vq(raw); if (isEmpty(v) || isNaN(+v)) { if (isHostPath(r.x)) missHost = true; else missProd = true; } else { x = +v; xq = vqQuote(raw); } }   // v15: a {v, q} value is unwrapped; its q is the default quote
    const bound = v => { const b = vq(pick(v, ctx)); return isEmpty(b) || isNaN(+b) ? null : +b; }, R = r.range_from || r.range || {}, mn = bound(R.min), mx = bound(R.max);
    if (missHost) { if (M.missing_host) add(r.slot, 'unknown', T('missing_host'), null, r.basis); return; }
    if (missProd || (mn === null && mx === null)) return;
    const q = r.quote ? get(ctx, r.quote) : xq, eps = 1e-9, tol = +(r.tol || 0), E2 = r.edge || {}, ex = {x, min: mn, max: mx, unit: r.unit || '', range: (mn !== null && mx !== null ? fmtN(mn) + '-' + fmtN(mx) : mx !== null ? 'până la ' + fmtN(mx) : 'de la ' + fmtN(mn)) + (r.unit ? ' ' + r.unit : ''), q: q || '', edge_lo: E2.lo, edge_hi: E2.hi, v: env};   // {v.name} = the named inputs of x.expr
    let lvl, key;
    if (mn !== null && x < mn - eps) { if (tol && x >= mn - tol - eps) { lvl = 'warn'; key = 'tol_lo'; } else { lvl = r.out_lvl || 'block'; key = 'below'; } }
    else if (mx !== null && x > mx + eps) { if (tol && x <= mx + tol + eps) { lvl = 'warn'; key = 'tol_hi'; } else { lvl = r.out_lvl || 'block'; key = 'above'; } }
    else if (E2.lo !== undefined && x < E2.lo - eps) { lvl = r.edge_lvl || 'fits'; key = 'edge_lo'; }
    else if (E2.hi !== undefined && x > E2.hi + eps) { lvl = r.edge_lvl || 'fits'; key = 'edge_hi'; }
    else { lvl = 'fits'; key = 'ok'; }
    add(r.slot, lvl, T(key, ex), q, r.basis);
  },
  requires(r, ctx, add) {   // v13: when the product has X, the buyer's setup needs Y (unknown -> unknown; unmet -> would-be block capped by the basis)
    const M = r.msgs || {}, q = r.quote ? (get(ctx, r.quote) || null) : null, kn = r.known || (r.need && r.need.p ? {p: r.need.p, empty: false} : null);
    if (kn && !test(kn, ctx)) { if (M.unknown) add(r.slot, 'unknown', tpl(M.unknown, ctx), q, r.basis); return; }
    if (!r.need) return; if (test(r.need, ctx)) { if (M.met) add(r.slot, 'fits', tpl(M.met, ctx), q, r.basis); } else add(r.slot, 'block', tpl(M.unmet, ctx), q, r.basis);
  },
  enum_fit(r, ctx, add) {   // v13: standard enums (BSP / NPT, connector type, wavelength, hose pair)
    const hv = pick(r.host, ctx), M = r.msgs || {}, q = r.quote ? (get(ctx, r.quote) || null) : null;
    if (isEmpty(hv)) { if (M.missing_host) add(r.slot, 'unknown', tpl(M.missing_host, ctx), null, r.basis); return; }
    enumAdd(r, ctx, add, hv, pick(r.prod, ctx), q);
  },
};
const DEFMSG = {range: {ok: '{x} {unit}: în interval ({min}-{max}).', edge_lo: '{x} {unit}: în interval, dar la limita de jos.', edge_hi: '{x} {unit}: în interval, dar la limita de sus.', tol_lo: 'Atenție: {x} {unit}, puțin sub {min}.', tol_hi: 'Atenție: {x} {unit}, puțin peste {max}.', below: 'Nu se potrivește: {x} {unit}, sub {min}.', above: 'Nu se potrivește: {x} {unit}, peste {max}.'}};
function isHostPath(s) { return /^(?:h|H)(?:\.|$)/.test(typeof s === 'string' ? s : ((s && s.path) || '')); }
// value spec: literal | path | {const} | {path, agg, map, keep, num} | {lookup: path of a table, by: value spec, lo, hi, val} (v15)
function pick(s, ctx) {
  if (s === undefined || s === null) return undefined; if (typeof s === 'number' || typeof s === 'boolean') return s; if (typeof s === 'string') return get(ctx, s); if ('const' in s) return s.const;
  if ('re' in s) { const t = fold(String(get(ctx, s.on || 'p.t') || '')), m = new RegExp(s.re, 'i').exec(t); return m ? m[0] : undefined; }   // v19: the text of a pattern match on the FOLDED text of a path (a title word that names a feature); undefined = no match
  if ('lookup' in s) { const rows = get(ctx, s.lookup), by = vq(pick(s.by, ctx)); if (!Array.isArray(rows) || isEmpty(by) || isNaN(+by)) return undefined; const row = rows.find(x => +by >= +get(x, s.lo || 'lo') && +by <= +get(x, s.hi || 'hi')); return row ? vq(get(row, s.val || 'v')) : undefined; }   // v15: a value read from a table of the product (feeding table: dog weight -> g per day)
  let v = get(ctx, s.path);
  if (s.agg && Array.isArray(v)) { const n = v.map(Number).filter(x => x === x); v = !n.length ? undefined : s.agg === 'min' ? Math.min.apply(null, n) : s.agg === 'max' ? Math.max.apply(null, n) : s.agg === 'sum' ? n.reduce((a, b) => a + b, 0) : s.agg === 'count' ? v.length : v[0]; }
  if (s.map && v !== undefined && v !== null) { const k = String(v); v = k in s.map ? s.map[k] : (s.keep ? v : undefined); }
  if (s.num && !isEmpty(v)) v = Number(v); return v;
}
// enum_fit: compare the host value with the product value(s) of a standard enum
function enumAdd(r, ctx, add, hv, pvRaw, q) {
  const M = r.msgs || {}, al = r.aliases || {}, nrm = x => { let s = fold(String(x)).trim(); if (s in al) s = al[s]; return r.norm === 'key' ? keyOf(s) : s; }, mode = r.mode || 'eq', lab = v => r.labels ? tpl('{v|lab:' + r.labels + '}', {v}) : (mode === 'num' && !isEmpty(v) && !isNaN(+String(v).replace(',', '.')) ? fmtN(+String(v).replace(',', '.')) : String(v)), tol = +(r.tol || 0);   // v20 (L121): a number in Romanian («139,7»)
  const prods = (isEmpty(pvRaw) ? [] : [].concat(pvRaw)).filter(x => !isEmpty(x)), hvs = r.host_list ? [].concat(hv).filter(x => !isEmpty(x)) : [hv], nhs = hvs.map(nrm), nh = nhs[0], np = prods.map(nrm), wc = (r.wildcard || []).map(nrm);   // v15 host_list: the buyer's value may be a list; the product fits when one of its values is in it
  const ex = {host: hvs.join(', '), prod: prods.join(', '), host_lab: hvs.map(lab).join(' / '), prod_lab: prods.map(lab).join(' / '), q: q ? cut(q, 90) : ''};
  const T = (k, e2) => tpl(!ctx.H && M[k + '_nohost'] !== undefined ? M[k + '_nohost'] : M[k] !== undefined ? M[k] : (k === 'missing_prod' || k === 'out_of_enum' ? 'Nu știm: pagina nu scrie clar valoarea; verifică pe pagina produsului.' : M.block), Object.assign({}, ctx, ex, e2 || {}));
  let lvl, key;
  if (!np.length) { lvl = 'unknown'; key = 'missing_prod'; }
  else if (!nhs.length) { lvl = 'unknown'; key = M.missing_host !== undefined ? 'missing_host' : 'missing_prod'; }
  else if (r.enum && (!nhs.every(h => r.enum.map(nrm).includes(h)) || np.some(x => !wc.includes(x) && !r.enum.map(nrm).includes(x)))) { lvl = 'unknown'; key = M.out_of_enum !== undefined ? 'out_of_enum' : 'missing_prod'; }
  else if (np.some(x => wc.includes(x))) { lvl = 'fits'; key = M.fits_wild !== undefined ? 'fits_wild' : 'fits'; }
  else {
    const same = (a, b) => mode === 'num' ? Math.abs(+a - +b) <= tol + 1e-9 : mode === 'pair' ? (() => { const x = String(a).replace(/,/g, '.').split('/').map(Number), y = String(b).replace(/,/g, '.').split('/').map(Number); return x.length === y.length && x.every((v, i) => Math.abs(v - y[i]) <= tol + 1e-9); })() : a === b;
    if ((mode === 'num' && (nhs.some(h => isNaN(+h)) || np.some(x => isNaN(+x)))) || (mode === 'pair' && !nhs.concat(np).every(v => /^\d+(?:[.,]\d+)?\/\d+(?:[.,]\d+)?$/.test(v)))) { lvl = 'unknown'; key = 'missing_prod'; }
    else {
      const hit = np.find(x => nhs.some(h => same(h, x))), ml = r.match_lvl || {};   // match_lvl: the same value is not enough for a fit (a socket whose board also needs a CPU list)
      if (hit === undefined) { lvl = 'block'; key = 'block'; } else { lvl = ml[hit] || ml['*'] || 'fits'; key = lvl === 'fits' ? 'fits' : 'match_' + lvl; }
    }
  }
  add(r.slot, lvl, T(key), q, r.basis);
}

// ---------- technology guard (v19, L119): `engine.technology[]` = [{id, slot, host, prod?, role_map?, patterns?, roles?, enum?, wildcard?, labels, msgs, basis, quote?}]. A product that works with ONE technology
// (a consumable holder that works with one technology only; marine vs freshwater; one connector standard vs another) never fits a host of another one: block, whatever the other rules say.
// Product values: first matching title pattern (regex on the FOLDED title), then the role map, then the data path. Unknown on either side = no conflict (unknown is never a block).
const TECHS = E.technology || [], tnorm = x => fold(String(x)).trim();
function techValuesOf(T, p) {
  if (T.roles && !T.roles.includes(p.r)) return []; const ft = fold(p.t || ''), enm = (T.enum || []).map(tnorm);
  for (const pt of T.patterns || []) if ((!pt.roles || pt.roles.includes(p.r)) && new RegExp(pt.re, 'i').test(ft)) return [tnorm(pt.value)];
  if (T.role_map && T.role_map[p.r] !== undefined) return [].concat(T.role_map[p.r]).map(tnorm);
  if (T.prod) { const v = vq(get({p, sp: p.sp || {}}, T.prod)); if (!isEmpty(v)) return [].concat(v).map(tnorm).filter(x => !enm.length || enm.includes(x)); }
  return [];
}
function techConflict(T, p, ctx) {
  const hv = vq(get(ctx, T.host)); if (isEmpty(hv)) return null; const hs = tnorm(hv), enm = (T.enum || []).map(tnorm); if (enm.length && !enm.includes(hs)) return null;
  const vals = techValuesOf(T, p).filter(x => !enm.length || enm.includes(x)); if (!vals.length || vals.includes(hs) || vals.some(x => (T.wildcard || []).map(tnorm).includes(x))) return null;
  const lab = v => ((T.labels || {})[v] !== undefined ? T.labels[v] : v); return {ex: {host_lab: lab(hs), prod_lab: vals.map(lab).join(' / '), q: T.quote ? (get(ctx, T.quote) || '') : ''}};
}
// ---------- product state (v19, L119): `engine.product_state.states[]` = [{state, roles?, title_re, not_re?, note}] (regex on the folded title): a kit / semi-assembled / refurbished / parts-only product is never «gata de folosit»
const PSTATES = (E.product_state || {}).states || [];
function stateOf(p) { const ft = fold(p.t || ''); for (const s of PSTATES) { if (s.roles && !s.roles.includes(p.r)) continue; if (new RegExp(s.title_re, 'i').test(ft) && !(s.not_re && new RegExp(s.not_re, 'i').test(ft))) return s; } return null; }
// ---------- product classes (v20, L120): `engine.classify[]` = [{id, roles?, on: [paths], rows: [{re, v}]}]. ctx.cls[id] = the `v` of the first row whose pattern matches the FOLDED text of an `on` path,
// the paths tried in order (the title before a data field: a title that names the class wins over a coarse field), plus `src` = the path that matched. Rules read it as `cls.<id>.<field>`.
const CLSD = E.classify || [], CLSC = new Map();
function clsOf(p) {
  if (CLSC.has(p)) return CLSC.get(p); const out = {}, c0 = {p, sp: p.sp || {}};
  for (const C of CLSD) { if (C.roles && !C.roles.includes(p.r)) continue;
    for (const path of [].concat(C.on || 'p.t')) { const t = fold(String(vq(get(c0, path)) || '')); if (!t) continue; const row = (C.rows || []).find(rw => new RegExp(rw.re, 'i').test(t)); if (row) { out[C.id] = Object.assign({}, row.v, {src: path}); break; } } }
  CLSC.set(p, out); return out;
}
// v20.17 (L140, class B1): one page sells several VARIANTS (thickness, thread): `p.var = [{l: label, sp: {attr: value}}]` holds the values that differ.
// Each variant is evaluated with its own values. The same level in every variant = that level. A mix where some variant fits or warns = `warn`
// («depinde de variantă»: the buyer picks the right one, the text names them). No variant fits: all block = block, else unknown. Never `fits` when a variant does not fit.
function evalFit(p, h0) {
  if (!p.var || !p.var.length) return evalFit1(p, h0);
  const h = h0 && h0._prepped ? h0 : Object.assign(prepHost(h0), {_prepped: true}), M = E.msgs || {};
  const rs = p.var.map(v => ({v, f: evalFit1(Object.assign({}, p, {sp: Object.assign({}, p.sp || {}, v.sp || {}), var: null}), h)}));
  const lv = new Set(rs.map(x => x.f.lvl)), vs = rs.map(x => ({l: x.v.l, lvl: x.f.lvl, msg: x.f.msg}));
  if (lv.size === 1) {
    const f = rs[0].f, one = new Set(rs.map(x => x.f.msg)).size === 1;
    return Object.assign({}, f, {msg: one ? f.msg : rs.map(x => x.v.l + ': ' + x.f.msg).join(' '), parts: [].concat(...rs.map(x => x.f.parts || [])), variants: vs});
  }
  const ok = rs.filter(x => x.f.lvl === 'fits').concat(rs.filter(x => x.f.lvl === 'warn')), lvl = ok.length ? 'warn' : lv.has('unknown') ? 'unknown' : 'block';
  const by = ['fits', 'warn', 'unknown', 'block'].filter(l => lv.has(l)).map(l => SiteUX.LABELS[l].toLowerCase() + ': ' + rs.filter(x => x.f.lvl === l).map(x => x.v.l).join(', '));
  let msg = (lvl === 'warn' ? (M.variants_warn || 'Atenție: ') : '') + (M.variants_mixed || 'depinde de variantă') + ' — ' + by.join('; ') + '.' + (ok.length ? ' ' + ok[0].v.l + ': ' + ok[0].f.msg : '');
  msg = msg.charAt(0).toUpperCase() + msg.slice(1);
  return {lvl, msg, all: [{rule: 'variants', lvl, msg}], parts: [].concat(...rs.map(x => x.f.parts || [])),
          notes: [], conflicts: [], conflict: false, label: SiteUX.LABELS[lvl], bridge: rs.some(x => x.f.bridge), variants: vs};
}
function evalFit1(p, h0) {
  const h = h0 && h0._prepped ? h0 : Object.assign(prepHost(h0), {_prepped: true}), sp = p.sp || {}, parts = [], H = h.H, role = p.r;
  const ctx = {p, sp, h, H, src: h._src, vars: {}, append: [], xnotes: [], conflicts: [], bridge: false, cls: clsOf(p)};
  const add = (slot, lvl, msg, quote, basis) => { const l2 = capBasis(basis, lvl, quote); const mn = MAIN.has(slot) || !!ctx.mainRule; parts.push({slot, rule: slot, lvl: l2, msg, quote: quote || null, basis: basis || null, main: mn, optional: !mn}); };   // v19: a rule of kind host_requirement is always MAIN. Any explicit unknown part (main or not) keeps the verdict from fits (SiteUX.aggregateVerdict, lead decision 2026-12-11)
  const cfDone = {};   // class N38w (wheels 30w): a value the page gives TWICE, different (p.cf), is «nu știm» for the rules that read it, never dropped with them
  for (const r of E.rules || []) {
    if (r.roles && !r.roles.includes(role)) continue;
    const cfa = (p.cf || []).find(a => r.prod === 'sp.' + a && isEmpty(sp[a]));
    if (cfa) { if (!cfDone[r.slot]) { cfDone[r.slot] = 1; add(r.slot, 'unknown', (E.texts || {}).conflict_value || 'Nu știm: pagina scrie valori diferite pentru aceeași măsură; verifică pe pagina produsului sau întreabă magazinul.', null, r.basis); } continue; }
    if (r.applies && !test(r.applies, ctx)) continue;
    if (r.requires && !test(r.requires, ctx)) continue;
    ctx.mainRule = !!(r.main || r.kind === 'host_requirement');
    ctx.vars = {}; Object.keys(r.vars || {}).forEach(k => { const v = r.vars[k]; ctx.vars[k] = test(v.when, ctx) ? tpl(v.then, ctx) : tpl(v.else || '', ctx); });
    (KIND[r.kind] || (() => {}))(r, ctx, add);
  }
  ctx.mainRule = true;
  for (const T of TECHS) { const c = techConflict(T, p, ctx); if (c && !parts.some(x => x.slot === (T.slot || T.id) && x.lvl === 'block')) add(T.slot || T.id, 'block', tpl((T.msgs || {}).block || 'Nu se potrivește: tehnologia produsului nu e a ta.', Object.assign({}, ctx, c.ex)), c.ex.q || null, T.basis || 'physical'); }   // v19
  const res = SiteUX.aggregateVerdict(parts.map(x => ({slot: x.slot, lvl: x.lvl, main: x.main, optional: x.optional, msg: x.msg})));
  let lvl = res.lvl, all = parts.filter(x => x.lvl), notes = [], msg = '';
  const filled = hostFilled(h), ND = E.no_dependency || {};
  if (!lvl) {
    if ((ND.roles || []).includes(role) && filled) {
      // 10b (L113): `Nu depinde de ...` is never said of a product whose title / page text names a device brand or family or a vehicle part (GiftSafety.hostDependence with the pack gift_hints); other brand = block (identity), else unknown
      const dep = ND.identity ? GiftSafety.hostDependence(prodOf(p), GH) : null;
      if (dep) { const hv = GiftSafety.brandGuard(prodOf(p), GH, hostBrandOf(H)) || GiftSafety.hostVerdict(dep, H ? (H.brand || H.label) : null); lvl = capBasis('identity', hv.verdict, p.t); msg = hv.ro; all = [{rule: 'identity', lvl, msg}]; }
      else { lvl = 'fits'; msg = ND.msg_fits || ''; all = []; const tm = TECHS.map(T => { const v = (T.msgs || {}).independent ? techValuesOf(T, p) : []; return v.length ? tpl(T.msgs.independent, {prod_lab: v.map(x => ((T.labels || {})[x] !== undefined ? T.labels[x] : x)).join(' / ')}) : null; }).find(Boolean); if (tm) msg = tm; }   // v19: «nu depinde» names the technology it still depends on
    }
    else { lvl = 'unknown'; all = []; msg = filled ? E.msgs.nothing_related : E.msgs.empty_host; }
  } else {
    if (lvl === 'fits') { notes = all.filter(x => x.lvl !== 'fits').map(x => x.msg); all = all.filter(x => x.lvl === 'fits'); } else notes = all.filter(x => x.lvl === 'fits').map(x => x.msg);
    if (lvl === 'unknown' && res.warnings && res.warnings.length) notes = res.warnings.map(w => w.msg).concat(notes);   // L103: an independent warning is never lost
    if (lvl === 'block') notes = all.filter(x => x.lvl === 'warn').map(x => x.msg).concat(notes);
    all.sort((a, b) => LV[b.lvl] - LV[a.lvl]);
    const pick = lvl === 'block' ? all.filter(x => x.lvl === 'block') : lvl === 'unknown' ? all.filter(x => x.lvl === 'unknown') : lvl === 'warn' ? all.filter(x => x.lvl === 'warn') : all;
    msg = pick.slice(0, E.msg_parts || 99).map(x => x.msg).join(' ');
  }
  const MC = E.magnet_case;   // an accessory that only works through a magnet ring: never a plain fit while the buyer's case is unknown or has no magnets (SiteUX.magnetCaseVerdict)
  if (MC && MC.roles.includes(role) && lvl === 'fits' && h[MC.host_slot] === MC.yes && (!MC.applies || test(MC.applies, ctx))) { const mc = SiteUX.magnetCaseVerdict('fits', {mag: h[MC.host_slot], cs: h[MC.case_slot]}); if (mc && mc.msg) { lvl = mc.lvl; msg = mc.msg + (msg ? ' ' + msg : ''); all = all.concat([{slot: 'magcase', rule: 'magcase', lvl: mc.lvl, msg: mc.msg}]); } }
  // v17 (L118): the brand / family guard for EVERY role: a product that names a device brand (GiftSafety.brandsNamed) other than the chosen host's is never `fits` / `warn`;
  // block when the page says it is only for that brand (device-bound role), else unknown with the reason. Applied after the rules, so no rule (or a missing rule) can let it through.
  if (H && lvl !== 'block') { const bg = GiftSafety.brandGuard(prodOf(p), GH, hostBrandOf(H)); if (bg && (bg.verdict === 'block' || lvl === 'fits' || lvl === 'warn')) { lvl = capBasis('identity', bg.verdict, p.t); msg = bg.ro; all = [{rule: 'brand_guard', lvl, msg}]; notes = []; } }
  const qtyNote = [], Q = E.quantity;
  if (Q && h[Q.slot] && (Q.roles || []).includes(role)) {
    const need = +h[Q.slot], po = {unit: Q.unit, packWord: Q.pack_word[0], packWords: Q.pack_word[1], price: p.p, currency: curOf(p)};
    if (Q.sizes) {
      const wg = get(ctx, Q.sizes) || [];
      if (wg.length === 1) { const pc = SiteUX.packCount(need, wg[0], po); if (pc) msg += (msg ? ' ' : '') + pc.ro; }
      else if (wg.length > 1) { const pcs = wg.map(w => SiteUX.packCount(need, w, {unit: Q.unit}).ro); qtyNote.push(tpl(Q.multi_note, {sizes: wg.join(', ')}) + ' ' + pcs.slice(0, 3).join(' ')); }
      else { const pc = SiteUX.packCount(need, null, po); if (pc) qtyNote.push(pc.ro); }
    } else {
      const n = get(ctx, Q.size), qq = get(ctx, Q.quote);
      if (n) { const pc = SiteUX.packCount(need, n, po); if (pc) msg += (msg ? ' ' : '') + pc.ro + (qq ? ' ' + tpl(Q.quote_note, {q: cut(qq, 40)}) : ''); } else qtyNote.push(tpl(Q.unknown_note, {need}));
    }
  }
  if (ctx.append.length) msg += (msg ? ' ' : '') + ctx.append.join(' ');   // calc rules: whole packs appended to the text
  const sto = stateOf(p); if (sto && sto.note) ctx.xnotes.push(sto.note);   // v19: the buyer is told it is a kit / semi-assembled / refurbished product
  const cfl = h._conflicts.concat(ctx.conflicts);
  return {lvl, msg, all: all.map(x => ({rule: x.rule, lvl: x.lvl, msg: x.msg})), parts, notes: notes.concat(qtyNote, ctx.xnotes), conflicts: cfl, conflict: cfl.length > 0, label: SiteUX.LABELS[lvl], bridge: ctx.bridge};
}

// ---------- host checks (10b, L113): rules about the buyer's OWN device against what the buyer typed (an object against the bed of the chosen printer); the same contain kind, no product involved
const HCHK = E.host_checks || [];
function hostChecks(h) {
  const out = [];
  for (const r of HCHK) { const ctx = {p: {}, sp: {}, h, H: h.H, src: h._src, vars: {}, append: [], xnotes: [], conflicts: [], bridge: false}; (KIND[r.kind] || (() => {}))(r, ctx, (slot, lvl, msg, quote, basis) => out.push({id: r.id, lvl: capBasis(basis, lvl, quote), msg, label: SiteUX.LABELS[capBasis(basis, lvl, quote)]})); }
  return out;
}
// ---------- section filters (intent parts) and the gift list
const SECT = PACK.intent_section_rules || [];
function kwFilter(kw, p, intentId) {
  const sp = p.sp || {}, F = (E.kw_filters || {})[kw];
  let ok = true;
  if (kw) ok = F ? test(F, {p, sp}) : new RegExp(kw, 'i').test(p.t);
  if (!ok) return false;
  for (const r of SECT) {   // L101: a section checks role AND technology / material
    if (r.role && r.role !== p.r) continue; if (r.kw !== undefined && r.kw !== null && r.kw !== kw) continue; if (r.intent && intentId && r.intent !== intentId) continue;
    if (GiftSafety.sectionMismatch([{t: p.t, role: p.r, sp}], [Object.assign({}, r, {role: null})]).length) return false;
  }
  return true;
}
const GH0 = PACK.gift_hints || {}, GC = E.gift || {};
// v17 (L118): the brand vocabulary of the guard = the pack's host_brands + the brands of the host table (any brand_field); GiftSafety.brandGuard / hostDependence read it
const GH = Object.assign({}, GH0, {host_brands: [...new Set((GH0.host_brands || []).concat(HOSTLIST.map(h => h.brand).filter(Boolean).map(b => String(b))))]});
const prodOf = p => ({title: p.t, role: p.r, models: modelsOf(p).map(m => m.tok || m.q || m.k), brand: p.b, desc: p.d, dn: p.dn, cs: p.cs});
const hostBrandOf = H => H ? {label: H.label, brand: H.brand || '', group: H.group || '', tok: H.tok || '', k: H.k} : null;
function giftList(opts) {
  opts = opts || {}; const hostCtx = opts.host || null, accept = new Set(opts.accept_states || GC.accept_states || []);
  const items = P.filter(p => !GC.roles || GC.roles.includes(p.r)).map(p => {
    const sp = p.sp || {}, c = {p, sp, h: hostCtx || {}, opts};
    let fin = GC.finished_when ? test(GC.finished_when, c) : !!(p.finished && !p.needsHost);
    if (fin && GiftSafety.hostDependence(prodOf(p), GH)) fin = false;
    if (fin) { const so = stateOf(p); if (so && !accept.has(so.state)) fin = false; }   // v19: a kit / semi-assembled / refurbished product is a gift only when the gift intent accepts that state
    return Object.assign({}, p, {finished: fin, needsHost: !fin, price: pval(p), hasSpec: Object.keys(sp).length > 0, brand: p.b});
  }).filter(p => p.finished);
  const grp = new Map(); items.forEach(p => { const k = fold(p.t).replace(/\s+/g, ' ').trim() + '|' + p.r, g = grp.get(k); if (!g) { grp.set(k, Object.assign({}, p, {dups: 1})); return; }   // v19: the same title listed twice (two prices) is ONE card with a price range
    const lo = [g.price, p.price].filter(x => x !== null && x !== undefined); const prices = lo.concat(g.pmax ? [g.pmax] : []); const cheap = p.price !== null && p.price !== undefined && (g.price === null || g.price === undefined || p.price < g.price) ? p : g;
    grp.set(k, Object.assign({}, cheap, {dups: g.dups + 1, pmax: Math.max.apply(null, prices.concat([p.pmax || 0])), price: lo.length ? Math.min.apply(null, lo) : null})); });
  items.length = 0; grp.forEach(v => items.push(v));
  const bs = GiftSafety.budgetSplit(items, opts.budget === undefined ? null : opts.budget, p => p.price);
  const plan = SiteUX.giftPlan(bs.within, {brand: opts.brand, sort: opts.sort, offset: opts.offset, limit: opts.limit || 12});
  const unk = bs.unknown.filter(p => !opts.brand || fold(p.brand || '') === fold(opts.brand)).map(p => Object.assign({}, p, {priceUnknown: true, priceNote: GiftSafety.priceNote(p)}));
  const out = plan.safe.slice(); out.unknown = unk; out.total = plan.total; out.hasMore = plan.hasMore; out.nextOffset = plan.nextOffset; out.moreButton = plan.moreButton; out.note = plan.note; out.budgetNote = bs.note_ro;
  return out;
}

// ---------- calculator (pack calc: one rule or several `rules`; the first whose required inputs are given runs; whole packs from sizes that exist in the catalog, per `pack_sizes_key`)
const CALC = E.calc ? (E.calc.rules || [E.calc.rule]) : [];
// 10b (L113): `calc.material` = {field, roles, label, none_label, hint}: the buyer picks the material (a select in the calculator box) and the whole packs come ONLY from the sizes of that material; none picked = every size, with the hint to pick one
const CMAT = E.calc && E.calc.material;
const catSizes = (key, mat) => { const sp = (E.calc.sizes || {})[key] || {path: E.calc.sizes_path, noun: E.calc.noun, roles: null}; return {noun: sp.noun || E.calc.noun, sizes: RecipeCalc.catalogSizes(P.filter(p => (!sp.roles || sp.roles.includes(p.r)) && (!CMAT || !mat || get({p, sp: p.sp || {}}, CMAT.field) === mat)).map(p => get({p, sp: p.sp || {}}, sp.path) || []))}; };
const CATSIZES = E.calc && E.calc.sizes_path ? catSizes(null).sizes : [];
const calcMaterials = () => CMAT ? [...new Set(P.filter(p => !CMAT.roles || CMAT.roles.includes(p.r)).map(p => get({p, sp: p.sp || {}}, CMAT.field)).filter(Boolean))].sort() : [];
function recipeCalc(inp, mat) {
  inp = inp || {}; const rule = CALC.find(r => (r.inputs || []).every(i => i.optional || i.default !== undefined || !isEmpty(inp[i.key]))) || CALC[0], r = RecipeCalc.evaluate(rule, inp);
  if (r.ok) r.outputs.forEach(o => { if (o.pack_sizes_key) { const c = catSizes(o.pack_sizes_key, mat || null); o.packs = RecipeCalc.wholePacks(o.value, c.sizes, null, c.noun, null, o.unit || null); o.material = mat || null; } });
  return r;
}

// ---------- cart sums (v15): `engine.cart_checks` = [{id, slot, roles, item, limit, unit, basis, msgs}]. A sum over the items the buyer put on HIS OWN list (not the shop cart) against one host limit
// (plate weights vs the bar's load, plate thicknesses vs the sleeve length). Over the limit = would-be block capped by the basis; a missing limit or an item without the value = unknown (never block on a missing value).
const CARTC = E.cart_checks || [];
function cartEval(items, h0) {
  const h = h0 && h0._prepped ? h0 : Object.assign(prepHost(h0), {_prepped: true}), out = [], eps = 1e-9;
  for (const r of CARTC) {
    const M = r.msgs || {}; let sum = 0, n = 0, nm = 0;
    for (const it of items || []) {
      const p = it.p || P[it.pi]; if (!p || (r.roles && !r.roles.includes(p.r))) continue; const q = it.qty === undefined || it.qty === null ? 1 : +it.qty; if (!(q > 0)) continue; n += q;
      const v = vq(pick(r.item, {p, sp: p.sp || {}, h, H: h.H})); if (isEmpty(v) || isNaN(+v)) nm += q; else sum += q * +v;
    }
    if (!n) continue;
    const lv = vq(pick(r.limit, {h, H: h.H})), lim = isEmpty(lv) || isNaN(+lv) ? null : +lv, ex = {sum, limit: lim, n, n_missing: nm, unit: r.unit || ''}, T = k => tpl(M[k] !== undefined ? M[k] : (M.over || ''), ex);
    let lvl, key;
    if (lim === null) { lvl = 'unknown'; key = 'missing_host'; }
    else if (sum > lim + eps) { lvl = capBasis(r.basis, 'block', r.quote ? 'q' : null); key = 'over'; }   // the part that is known already exceeds the limit: certain, whatever the missing items add
    else if (nm) { lvl = 'unknown'; key = 'missing_item'; }
    else { lvl = 'fits'; key = 'ok'; }
    out.push({id: r.id, slot: r.slot || r.id, lvl, msg: T(key), sum, limit: lim, n, n_missing: nm, basis: r.basis || null, label: SiteUX.LABELS[lvl]});
  }
  return out;
}
const cartRoles = new Set(CARTC.reduce((a, r) => a.concat(r.roles || []), []));

// ---------- search
const toks = s => SearchNorm.toks(fold(s).replace(/\+/g, ' plus '));
const SC = SITE.search || {};
const SYN = SC.synonyms || [];
const ed1 = (a, b) => { if (a === b) return true; if (Math.abs(a.length - b.length) > 1) return false; let i = 0; while (i < a.length && i < b.length && a[i] === b[i]) i++; if (a.length === b.length) return a.slice(i + 1) === b.slice(i + 1) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2)); return a.length > b.length ? a.slice(i + 1) === b.slice(i) : b.slice(i + 1) === a.slice(i); };
const docText = p => [p.t, p.b || '', ROLE[p.r] || '', (SC.role_aliases || {})[p.r] || ''].concat((SC.extra_text || []).map(f => get({p, sp: p.sp || {}}, f) || '')).join(' ');
const HOST_SLOT = HC.slot || 'model', MODELS_PATH = ((E.rules || []).find(r => r.kind === 'model_list') || {}).models || 'sp.models';   // v15: the identity slot and the place of the model lists come from the config / the rule, not from a fixed name
const modelsOf = p => get({p, sp: p.sp || {}}, MODELS_PATH) || [];
const docs = P.map((p, i) => ({id: i, tk: toks(docText(p))}));
const vocab = new Set(); docs.forEach(d => d.tk.forEach(t => vocab.add(t)));
const modelDocs = P.map((p, i) => ({id: i, text: p.t, text2: p.t + ' ' + modelsOf(p).map(m => (m.tok || '') + ' ' + (m.k || '')).join(' ')}));
function search(q, docsX) {
  const ex = SiteUX.expandQuery(q, SYN), groups = ex.groups.map(g => g.map(a => toks(a)).filter(x => x.length)).filter(g => g.length); if (!groups.length) return [];
  const out = [];
  for (const d of docsX) {
    let hit = 0, fuzzy = 0;
    for (const g of groups) { let ok = false, fz = false; for (const alt of g) { if (alt.every(t => d.tk.some(x => x === t || (t.length >= 4 && x.startsWith(t)) || (t.length >= 4 && t.startsWith(x) && x.length >= 4)))) { ok = true; break; } if (alt.every(t => t.length >= 4 && d.tk.some(x => x.length >= 4 && ed1(x, t)))) fz = true; } if (ok) hit++; else if (fz) { hit++; fuzzy++; } }
    if (hit) out.push({id: d.id, score: hit / groups.length - fuzzy * 0.01 + (hit === groups.length ? 1 : 0), all: hit === groups.length});
  }
  const full = out.filter(x => x.all); return (full.length ? full : out).sort((a, b) => b.score - a.score);
}
const idocs = INT.map((x, i) => ({id: i, tk: toks(x.name + ' ' + x.ph.join(' '))}));
// ---------- currency (v15): SITE.shop.currency = 'USD' | {code, symbol, after}; SITE.shop.rates = {date, to_ron: {USD: 4.5}} (RON per 1 unit) is OPTIONAL and only used when it carries a date.
// A product keeps its price `p` in ITS currency (`cur` field, default the shop currency); the budget filter works in the shop currency; a price that cannot be compared (other currency, no rate) is never hidden: it is shown with a note.
const SHP = SITE.shop || {}, CUR = (c => (c && typeof c === 'object') ? {code: String(c.code || 'lei'), symbol: String(c.symbol || c.code || 'lei'), after: c.after !== false} : {code: String(c || 'lei'), symbol: String(c || 'lei'), after: true})(SHP.currency);
const RATES = (SHP.rates && SHP.rates.date && SHP.rates.to_ron) ? SHP.rates : null;
const isRon = c => /^(lei|ron)$/i.test(String(c)), sameCur = (a, b) => String(a).toLowerCase() === String(b).toLowerCase();
const curOf = p => (p && p.cur) || CUR.code;
const rateRon = c => isRon(c) ? 1 : (RATES && RATES.to_ron[String(c).toUpperCase()] > 0 ? +RATES.to_ron[String(c).toUpperCase()] : null);
const convert = (v, from, to) => { if (sameCur(from, to) || (isRon(from) && isRon(to))) return v; const a = rateRon(from), b = rateRon(to); return a && b ? v * a / b : null; };
const pval = p => (p === null || p === undefined || p.p === null || p.p === undefined) ? null : convert(+p.p, curOf(p), CUR.code);   // the price in the SHOP currency (null = unknown or not convertible)
const num2 = x => x.toLocaleString('ro-RO', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const moneyIn = (x, cur) => sameCur(cur, CUR.code) ? (CUR.after ? num2(x) + ' ' + CUR.symbol : CUR.symbol + num2(x)) : num2(x) + ' ' + cur;
const money = (x, cur) => x == null ? 'preț necunoscut' : moneyIn(x, cur || CUR.code);
function priceText(p) {   // the price as the card shows it: in the product's currency, plus an estimate in lei labelled with the rate date when the config has a dated rate
  if (!p || p.p === null || p.p === undefined) return 'preț necunoscut'; const cur = curOf(p); let t = moneyIn(+p.p, cur);
  if (p.dups > 1 && p.pmax > p.p) t = 'de la ' + t + ' (' + p.dups + ' variante, până la ' + moneyIn(+p.pmax, cur) + ')';
  if (!isRon(cur) && rateRon(cur) !== null) t += ' (≈ ' + num2(+p.p * rateRon(cur)) + ' lei, curs din ' + RATES.date + ')';
  return t;
}
const budgetLabel = () => CUR.code;
function inBudget(p, min, max) {   // 'yes' | 'no' | 'unknown' (unknown = no price, or a currency without a rate: never hidden, shown with a note)
  const lo = +min > 0 ? +min : 0, hi = +max > 0 ? +max : 0; if (!lo && !hi) return 'yes'; const v = pval(p); if (v === null) return 'unknown';
  return (lo && v < lo) || (hi && v > hi) ? 'no' : 'yes';
}
const TXT = SITE.texts || {};
const CT = Object.assign({cart_title: 'Lista mea (verificăm sumele)', cart_add: 'Adaugă în listă', cart_remove: 'Scoate', cart_empty: 'Lista e goală: adaugă produse și verificăm suma față de ce ai tu.', cart_note: 'Lista e doar aici, în pagină: nu e coșul magazinului.'}, TXT);
function priceNoteOf(p) {   // why the price cannot be checked against the budget (null = it can)
  if (!p || p.p === null || p.p === undefined) return GiftSafety.priceNote(p || {}); if (pval(p) !== null) return null;
  return tpl(TXT.price_other_currency || 'Prețul e în {cur}, iar bugetul e în {shop}: fără curs nu le comparăm.', {cur: curOf(p), shop: CUR.code});
}
const BUDGET_OPTS = {words: isRon(CUR.code) ? ['lei', 'ron'] : [CUR.code.toLowerCase()], label: CUR.code};
const st = {cart: [], group: null, role: null, intent: null, shown: 80, auto: {}, fromQ: false, giftOff: 0};
const HTOK = []; HOSTLIST.forEach(h => {   // token runs a buyer may write for a host (the label with and without an optional brand prefix word)
  const base = HC.query_tokens === 'label' ? h.label : (h.tok || h.label), forms = [base];
  if (HC.query_drop_prefix && HC.query_tokens === 'label') { const dropped = base.replace(new RegExp('^(' + HC.query_drop_prefix.join('|') + ')\\s+', 'i'), ''); if (dropped !== base) forms.push(dropped); }
  forms.forEach(f => HTOK.push({h, v: toks(f).filter(t => !(HC.variant_words || []).includes(t))}));
});
const BRANDWORDS = new Set(SC.brand_words || []);
// v17 (L118): the role the query names (a budget query naming the role lists that role first): the head word of SITE.search.role_aliases[role] (or a synonym of it) is in the query
function rolesNamed(q) {
  const tk = toks(q), out = new Set(); if (!tk.length) return out;
  for (const r of Object.keys(ROLE)) { const al = (SC.role_aliases || {})[r]; if (!al) continue; const head = toks(al)[0]; if (!head) continue;
    const grp = (SYN.find(g => g.some(x => toks(x).includes(head))) || [head]).reduce((a, x) => a.concat(toks(x)), []); if (tk.some(t => t === head || grp.includes(t))) out.add(r); }
  return out;
}
// v19 (L119): MODEL SETS in a query (search only; never the host): «a-b», «a sau b», «a, b» = a union of models; a spelled-out name («x ultra») through the alias groups of the pack; a form with a plus sign through the pack
// `search_model_forms` ({typed form: [host tokens]}). -> {hosts, label, rest, multi, via} | null. A single exact host name is left to queryModel (same behaviour as before).
const SMF = PACK.search_model_forms || {}, hostsOfTok = t => HOSTLIST.filter(h => h.tok && (keyOf(h.tok) === keyOf(t) || aliasKeys(h.tok).has(keyOf(t))));
function queryModelSet(q) {
  const f = fold(q).replace(/(\d),(\d)/g, '$1.$2'); if (!f) return null;
  const parts = f.split(/\s+(?:sau|si|or|and)\s+|\s*[\/,&]\s*|(?<=[a-z]\d[a-z.]*)\s*-\s*(?=[a-z]*\d)/).map(x => x.trim()).filter(Boolean), found = [], rest = []; let via = null;
  for (const part of parts) {
    let w = part.split(/\s+/).filter(Boolean), done = false;
    for (let n = Math.min(3, w.length); n >= 1 && !done; n--) for (let i = 0; i + n <= w.length && !done; i++) {
      const run = w.slice(i, i + n).join(' '), form = SMF[run];
      let hs = form ? [].concat(form).reduce((a, t) => a.concat(hostsOfTok(t)), []) : [];
      if (hs.length) via = via || 'form'; else { const qm = queryModel(run); if (qm && qm.host && !qm.rest.length) hs = [qm.host]; }
      if (!hs.length && /\d/.test(run)) { hs = hostsOfTok(run.replace(/\s+/g, '')).concat(hostsOfTok(run)); if (hs.length) via = via || 'alias'; }
      if (hs.length) { hs.forEach(h => { if (!found.includes(h)) found.push(h); }); w = w.slice(0, i).concat(w.slice(i + n)); done = true; }
    }
    rest.push.apply(rest, w);
  }
  if (!found.length) return null;
  return {hosts: found, label: found.map(h => h.label).join(' / '), rest: rest.filter(x => !BRANDWORDS.has(x)), multi: found.length > 1, via};
}
// v19 (L119): a query that is only a NUMBER with its unit («2.85», «1,75 mm», «405 nm») lists the products whose data field (or title) states exactly that number, never every product that has a «2» or an «85» somewhere.
// SITE.search.number_filters = [{re (with ONE group = the number, applied to the folded query with decimal comma = point), field (array or scalar path), roles?, title (also match the number in the title), label, none}]
function numberFilter(q) {
  const f = fold(q).trim().replace(/(\d),(\d)/g, '$1.$2');
  for (const R of SC.number_filters || []) {
    const m = new RegExp(R.re, 'i').exec(f); if (!m) continue; const n = m[1], rx = new RegExp('(?<![\\d.])' + n.replace(/\./g, '\\.') + '(?![\\d])');
    const idx = []; P.forEach((p, i) => { if (R.roles && !R.roles.includes(p.r)) return; const vals = [].concat(get({p, sp: p.sp || {}}, R.field) || []).map(x => String(x).replace(',', '.'));
      if (vals.includes(n) || (R.title && rx.test(fold(p.t).replace(/(\d),(\d)/g, '$1.$2')))) idx.push(i); });
    return {n, idx, note: tpl(R.label || 'Produse care scriu {n}.', {n}), none: tpl(R.none || 'Nu avem produse care să scrie «{n}» în titlu sau în fișa din magazin.', {n})};
  }
  return null;
}
function queryModel(q) {   // the longest exact token run of a host name in the query (a name never also matches a shorter one); the variant only when written
  const t = toks(SearchNorm.unglueQuery(q, SC.unglue_brands || [])); let best = null;
  for (const x of HTOK) { const v = x.v; if (!v.length) continue; for (let i = 0; i + v.length <= t.length; i++) if (v.every((y, j) => t[i + j] === y)) { if (!best || v.length > best.len) best = {h: x.h, len: v.length, at: i}; } }
  if (!best) return null; const vw = (HC.variant_words || []), nets = t.filter(x => vw.includes(x));
  const rest = t.slice(0, best.at).concat(t.slice(best.at + best.len)).filter(x => !BRANDWORDS.has(x) && !vw.includes(x));
  const variants = HOSTLIST.filter(x => x.k === best.h.k), net = nets.length === 1 ? nets[0] : (variants.length === 1 ? variants[0].v : null), value = best.h.k + (net ? '|' + net : '');
  const run = t.slice(best.at, best.at + best.len), nxt = t[best.at + best.len], brandTok = toks(best.h.brand || ''), alnum = run.some(x => /[a-z]/.test(x) && /\d/.test(x)), words = run.some(x => !/^\d+$/.test(x));
  // a suggestion only for a distinctive exact name: several words or a letters+digits token (a model code), or a lone word / number together with the brand (brand + model); never from a lone generic word or number;
  // not when the name is cut (the next token is «plus», one letter, or the start of a longer host word)
  const brandIn = brandTok.length && brandTok.some(x => t.includes(x)), cut = nxt !== undefined && (nxt === 'plus' || nxt.length === 1 || HOSTLIST.some(x => { const w = toks(x.tok || x.label); const i = w.findIndex((y, j) => run.every((z, k) => w[j + k] === z)); return i >= 0 && w[i + run.length] && w[i + run.length] !== nxt && w[i + run.length].startsWith(nxt); }));
  const distinct = !cut && ((run.length >= 2 && words && run.some(x => x.length >= 4 || /\d/.test(x))) || (alnum && run.join('').length >= 3) || brandIn);
  return {key: best.h.k, value, net, rest, label: hostLabelFor(best.h.k, net), host: best.h, distinct};
}

// ---------- UI
// ---------- (2026-11-29) the page UI (cards, aside, render, DOM wiring) was cut out: this file is the DATA engine only.
// The buyer page is made later from the data; the old UI code is in git history (commit before «engine: data only»).
function intentRules(qraw, ids) {   // SITE.search.intent_rules: a query shape decides which intent is offered ('conector 3/4' is a thread question, not the click-system intent)
  const f = fold(qraw); let out = ids.slice();
  for (const r of SC.intent_rules || []) { if (!new RegExp(r.match, 'i').test(f) || (r.with_size && !/\d/.test(f)) || (r.unless && new RegExp(r.unless, 'i').test(f))) continue; out = out.filter(i => INT[i].id !== r.not_intent); const k = INT.findIndex(x => x.id === r.intent); if (k >= 0 && !out.includes(k)) out.unshift(k); }
  return out;
}
function partitionRows(rows, showBlocked) { return SiteUX.partitionVisible(rows.map(r => r.f.bridge ? Object.assign({}, r, {p: Object.assign({}, r.p, {bridge: true})}) : r), {showBlocked: !!showBlocked, bridgeRoles: SC.bridge_roles || []}); }   // an adapter (adapter_bridge rule) is kept visible with its verdict even when it does not fit
window.__test = {queryModelSet, queryModel, numberFilter, techValuesOf, stateOf, clsOf, hostChecks, calcMaterials, KINDS: Object.keys(KIND), priceText, inBudget, pval, budgetLabel, priceNoteOf, modelDocs, MODELS_PATH, HOST_SLOT, cartEval, pick, partitionRows, evalFit, search, toks, P, INT, giftList, queryModel, recipeCalc, prepHost, HOST: HOSTLIST.map(m => ({n: m.label, k: m.value})), HOSTS: RAWHOSTS, kwFilter, engine: E, GH, SITE, HOSTLIST, hostFilled, ROLE, PACK};
