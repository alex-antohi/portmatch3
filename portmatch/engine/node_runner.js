#!/usr/bin/env node
/* node_runner.js - run the data engine of one shop in Node (data only, no page). The back-end side of the shared engine.
   node portmatch/engine/node_runner.js <build dir>/data/engine.js   reads JSON from stdin, writes JSON to stdout (portmatch.engine.bundle writes the file):
     in : {"evals": [{"u": "<product url or path>", "set": {"r": "<role>", "sp": {<attr>: <value>}}, "host": {<slot>: <value>}}]}
          `set` is optional: the product is evaluated with these values put over its own (a copy; the site data is not changed).
     out: {"ok": true, "results": [{"u", "t", "r", "lvl", "msg", "parts": [{slot, lvl}]} | {"u", "err"}], "slots": [<slot ids>]}
   The bundle runs in a sandbox; there is no page and no DOM (an inert stub stays for old lever code); only window.__test is used. */
const fs = require('fs'), vm = require('vm');
function inert() {
  const f = function () { return inert(); };
  return new Proxy(f, {
    get: (t, k) => {
      if (k === Symbol.toPrimitive) return () => ''; if (k === Symbol.iterator) return function* () {}; if (k === 'then') return undefined;
      if (k === 'value' || k === 'textContent' || k === 'innerHTML' || k === 'hash' || k === 'search') return ''; if (k === 'checked' || k === 'matches') return false; if (k === 'length') return 0;
      return inert();
    },
    set: () => true, apply: () => inert(), construct: () => inert()
  });
}
function load(enginePath) {
  const js = fs.readFileSync(enginePath, 'utf8');
  const ctx = {console, JSON, Math, Date, Object, Array, String, Number, RegExp, Set, Map, Symbol, Promise, Proxy, Error, isNaN, parseFloat, parseInt, encodeURIComponent, decodeURIComponent,
               document: inert(), location: {hash: '', search: '', href: 'file:///site/index.html'}, navigator: inert(), localStorage: inert(), sessionStorage: inert(),
               matchMedia: () => ({matches: false, addEventListener() {}}), setTimeout: () => 0, clearTimeout: () => {}, requestAnimationFrame: () => 0, addEventListener: () => {}, getComputedStyle: () => inert(),
               HTMLElement: function () {}, Element: function () {}, Node: function () {}, Event: function () {}, CustomEvent: function () {}};
  ctx.window = ctx; ctx.self = ctx; ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(js, ctx, {filename: 'engine.js'});
  if (!ctx.__test) throw new Error('the engine bundle did not expose window.__test');
  return ctx.__test;
}
function find(T, u) {   // the caller (portmatch/engine/run.py) gives the exact product url: no id function here
  return u ? T.P.find(p => p.u === u) : undefined;
}
function run(T, evals) {
  const base = {}; Object.keys(T.SITE.slots || {}).forEach(k => { base[k] = null; });
  return evals.map(e => {
    const p = find(T, e.u); if (!p) return {u: e.u, err: 'product not found'};
    const q = Object.assign({}, p, e.set && e.set.r ? {r: e.set.r} : {}, {sp: Object.assign({}, p.sp || {}, (e.set || {}).sp || {})});
    const r = T.evalFit(q, Object.assign({}, base, e.host || {}));
    return {u: e.u, t: p.t, r: q.r, lvl: r.lvl, msg: r.msg || '', parts: (r.parts || []).map(x => ({slot: x.slot, lvl: x.lvl}))};
  });
}
if (require.main === module) {
  const T = load(process.argv[2]); let inp = '';
  process.stdin.on('data', c => { inp += c; });
  process.stdin.on('end', () => {
    const req = JSON.parse(inp || '{}');
    process.stdout.write(JSON.stringify({ok: true, results: run(T, req.evals || []), slots: Object.keys(T.SITE.slots || {})}));
  });
}
module.exports = {load, run};
