// JS port of extract/gift_safety.py (iter 10, L99-L101; 10b, L113). GiftSafety.hostDependence(p, hints) / hostVerdict(dep, hostBrand) / isSafe / priceNote / budgetSplit / sectionMismatch.
(function (root) {
  const fold = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const VEH = new Set('bmw vw volkswagen audi mercedes opel ford renault dacia skoda seat fiat toyota honda peugeot citroen volvo mazda nissan hyundai kia suzuki porsche tesla mitsubishi subaru jeep lada passat golf polo e36 e46 e39'.split(' '));
  const toks = s => fold(s).match(/[a-z0-9]+/g) || [];
  const esc = b => b.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const DEVICE_DEFAULT = new Set('carburator carburatorul carburetor bujie bujii injector injectoare ambreiaj esapament catalizator alternator electromotor turbosuflanta chiulasa piston segmenti amortizor planetara bieleta'.split(' '));
  const NOUNS = ['imprimanta', 'imprimantele', 'printer', 'aparat'];
  const OEM = /(?<![a-z0-9])(?=[a-z0-9./-]*\d{4})(?=[a-z0-9./-]*[a-z])[a-z0-9][a-z0-9./-]{6,}(?![a-z0-9])/;
  const nice = b => b.split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  function brandsNamed(p, hints) {
    const h = hints || {}, title = fold(p.title || p.t || ''), desc = fold(p.desc || p.d || ''), role = p.role || p.r;
    const brands = [...new Set((h.host_brands || []).map(fold).filter(Boolean))].sort((a, b) => b.length - a.length), only = [], bare = [];
    if (!brands.length) return {only: [], named: [], block_ok: false};
    const rx = brands.map(esc).join('|'), nouns = (h.target_nouns || NOUNS).map(x => esc(fold(x))).join('|');
    const pat = new RegExp('\\b(?:pentru|for|catre|compatibil(?:a)?(?: cu)?|compatible with|de la)\\s+(?:(?:' + nouns + ')\\w*\\s+|3d\\s+|dumneavoastra\\s+|dvs\\s+|tale\\s+|voastre\\s+){0,3}(' + rx + ')\\b', 'g');
    for (const text of [title, desc]) { pat.lastIndex = 0; let m; while ((m = pat.exec(text))) if (!only.includes(m[1])) only.push(m[1]); }
    (p.dn || []).forEach(b => { b = fold(b); if (b && !only.includes(b)) only.push(b); });
    const ident = (h.identity_title_roles || []).includes(role), bt = (h.brand_title_roles || []).includes(role);
    if (ident || bt) { const r2 = new RegExp('(?<![a-z0-9])(' + rx + ')(?![a-z0-9])', 'g'); let m; while ((m = r2.exec(title))) { if (!only.includes(m[1]) && !bare.includes(m[1])) (ident ? only : bare).push(m[1]); } }
    { const r3 = new RegExp('(?<![a-z0-9])(' + rx + ')(?![a-z0-9])', 'g'); let m; while ((m = r3.exec(desc))) if (!only.includes(m[1]) && !bare.includes(m[1])) bare.push(m[1]); }   // a description that names several brands is not «only» for one of them
    const named = only.concat(bare.filter(b => !only.includes(b))), legacy = !('brand_title_roles' in h);
    return {only: only.map(nice), named: named.map(nice), block_ok: legacy || ident || bt};
  }
  const hostText = host => fold(['label', 'brand', 'group', 'tok', 'k'].map(k => String((host || {})[k] || '')).join(' | '));
  function matchesHost(brand, host, hints) {
    const ht = hostText(host), b = fold(brand), alts = new Set([b]);
    ((hints || {}).brand_groups || []).forEach(g => { const gl = g.map(fold); if (gl.includes(b)) gl.forEach(x => alts.add(x)); });
    return [...alts].some(a => new RegExp('(?<![a-z0-9])' + esc(a) + '(?![a-z0-9])').test(ht));
  }
  function brandGuard(p, hints, host) {   // brand / family guard for EVERY role (v17, L118); same contract as gift_safety.brand_guard
    if (!host) return null; const bn = brandsNamed(p, hints); if (!bn.named.length) return null;
    const lab = fold(host.label || ''); if (lab && new RegExp('(?<![a-z0-9])' + esc(lab) + '(?![a-z0-9])').test(fold(p.title || p.t || ''))) return null;   // the title names the host itself (a model written without its brand word)
    if (bn.named.some(b => matchesHost(b, host, hints))) return null;
    const names = bn.named.slice(0, 3).join(', '), hl = host.label || host.brand || 'aparatul tău';
    if (bn.only.length && bn.block_ok) return {verdict: 'block', kind: 'brand_guard', brand: bn.only[0], ro: 'Nu se potrivește: produsul este făcut pentru ' + bn.only.slice(0, 3).join(', ') + ', iar tu ai ' + hl + '.'};
    return {verdict: 'unknown', kind: 'brand_guard', brand: bn.named[0], ro: 'Nu știm: produsul îl numește pe ' + names + ', nu și marca ta (' + hl + '); pagina nu scrie că merge și cu alte mărci, verifică pe pagina produsului.'};
  }
  function deviceSpecific(p, hints) {
    const h = hints || {}, ds = h.device_specific || {}, ts = new Set(toks(p.title || p.t || '')), role = p.role || p.r, words = new Set([...DEVICE_DEFAULT].concat((ds.words || []).map(fold)));
    const hit = [...words].filter(w => ts.has(w)).sort(); if (hit.length) return {word: hit[0]};
    if (ds.oem_numbers && (ds.oem_roles || []).includes(role)) { const m = OEM.exec(fold(p.title || p.t || '')); if (m) return {word: m[0]}; }
    return null;
  }
  function consumableSpecific(p, hints) {   // v19 (L119): same contract as gift_safety.consumable_specific (pack gift_hints.consumable_specific + the build-time flag `cs`)
    const cs = (hints || {}).consumable_specific || {}; if (!cs.patterns && !p.cs) return null; const role = p.role || p.r;
    if (cs.roles && !cs.roles.includes(role)) return null; const why = cs.why || 'merge doar cu consumabilele unei game anume';
    if (p.cs) return {why}; const text = fold((p.title || p.t || '') + ' ' + (typeof p.desc === 'string' ? p.desc : ''));
    return (cs.patterns || []).some(x => new RegExp(x, 'i').test(text)) ? {why} : null;
  }
  function hostDependence(p, hints) {
    const h = hints || {}, title = fold(p.title || p.t || ''), ts = new Set(toks(title)), role = p.role || p.r;
    if ((h.host_roles || []).includes(role)) return {kind: 'role', why: 'e o piesă / un accesoriu care depinde de modelul exact al aparatului'};
    if (p.models && p.models.length) return {kind: 'models', why: 'pagina listează modele pentru care e făcut (' + p.models.slice(0, 3).join(', ') + ')'};
    const bn = brandsNamed(p, h);
    if (bn.only.length) return {kind: 'brand_only', brand: bn.only[0], block_ok: bn.block_ok, why: 'e făcut pentru o singură marcă de aparate (' + bn.only[0] + '); destinatarul poate avea alta'};
    if (bn.named.length) return {kind: 'brand_named', brand: bn.named[0], why: 'numește marca ' + bn.named[0] + '; pagina nu scrie că merge și cu alte mărci'};
    const ds = deviceSpecific(p, h); if (ds) return {kind: 'device', why: 'e o piesă pentru un anumit aparat sau vehicul (' + ds.word + '); nu știm ce are destinatarul'};
    const cn = consumableSpecific(p, h); if (cn) return {kind: 'consumable', why: 'e făcut ca să meargă doar cu o gamă anume de consumabile: ' + cn.why};
    const mk = [...new Set((h.vehicle_makes || []).map(fold).concat((h.vehicle_words || []).map(fold), [...VEH]))].filter(x => ts.has(x)).sort();
    if (mk.length) return {kind: 'vehicle', why: 'e o piesă pentru un anumit vehicul (' + mk[0] + '); nu știm ce mașină are destinatarul'};
    return null;
  }
  function hostVerdict(dep, hostBrand) {
    if (!dep) return null; const hb = fold(hostBrand || '');
    if (dep.kind === 'brand_only' && hb) {
      const b = fold(dep.brand || '');
      if (b && !hb.includes(b) && !b.includes(hb)) { if (dep.block_ok !== false) return {verdict: 'block', ro: 'Nu se potrivește: produsul este făcut pentru ' + dep.brand + ', iar tu ai ' + hostBrand + '.'}; return {verdict: 'unknown', ro: 'Nu știm: produsul îl numește pe ' + dep.brand + ', nu și marca ta (' + hostBrand + '); pagina nu scrie că merge și cu alte mărci, verifică pe pagina produsului.'}; }
      return {verdict: 'unknown', ro: 'Nu știm: produsul este făcut pentru ' + dep.brand + ', dar pagina nu scrie clar pentru ce model; verifică pe pagina produsului.'};
    }
    return {verdict: 'unknown', ro: 'Nu știm: produsul ' + (dep.why || 'depinde de un aparat anume') + '; verifică pe pagina lui înainte să-l iei.'};
  }
  const isSafe = (p, hints) => (p.finished === undefined ? true : !!p.finished) && hostDependence(p, hints) === null;
  const unknownPrice = pr => pr === null || pr === undefined || pr === 0 || pr !== pr;
  const priceNote = (p, price) => unknownPrice(price !== undefined ? price : (p.price !== undefined ? p.price : p.p)) ? 'preț necunoscut: nu putem verifica bugetul' : null;
  function budgetSplit(items, budget, priceOf) {
    priceOf = priceOf || (p => (p.price !== undefined ? p.price : p.p)); const within = [], over = [], unknown = [];
    (items || []).forEach(p => { const pr = priceOf(p); if (unknownPrice(pr)) unknown.push(p); else if (budget === null || budget === undefined || pr <= budget) within.push(p); else over.push(p); });
    return {within, over, unknown, note_ro: unknown.length && budget !== null && budget !== undefined ? unknown.length + ' produse nu au preț scris în magazin; sunt arătate separat, cu „preț necunoscut”, ca să decizi tu dacă se încadrează în buget.' : ''};
  }
  const get = (o, path) => path.split('.').reduce((a, k) => (a === null || a === undefined ? null : a[k]), o);
  function sectionMismatch(items, rules) {
    const out = [];
    (items || []).forEach(it => { for (const r of rules || []) {
      if (r.role && (it.role || it.r) !== r.role) continue; const v = r.field ? get(it, r.field) : null;
      if (r.equals !== undefined && r.equals !== null && String(v).toLowerCase() !== String(r.equals).toLowerCase()) { out.push({item: it.title || it.t, why: r.field + ' = ' + v + ', secțiunea cere ' + r.equals}); break; }
      if (r.not_equals !== undefined && r.not_equals !== null && String(v).toLowerCase() === String(r.not_equals).toLowerCase()) { out.push({item: it.title || it.t, why: r.field + ' = ' + v + ' nu are ce căuta aici'}); break; }
    } });
    return out;
  }
  const api = {hostDependence, hostVerdict, brandsNamed, brandGuard, deviceSpecific, consumableSpecific, isSafe, priceNote, budgetSplit, sectionMismatch};
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.GiftSafety = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
