// JS port of recipe_calc.py (iter 08, L81): pack['calc'] rules turn measurements (area, rows, plants, length) into WHOLE PACKS of every part. Formulas: + - * / ( ) numbers, input keys, ceil floor max min round.
(function (root) {
  const FUN = {ceil: Math.ceil, floor: Math.floor, max: Math.max, min: Math.min, round: Math.round};
  function tokenize(s) { const t = []; const rx = /\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z_0-9]*)|(.))/gy; let m; while ((m = rx.exec(s)) && m[0].trim() !== '') t.push(m[1] ? {n: +m[1]} : m[2] ? {id: m[2]} : {op: m[3]}); return t; }
  function evalExpr(src, env) {   // recursive descent; no eval
    const T = tokenize(src); let i = 0;
    const peek = () => T[i], next = () => T[i++];
    function prim() { const t = next(); if (!t) throw new Error('expresie incompletă');
      if (t.n !== undefined) return t.n;
      if (t.id) { if (peek() && peek().op === '(') { if (!(t.id in FUN)) throw new Error('funcție nepermisă'); next(); const a = []; if (peek() && peek().op === ')') next(); else { for (;;) { a.push(add()); const c = next(); if (c.op === ')') break; if (c.op !== ',') throw new Error('expresie'); } } return FUN[t.id].apply(null, a); }
        if (!(t.id in env)) throw new Error('nume necunoscut: ' + t.id); return env[t.id]; }
      if (t.op === '(') { const v = add(); if (!next() || T[i - 1].op !== ')') throw new Error('paranteză'); return v; }
      if (t.op === '-') return -prim(); throw new Error('expresie nepermisă'); }
    function mul() { let v = prim(); while (peek() && (peek().op === '*' || peek().op === '/')) { const o = next().op, r = prim(); if (o === '/' && r === 0) throw new Error('împărțire la zero'); v = o === '*' ? v * r : v / r; } return v; }
    function add() { let v = mul(); while (peek() && (peek().op === '+' || peek().op === '-')) { const o = next().op, r = mul(); v = o === '+' ? v + r : v - r; } return v; }
    const v = add(); if (i < T.length) throw new Error('expresie nepermisă'); return v;
  }
  const fmt = x => Number.isInteger(x) ? String(x) : String(Math.round(x * 100) / 100).replace('.', ',');
  function evaluate(rule, values) {
    const env = {}, errors = [], vals = values || {};
    (rule.inputs || []).forEach(i => { let v = vals[i.key]; if (v === undefined || v === null) v = i.default; if (v === undefined || v === null) { if (!i.optional) errors.push('Lipsește: ' + (i.label_ro || i.key)); return; }
      if (typeof v !== 'number' || v !== v) { errors.push((i.label_ro || i.key) + ': nu e un număr'); return; }
      const mn = i.min === undefined ? 1e-12 : i.min; if (v < mn || v > (i.max === undefined ? 1e9 : i.max)) { errors.push((i.label_ro || i.key) + ': valoare în afara limitelor'); return; } env[i.key] = v; });
    if (errors.length) return {ok: false, errors, inputs: env, outputs: []};
    const out = [];
    (rule.outputs || []).forEach(o => { let v; try { v = evalExpr(o.formula, env); } catch (e) { if (!o.optional) errors.push((o.label_ro || o.id) + ': ' + e.message); return; }
      v = (o.round || 'ceil') === 'ceil' ? Math.ceil(v - 1e-9) : v; env[o.id] = v; out.push({id: o.id, role: o.role || null, label_ro: o.label_ro, unit: o.unit, value: v, formula: o.formula, pack_sizes_key: o.pack_sizes_key || null, ro: (o.label_ro || o.id) + ': ' + fmt(v) + ' ' + (o.unit || '') + ' (formula: ' + o.formula + ')'}); });
    const keys = new Set((rule.inputs || []).map(i => i.key)), inp = {}; Object.keys(env).forEach(k => { if (keys.has(k)) inp[k] = env[k]; });
    return {ok: !errors.length, errors, inputs: inp, outputs: out};
  }
  function pluralRo(n, one, many) { n = Math.trunc(n); if (n === 1) return '1 ' + one; const r = n % 100; return n + ((n >= 20 && (r === 0 || r >= 20)) ? ' de' : '') + ' ' + many; }
  function catalogSizes(values) { const out = new Set(); (values || []).forEach(v => (Array.isArray(v) ? v : [v]).forEach(x => { if (typeof x === 'number' && x > 0) out.add(x); })); return Array.from(out).sort((a, b) => a - b); }
  function checkSizes(used, catalog) { const c = new Set(catalog || []); return (used || []).filter(u => !c.has(u)); }
  function wholePacks(need, sizes, price, noun, currency, unit) {
    sizes = (sizes || []).filter(s => s > 0); if (need === null || need === undefined || need <= 0) return null;
    if (!sizes.length) return {size: null, packs: null, total: null, extra: null, ro: 'Ai nevoie de ' + fmt(need) + ', dar nu știm în ce mărimi se vinde.'};
    const c = sizes.map(s => { const p = Math.ceil(need / s - 1e-9); return {total: p * s, packs: p, size: s}; }).sort((a, b) => a.total - b.total || a.packs - b.packs || b.size - a.size)[0], extra = c.total - need, pr = price === undefined || price === null ? null : Math.round(c.packs * price * 100) / 100, nn = noun || ['pachet', 'pachete'], u = unit ? ' ' + unit : '';
    return {size: c.size, packs: c.packs, total: c.total, extra, price: pr, ro: fmt(need) + u + ' → ' + pluralRo(c.packs, nn[0], nn[1]) + ' de ' + fmt(c.size) + u + ' (' + fmt(c.total) + u + ', ' + (extra ? fmt(extra) + u + ' în plus' : 'fără surplus') + ')' + (pr === null ? '' : ', în total ' + fmt(pr) + ' ' + (currency || 'lei')) + '.'};
  }
  const api = {evaluate, wholePacks, evalExpr, pluralRo, catalogSizes, checkSizes}; if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.RecipeCalc = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
