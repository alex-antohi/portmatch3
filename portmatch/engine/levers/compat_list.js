// JS port of extract/compat_list.py (iter 06, L63): exact model tokens + free-text quotes + whole-device model check. Embed in generated sites.
// Same contract as the Python module (cross-checked by teste/test_compat_list_js.py on a shared case list):
//   CompatList.parseAny(text) -> {tokens, keys, quote, clean, free?} | null      CompatList.checkModel(model, parsedOrText) -> {verdict: listed|not_listed|excluded|no_list, match, near}
//   CompatList.modelRelation(host, text) -> same|other_model|series_only|unrelated        CompatList.modelVerdict(host, text, wholeDevice) -> {verdict: ok|block|unknown|null, ro}
// EXACT token only: MK3 != MK3.9, Tidal 75 != Tidal 750 != Tidal 110. No prefix/family matching. A text with no model token gives null (no verdict), never ok.
(function (root) {
  const fold = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const keyOf = t => (t || '').toUpperCase().replace(/[\s\-_]+/g, '');
  const GENERIC = new Set('acvariu acvarii filtru filtre filtrul filtrele pompa pompe model modele modelul modelele seria serie series seriile tip tipul produs produse aparat aparate imprimanta imprimante camera aparatul unitati litri litru l cm mm m w kw buc bucati si sau and or de la cu din pe the a un o orice toate toti'.split(' '));
  const UNITS = new Set('l litri litru cm mm m w kw buc bucati g kg ml lph lh'.split(' '));
  const NOUNS = new Set('burete bureti rotor cartus cartuse garnitura garnituri rezerva piese piesa spuma sita carbon kit set sistem capac suport adaptor furtun cablu duza placa filtru filtre filtrul'.split(' '));
  const NUMTOK = /^\d+(?:\.\d+)?[A-Za-z]?\+?$/;
  const FREE_MARK = /(?:compatibil(?:[aăe])?(?:\s+(?:cu|pentru))?|potrivit(?:[aăe])?(?:\s+(?:pentru|cu))?|se potrive[sș]te(?:\s+(?:pentru|cu))?|destinat(?:[aăe])?\s+(?:pentru|filtr\w+)|pentru|for|fits|suitable for)\s*:?\s+/gi;
  const EXPL_MARK = /(?:compatibilitate|compatibil(?:[aă])?|compatible|potrivit(?:[aă])?|se potrive[sș]te|suitable|fits|pentru imprimantele?|for printers?)\s*(?:doar|exclusiv|numai|only|exclusively)?\s*(?:cu|with|for|pentru)?\s*:?\s*(?:doar|exclusiv|numai|only|exclusively)?\s*(?:cu\s+)?/i;
  const ALT = /((?:[A-Za-z][A-Za-z.\-]*\s+){1,4})(\d+(?:\.\d+)?)((?:\s*(?:\/|,|sau|si|or|and)\s*\d+(?:\.\d+)?(?![\d.]*\s*(?:l\b|litri|cm|mm|w\b|lph|buc)))+)(?!\s*(?:l\b|litri|cm|mm|w\b|lph|buc))/gi;
  function quoteSpan(text, start) { const rest = text.slice(start); const m = /\n|\.(?=\s|$)|\s{3,}/.exec(rest); return (m ? rest.slice(0, m.index) : rest).slice(0, 160); }
  function cleanItem(it) { it = it.replace(/^[\s.:;–—\-"'»«“”()\[\]]+|[\s.:;–—\-"'»«“”()\[\]]+$/g, ''); return it.replace(/\s+/g, ' ').trim(); }
  function splitItems(span) { return span.replace(/[()\[\]]/g, ',').split(/\s*(?:,|;|(?<![\p{L}\d])(?:și|si|and|sau|or)(?![\p{L}\d])|&)\s*/iu).map(c => c.replace(/^[\s.:;–—\-"'»«“”]+|[\s.:;–—\-"'»«“”]+$/g, '')).filter(Boolean); }
  function slashNums(item) { const m = /^(.*?[A-Za-z].*?)\s+(\d+(?:\.\d+)?(?:\s*\/\s*\d+(?:\.\d+)?)+)$/.exec(item); return m ? m[2].split('/').map(n => m[1].trim() + ' ' + n.trim()) : [item]; }
  function expandSlash(piece) {   // 'MK3/S/+' -> MK3, MK3S, MK3S+ ; 'X1/P1/A1' stay three models
    const parts = piece.split('/').map(p => p.trim()).filter(Boolean), out = []; let prev = null;
    parts.forEach((p, k) => { if (k > 0 && prev && /^(?:[A-Za-z]|\+|[A-Za-z]\+)$/.test(p) && (/\d/.test(parts[0]) || p === '+')) { const v = p === '+' ? prev + '+' : (p.startsWith('+') ? prev + p : parts[0] + p); out.push(v); prev = v; } else { out.push(p); prev = p; } });
    return out;
  }
  function isModelPhrase(it) {
    const words = it.split(' '); if (!/\d/.test(it)) return false;
    const alpha = words.filter(w => /[A-Za-z]/.test(w) && !GENERIC.has(fold(w)) && !UNITS.has(fold(w)));
    return alpha.length > 0 && words.length <= 5;
  }
  const LEAD = /^(?:(?:filtrul|filtrele|filtru|filtre|modelele|modelul|seria|seriile|modele|pompa|pompele|acvariile|acvariul|aparatul|imprimantele|imprimanta)\s+)+/i;
  function extractModels(text, markerRequired) {
    const t = (text || '').replace(/ /g, ' '), spans = [], toks = [], seen = new Set();
    FREE_MARK.lastIndex = 0; let m; while ((m = FREE_MARK.exec(t))) spans.push(quoteSpan(t, m.index + m[0].length));
    if (!spans.length && markerRequired === false) spans.push(quoteSpan(t, 0));
    const add = it => { const k = keyOf(it); if (!seen.has(k)) { seen.add(k); toks.push(it); } };
    ALT.lastIndex = 0;
    while ((m = ALT.exec(t))) {
      let sw = m[1].trim().replace(/^(?:(?:filtrul|filtrele|filtru|filtre|modelele|modelul|seria|pentru|compatibil|cu)\s+)+/i, '').split(' ').filter(Boolean);
      while (sw.length && (NOUNS.has(fold(sw[0])) || GENERIC.has(fold(sw[0])))) sw = sw.slice(1);
      if (!sw.filter(w => !GENERIC.has(fold(w)) && !UNITS.has(fold(w))).length) continue;
      const stem = sw.join(' '); [m[2]].concat(m[3].match(/\d+(?:\.\d+)?/g) || []).forEach(n => add(stem + ' ' + n));
    }
    spans.forEach(span => {
      let prevStem = null;
      splitItems(span).forEach(raw0 => {
        const raw = raw0.replace(LEAD, '').trim(); let items = [];
        if (/^\d+(?:\.\d+)?[A-Za-z]?\+?$/.test(raw) && prevStem) items = [prevStem + ' ' + raw];
        else slashNums(raw).forEach(p => { (p.includes('/') ? expandSlash(p) : [p]).forEach(x => items.push(x)); });
        items.forEach(it0 => { const it = cleanItem(it0); if (!it || !isModelPhrase(it)) return; const m2 = /^(.*?[A-Za-z].*?)\s+(\d+(?:\.\d+)?[A-Za-z]?\+?)$/.exec(it); if (m2) prevStem = m2[1].trim(); add(it); });
      });
    });
    return toks;
  }
  function parseFree(text, markerRequired) {
    const toks = extractModels(text, markerRequired); if (!toks.length) return null;
    FREE_MARK.lastIndex = 0; const m = FREE_MARK.exec(text || ''); const quote = (m ? (text.slice(m.index, m.index + m[0].length + quoteSpan(text, m.index + m[0].length).length)) : (text || '').slice(0, 160)).trim();
    const keys = {}; toks.forEach(x => keys[keyOf(x)] = x);
    return {tokens: toks, keys, excluded: [], only: false, quote, clean: true, free: true};
  }
  const NEG_PAREN = /\(\s*((?:nu|not|fara|fără|except\w*|exceptând|without|incompatibil\w*)\b[^()]*)\)/gi;
  const NEG_LEAD = /^(?:(?:nu|not|fara|fără|except\w*|exceptând|without|incompatibil[aă]?|este|e|se|potrive[sș]te|is|are|compatibil[aă]?|compatible|potrivit[aă]?|cu|with|pentru|for|si|și|and|sau|or)\s+)+/i;
  const SPLIT_W = /\s*(?:,|;|(?<![\p{L}\d])(?:și|si|and|sau|or)(?![\p{L}\d])|&)\s*/iu;
  function negModels(s) {   // 'nu este compatibil cu X1E' -> ['X1E']
    const out = []; (s || '').trim().replace(NEG_LEAD, '').split(SPLIT_W).forEach(ch => expandSlash(ch.trim()).forEach(it => { it = cleanItem(it); if (it && /\d/.test(it) && /^[A-Za-z0-9][A-Za-z0-9 .+\-]{0,24}$/.test(it) && it.split(' ').length <= 4) out.push(it); }));
    return out;
  }
  function parseCompat(text) {   // explicit list after 'Compatibilitate:'; negations (nu/not/fara/except, and a parenthesised '(nu este compatibil cu X1E)') go to 'excluded'
    const t0 = (text || '').replace(/ /g, ' '), pneg = [], regions = []; let firstNeg = null;
    const t = t0.replace(NEG_PAREN, (all, g, off) => { regions.push([off, off + all.length]); if (firstNeg === null) firstNeg = off; negModels(g).forEach(x => pneg.push(x)); return ' '.repeat(all.length); });
    const m = EXPL_MARK.exec(t); let start;
    if (!m) { if (!(pneg.length && firstNeg !== null)) return null; const cut = Math.max(t.lastIndexOf('\n', firstNeg - 1), t.lastIndexOf('. ', firstNeg - 1)); start = cut >= 0 ? cut + 1 : 0; if (!/\d/.test(t.slice(start, firstNeg))) return null; }
    else start = m.index + m[0].length;
    const span = quoteSpan(t, start), toks = [], excl = pneg.slice(), seen = new Set(); let neg = false, qend = start + span.length;
    regions.forEach(r => { if (start <= r[0] && r[0] <= qend + 3) qend = Math.max(qend, r[1]); });
    span.replace(/[()\[\]]/g, ',').split(SPLIT_W).forEach(ch => {
      ch = ch.trim(); if (!ch) return; if (/^(?:nu|not|fara|fără|except|exceptand|exceptând|without)\s+/i.test(ch)) { neg = true; ch = ch.replace(/^(?:nu|not|fara|fără|except|exceptand|exceptând|without)\s+/i, ''); }
      expandSlash(ch).forEach(it => { it = cleanItem(it).replace(/^(?:(?:imprimantele|imprimanta|printers?|seria|series|serie|original|prusa|bambu\s*lab|bambulab|bambu|creality|3d|i3|the|cu)\s+)+/i, '').trim(); if (!it) return; (neg ? excl : toks).push(it); });
    });
    const exk = new Set(excl.map(keyOf)), uniq = []; toks.forEach(x => { if (!seen.has(keyOf(x)) && !exk.has(keyOf(x))) { seen.add(keyOf(x)); uniq.push(x); } });
    if (!uniq.length) return null;
    const clean = uniq.every(x => /^[A-Za-z0-9][A-Za-z0-9 .+\-]{0,24}$/.test(x) && x.split(' ').length <= 4 && (/\d/.test(x) || x === x.toUpperCase() || /^(mini|xl)$/i.test(x)));
    const keys = {}; uniq.forEach(x => keys[keyOf(x)] = x);
    return {tokens: uniq, keys, excluded: excl, only: false, quote: t0.slice(m ? m.index : start, qend).trim(), clean};
  }
  const NOISE = /[™®©]|\b(?:and|si|și|&)\s+(?:many\s+)?more\s*[!.]*|\b(?:si|și)\s+(?:multe\s+)?alte(?:le)?\s*[!.]*|\bsi\s+altele\b|\betc\.?|\.{3}|…/gi;
  function stripNoise(text) { return (text || '').replace(/ /g, ' ').replace(NOISE, ' ').replace(/[ \t]{2,}/g, ' ').replace(/ ,/g, ',').replace(/ !/g, '').trim(); }
  const STRONG = /(?:compatible(?:\s+with)?|compatibil\w*(?:\s+cu)?|se potrive[sș]te(?:\s+(?:cu|pentru))?|potrivit\w*\s+(?:pentru|cu)|suitable\s+for)\s*:?\s+/i;
  const NAME_LEAD = /^(?:(?:including|incl\.?|inclusiv|plus|also|the|si|and|cu|pentru|jocul|jocurile|jocuri|game|games)\s+)+/i;
  const NAME_TAIL = /\s+(?:expansions?|expansiunile|expansiunea|extensiile|extensia|extensii|extensie|games?|jocuri|jocul|base game|series)$/i;
  const nameKey = x => (typeof root.Identity !== 'undefined' && root.Identity.nameKey) ? root.Identity.nameKey(x) : keyOf(x);
  function parseNames(text) {   // list of NAMES after a strong marker (compatible with / compatibil cu); examples: never 'not_listed'
    const t = stripNoise(text), m = STRONG.exec(t); if (!m) return null;
    const span = quoteSpan(t, m.index + m[0].length), names = [], seen = new Set(), trim = z => z.replace(/^[\s.:;"'()\[\]]+|[\s.:;"'()\[\]]+$/g, '');
    span.split(/\s*(?:,|;|(?<![\p{L}\d])(?:si|și|and)(?![\p{L}\d])|&)\s*/iu).forEach(ch => { const it = trim(trim(ch).replace(NAME_LEAD, '').replace(NAME_TAIL, '')); if (!it || it.split(' ').length > 6 || !/^[A-Z0-9]/.test(it)) return; const k = nameKey(it); if (k && !seen.has(k)) { seen.add(k); names.push(it); } });
    if (!names.length) return null; const keys = {}; names.forEach(x => keys[nameKey(x)] = x);
    return {tokens: names, keys, excluded: [], only: false, quote: t.slice(m.index, m.index + m[0].length + span.length).trim(), clean: false, names: true};
  }
  function parseAny(text) {
    text = stripNoise(text); const p = parseCompat(text);
    if (p && p.clean && p.tokens.every(x => /[A-Za-z]/.test(x))) return p;
    const f = parseFree(text); if (f && !(p && !p.clean && f.tokens.length < p.tokens.length)) return f;
    return parseNames(text) || f || p;
  }
  // ---- (iter 10, L93) MODEL ALIASES: groups [["X1C","X1 Carbon"], ["MK3S+","MK3S plus"]] from pachete/<domain>.json model_aliases.groups. Exact token + same-group only; X1 is NOT X1C.
  let DEFAULT_ALIASES = {};
  function aliasIndex(groups) { const idx = {}; (groups || []).forEach(g => { const ks = (g || []).filter(Boolean).map(keyOf); ks.forEach(k => { idx[k] = Array.from(new Set((idx[k] || []).concat(ks))); }); }); return idx; }
  function setDefaultAliases(groups) { DEFAULT_ALIASES = groups ? (Array.isArray(groups) ? aliasIndex(groups) : groups) : {}; }
  function keysOfModel(model, aliases) { const k = keyOf(model), idx = aliases === undefined || aliases === null ? DEFAULT_ALIASES : (Array.isArray(aliases) ? aliasIndex(aliases) : aliases); return new Set([k].concat(idx[k] || [])); }
  function checkModel(model, parsedOrText, aliases) {
    const p = typeof parsedOrText === 'string' ? parseAny(parsedOrText) : parsedOrText;
    if (!p || !p.tokens.length) return {verdict: 'no_list', match: null, near: []};
    if (p.names) { const nk = nameKey(model); return p.keys[nk] ? {verdict: 'listed', match: p.keys[nk], near: []} : {verdict: 'no_list', match: null, near: p.tokens.filter(x => nk && (nameKey(x).startsWith(nk) || nk.startsWith(nameKey(x))))}; }
    const ks = keysOfModel(model, aliases), k = keyOf(model);
    if (p.excluded.some(x => ks.has(keyOf(x)))) return {verdict: 'excluded', match: null, near: []};
    const hit = p.tokens.filter(x => ks.has(keyOf(x)));
    if (hit.length) return {verdict: 'listed', match: hit[0], near: [], viaAlias: keyOf(hit[0]) !== k};
    const near = p.tokens.filter(x => keyOf(x).startsWith(k) || k.startsWith(keyOf(x)));
    return {verdict: p.clean ? 'not_listed' : 'no_list', match: null, near};
  }
  const tokens = s => fold(s).match(/[a-z0-9]+(?:\.\d+)?\+?/g) || [];
  function modelRelation(host, text) {
    const h = tokens(host), tx = tokens(text); if (!h.length || !tx.length) return 'unrelated';
    const num = NUMTOK.test(h[h.length - 1]) ? h[h.length - 1] : null; let stem = num ? h.slice(0, -1) : h.slice();
    if (stem.length > 1) stem = stem.slice(1); if (!stem.length) return 'unrelated';
    const variants = [stem]; while (variants[variants.length - 1].length > 1 && ['filter', 'filtru', 'pump', 'pompa'].includes(variants[variants.length - 1].slice(-1)[0])) variants.push(variants[variants.length - 1].slice(0, -1));
    let found = false;
    for (const st of variants) {
      const n = st.length;
      for (let i = 0; i + n <= tx.length; i++) {
        if (tx.slice(i, i + n).join(' ') !== st.join(' ')) continue; found = true;
        if (!num) return 'same';
        let j = i + n; const nums = [];
        while (j < tx.length && (NUMTOK.test(tx[j]) || (nums.length && ['si', 'sau', 'and', 'or'].includes(tx[j])))) { if (NUMTOK.test(tx[j])) nums.push(tx[j]); j++; }
        if (nums.includes(num)) return 'same';
        if (nums.length) return 'other_model';
      }
    }
    return found ? 'series_only' : 'unrelated';
  }
  function modelVerdict(host, text, wholeDevice) {
    const rel = modelRelation(host, text);
    if (rel === 'same') return {verdict: 'ok', ro: 'Titlul/descrierea numește modelul „' + host + '”.'};
    if (rel === 'other_model') return {verdict: 'block', ro: wholeDevice ? 'Acesta nu e modelul tău „' + host + '”, ci alt model din aceeași serie.' : 'Acesta e alt model decât „' + host + '” (aceeași serie, alt număr); nu se potrivește.'};
    if (rel === 'series_only') return {verdict: 'unknown', ro: 'Se numește doar seria, nu modelul exact „' + host + '”; verifică pe pagina produsului.'};
    const p = parseAny(text);
    if (p && p.tokens.length) {
      const r = checkModel(host, p);
      if (r.verdict === 'listed') return {verdict: 'ok', ro: 'Lista magazinului conține „' + r.match + '”.'};
      if (r.verdict === 'not_listed') return {verdict: 'block', ro: '„' + host + '” nu e în lista de modele: ' + p.tokens.join(', ') + '.'};
    }
    return {verdict: null, ro: ''};
  }

  // ---- (iter 10, L94-L96) SERIES labels, QUOTE coverage, readable joining (parity with compat_list.py)
  const SERIES_RE = /(?<a>(?<![A-Za-z0-9])[A-Za-z]\d{0,2}(?:\s*\/\s*[A-Za-z]\d{0,2})*)\s+(?:series|serie|seria)\b|\b(?:seria|series|serie)\s+(?<b>[A-Za-z]\d{0,2}(?:\s*\/\s*[A-Za-z]\d{0,2})*)(?![A-Za-z0-9])/gi;
  function seriesLabels(text) { const out = []; SERIES_RE.lastIndex = 0; let m; while ((m = SERIES_RE.exec(text || ''))) { const raw = (m.groups.a || m.groups.b || '').trim(); out.push({label: m[0].trim(), members: raw.split('/').map(x => x.trim()).filter(Boolean)}); } return out; }
  const isSeriesLabel = tok => { const t = (tok || '').trim(), l = seriesLabels(t); return l.length === 1 && l[0].label === t; };
  const esc = x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function seriesExpand(label, table) {
    if (!table) return {models: null, trusted: false}; const lab = (label || '').trim().replace(/\s+/g, ' ').toLowerCase();
    for (const k of Object.keys(table)) if (k.trim().replace(/\s+/g, ' ').toLowerCase() === lab) return {models: (table[k].models || []).slice(), trusted: !!table[k].trusted};
    let models = [], trusted = true, ok = false;
    for (const sl of seriesLabels(label)) for (const mem of sl.members) {
      const hit = Object.keys(table).filter(k => new RegExp('^' + esc(mem) + '\\d*\\s+(?:series|serie|seria)$', 'i').test(k.trim()));
      if (!hit.length) return {models: null, trusted: false}; hit.forEach(k => { models = models.concat(table[k].models || []); trusted = trusted && !!table[k].trusted; }); ok = true;
    }
    return ok ? {models: models.filter((v, i, a) => a.indexOf(v) === i), trusted} : {models: null, trusted: false};
  }
  function seriesVerdict(host, label, src, table, aliases) {
    const ex = seriesExpand(label, table);
    if (!ex.models || !ex.trusted) return {verdict: 'unknown', ro: 'Pagina numește doar o serie («' + label + '»), nu modelul tău (' + host + '); verifică pe pagina produsului dacă seria îl include.'};
    const ks = keysOfModel(host, aliases), inside = ex.models.some(m => ks.has(keyOf(m)) || Array.from(keysOfModel(m, aliases)).some(x => ks.has(x)));
    if (!inside) return {verdict: 'block', ro: 'Nu se potrivește: seria «' + label + '» (' + ex.models.join(', ') + ') nu include ' + host + '.'};
    if ((src || 't') === 't') return {verdict: 'unknown', ro: 'Titlul scrie doar seria «' + label + '»; după tabelul seriilor ea include ' + host + ', dar pagina nu listează modelul: verifică pe pagina produsului.'};
    return {verdict: 'ok', ro: 'Pagina scrie seria «' + label + '»; după tabelul seriilor ea include ' + host + '.'};
  }
  const glued = w => (w.match(/[A-Za-z]{2,}\d/g) || []).length >= 2 && w.length >= 8;
  const quoteProblems = q => (q || '').split(/\s+/).filter(glued).map(w => 'glued_tokens:' + w);
  function joinQuote(parts, sep) { const out = [], seen = new Set(); (parts || []).forEach(x => { x = (x || '').replace(/^[\s,;]+|[\s,;]+$/g, ''); if (x && !seen.has(keyOf(x))) { seen.add(keyOf(x)); out.push(x); } }); return out.join(sep === undefined ? ', ' : sep); }
  function quoteTokens(quote) {   // (v12) 'Galaxy S24 Plus' names 'Galaxy S24+': the word 'Plus' after a model word is also read as '+'
    const q2 = (quote || '').replace(/(?<=\w)\s+plus\b/gi, '+'); if (q2 !== (quote || '')) { const a = quoteTokensRaw(quote), b = quoteTokensRaw(q2); b.forEach(x => a.add(x)); return a; }
    return quoteTokensRaw(quote);
  }
  function quoteTokensRaw(quote) {
    const toks = new Set(), p = parseCompat(quote); if (p) p.tokens.forEach(x => toks.add(keyOf(x)));
    const words = ((quote || '').match(/[A-Za-z][A-Za-z0-9.+\-]*|\d[\w.+\-]*/g) || []).map(w => w.replace(/^[.,;:()]+|[.,;:()]+$/g, ''));
    words.forEach(w => toks.add(keyOf(w)));
    for (const n of [2, 3, 4, 5]) for (let i = 0; i + n <= words.length; i++) toks.add(keyOf(words.slice(i, i + n).join('')));   // (v12) 'A1 mini' -> a1mini, 'Core One' -> coreone; the key must still equal the model's key
    const rx = /([A-Za-z]{1,5}\d+(?:\.\d+)?)\s*\/\s*([A-Za-z+](?:\s*\/\s*[A-Za-z+])*)/g; let m; while ((m = rx.exec(quote || ''))) expandSlash(m[1] + '/' + m[2]).forEach(x => toks.add(keyOf(x)));
    { const rx2 = /\b([A-Za-z]{1,2})(\d{1,3}(?:\.\d{1,2})?)\s*\/\s*(\d{1,3})\b/g; let m2; while ((m2 = rx2.exec(quote || ''))) toks.add(keyOf(m2[1] + m2[3])); }   // 'A35/55' -> a55; (v20) 'MK3.9/4' -> mk4
    // (v12) a list whose later items start with a number inherits the words before the first number: 'iPhone 12 / 12 Pro' names 'iPhone 12 Pro'; 'iPhone 16 / 15 / 14 Pro' names 'iPhone 14 Pro'
    const segs = (quote || '').split(/[\/,]/).map(s => s.split(/\s+/).filter(Boolean));
    if (segs.length > 1 && segs[0].length) { const pre = []; for (const w of segs[0]) { if (/^\d/.test(w)) break; pre.push(w.replace(/[^A-Za-z0-9.+\-]/g, '')); }
      if (pre.length && pre.length < segs[0].length) segs.slice(1).forEach(sg0 => { const sg = sg0.map(w => w.replace(/[^A-Za-z0-9.+\-]/g, '')); if (sg.length && /^\d/.test(sg[0])) for (let i = 0; i < pre.length; i++) toks.add(keyOf(pre.slice(i).join('') + sg.join(''))); }); }
    return toks;
  }
  // (v12) the model as written, then without its leading brand words ('Kruger Matz Flow 4+' -> 'Flow 4+'); only leading letter-only words are dropped and the rest must start with a letter ('Mi 10 Pro' never shrinks to '10 Pro'). quoteCovers ONLY; checkModel stays exact.
  function brandStripped(model) { const w = String(model || '').split(/\s+/).filter(Boolean), out = [model]; for (let i = 1; i < w.length; i++) { if (!/^[A-Za-z]+$/.test(w[i - 1])) break; if (/^[A-Za-z]/.test(w[i])) out.push(w.slice(i).join(' ')); } return out; }
  function quoteCovers(claimed, quote, aliases) { const qt = quoteTokens(quote), covered = [], missing = []; (claimed || []).forEach(c => (brandStripped(c).some(v => Array.from(keysOfModel(v, aliases)).some(k => qt.has(k))) ? covered : missing).push(c)); return {covered, missing}; }
  const api = {keyOf, stripNoise, parseNames, extractModels, parseFree, parseCompat, parseAny, checkModel, modelRelation, modelVerdict, aliasIndex, setDefaultAliases, seriesLabels, isSeriesLabel, seriesExpand, seriesVerdict, quoteProblems, joinQuote, quoteCovers};
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.CompatList = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
