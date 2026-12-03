#!/usr/bin/env node
/* Harness for tests/engine/test_rule_kinds.py: loads engine.js and the levers WITHOUT a DOM (the way portmatch.engine.bundle embeds them) and evaluates cases.
   node rule_kinds_harness.js <input.json>   input: {groups: [{name, engine, data: {P, HOSTS?, ROLE?}, site?: {hosts?}, pack?: {model_aliases?, series_models?}, cases: [{id, pi, host}]}]}
   output (stdout, JSON): {groups: [{name, error?, cases: [{id, lvl, msg, notes, parts, conflicts, bridge, label, lint, labelProblems, partition}]}]} */
const fs = require('fs'), vm = require('vm'), path = require('path');
const EXT = path.join(__dirname, 'levers'), LEVERS = ['compat_list', 'site_ux', 'recipe_calc', 'gift_safety', 'search_norm'];
function leverSrc(n) { const b = fs.readFileSync(path.join(EXT, n + '.js'), 'utf8'); return n === 'search_norm' ? 'const SearchNorm = (function () { const module = {exports: {}};\n' + b + '\n; return module.exports; })();\n' : b + '\n'; }
const LEV = LEVERS.map(leverSrc).join(''), ENG = fs.readFileSync(path.join(__dirname, 'engine.js'), 'utf8');
function load(g) {
  const data = Object.assign({P: [], ROLE: {}, GROUPS: [], INT: []}, g.data || {}); data.P.forEach((p, i) => { p.i = i; if (p.sp === undefined) p.sp = {}; });
  const site = Object.assign({hosts: {}, slots: {}, texts: {}, search: {}, shop: {url_base: '', url_suffix: ''}, gloss: []}, g.site || {});
  const engine = Object.assign({version: 1, main_slots: [], msgs: {empty_host: 'x', nothing_related: 'Nu știm: nimic din ce ai completat nu se leagă de acest produs.'}, labels: {}, rules: []}, g.engine || {});
  const pack = Object.assign({engine}, g.pack || {});
  const ctx = {window: {}, console}; vm.createContext(ctx);
  vm.runInContext('const DATA = ' + JSON.stringify(data) + ';\nconst PACK = ' + JSON.stringify(pack) + ';\nconst SITE = ' + JSON.stringify(site) + ';\n' + LEV + ENG, ctx, {filename: 'engine'});
  return ctx;
}
const input = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), out = {groups: []};
for (const g of input.groups) {
  const r = {name: g.name, cases: []};
  try {
    const ctx = load(g), T = ctx.window.__test, UX = vm.runInContext('SiteUX', ctx);
    r.kinds = T.KINDS; r.exprs = {};
    for (const e of g.exprs || []) { try { r.exprs[e.id] = vm.runInContext('(function (T) { return (' + e.js + '); })(window.__test)', ctx); if (r.exprs[e.id] === undefined) r.exprs[e.id] = null; } catch (err) { r.exprs[e.id] = 'ERROR ' + String(err).slice(0, 200); } }
    for (const c of g.cases) {
      const p = T.P[c.pi], f = T.evalFit(p, c.host || {});
      const why = (f.all || []).map(x => ({slot: x.rule, lvl: x.lvl, msg: x.msg})), part = T.partitionRows([{p, f}], false);
      r.cases.push({id: c.id, lvl: f.lvl, msg: f.msg, notes: f.notes, parts: (f.parts || []).map(x => ({slot: x.slot, lvl: x.lvl, msg: x.msg, quote: x.quote, basis: x.basis})), conflicts: f.conflicts, bridge: f.bridge, label: f.label,
        lint: UX.lintExplanation(f.lvl, f.msg, {}), labelProblems: UX.labelProblems({lvl: f.lvl, label: f.label, why}), shownWhenBlocked: part.shown.length === 1, hidden: part.hidden.length});
    }
  } catch (e) { r.error = String(e && e.stack || e).slice(0, 800); }
  out.groups.push(r);
}
process.stdout.write(JSON.stringify(out));
