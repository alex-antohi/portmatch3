// Reusable UX levers for generated shop sites (iter 06, L68). Generic, plain Romanian, no DOM. Embed next to search_norm.js / compat_list.js; tested by teste/test_site_ux.js.
// Checklist (LECTII L68): every generated site must pass all of these before the tester pass.
//  1. titleHasToken / quoteVerdict   a verdict that cites the title finds the exact value token in it, else unknown; a value that differs from the buyer slot is never 'fits'
//  2. showMoreInfo                    count > shown -> 'Se afișează N din M' + 'Arată mai multe' (never a silent cut at 80)
//  3. parseNumberInput                decimal comma accepted in text inputs; zero/negative/NaN/too large rejected with a visible message
//  4. matchIntents (+ SYNONYMS)       'incep', 'acvariu nou', 'cadou' reach the starter/gift intent even when the catalog has no such words
//  5. parseBudget                     'sub 150 lei' / 'pret 150 lei' / 'maxim 1.000 lei' set the price field and are removed from the words
//  6. noResultsMessage                0 hits -> 'Nu am găsit «q»' + what the shop does sell + a way on; for things the shop does not sell: 'nu avem'
//  7. explainUnits                    W/l, l/h, lph, x pe oră, M10x1, W21.8, mm interior/exterior get one plain sentence next to the first use
//  9. aggregateVerdict / labelProblems  (iter 07, L72) one verdict from several slots: empty optional slot skipped; fits on an optional attribute + unknown on the MAIN one = unknown; label must match the explanation; self-comparison never 'nu știm'
// 10. packCount                      whole-pack count ALWAYS shown when a quantity is entered (72 cards -> 2 packs of 50)
// 11. giftPlan                       gift intent = finished, safe products first (no compat dependency), then accessories; 'alegere sigură' when the giver knows nothing
// 12. expandQuery / parsePlayers / parseAge / offDomain / explainJargon   domain synonym packs, '2 jucători' and 'copil de 8 ani' read from the query, off-domain query -> 'nu am găsit', jargon glossary
//  13. partitionVisible / hiddenNote / emptyListMessage   (iter 08, L80) slot values never hide adapters; hidden items are counted and explained, never 'Nu am găsit'
//  14. notSoldMessage                 'furtun 19 mm' -> 'Magazinul nu vinde furtun de grădină' (empty category)
//  15. parseNumberInput (extended)    '19 mm', '3/4', '3/4"', '1/2 țol', '1 1/2', '16,0' parse; mmToInchClass('19 mm') -> 3/4;  applyBudget fills Preț max;  isGiftQuery ('ceva pentru grădină', 'cadou pentru tata grădinar')
//  16. (iter 09, L85-L90) applyBudget(q, fields, lastAuto): the value the site itself put into 'Preț max' while the buyer was still typing ('sub 1' -> 1) is NOT a buyer value and is overwritten as the text grows ('sub 150 lei' -> 150); parseNumberInput reads 'W' ('25 W')
//  17. giftPlan {budget, brand, sort, offset, limit}: the price filter runs on the FULL safe set, cheap picks first, 'Arată mai multe', brand and sort apply to the gift list too
//  18. lintExplanation(lvl, msg, ctx): an 'unknown' text that says 'nu ai ales modelul' while a model is chosen, names iPhone for an Android host, compares a value with itself, or says 'nimic nu se leagă' next to a real reason; packCount unknown size = a separate NOTE, never inside a 'fits' label
//  19. magnetCaseVerdict: a magnetic (MagSafe) accessory + unknown / non-magnetic case = warn, never fits;  combineSearch: typed text still searches when a host is set (the host marks, it never zeroes the result);  mergeHost opts.derivedWins -> conflicts list
//  20. (iter 10, L103) aggregateVerdict().warnings: independent warnings survive an 'unknown' label
//  8. mergeHost                       ALL host slots feed EVERY verdict: the chosen filter model also supplies its hose size and drives spare checks (derive table); explicit slot wins
(function (root) {
  const fold = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  // ---- 1 title quote
  const key = t => (t || '').toLowerCase().replace(/,/g, '.').replace(/[\s\-_]+/g, '');
  function titleHasToken(title, token) {
    if (!token) return null; const k = key(token), t = title || '', n = t.length;
    for (let i = 0; i < n; i++) {
      if (i && (/[A-Za-z0-9]/.test(t[i - 1]) || './'.includes(t[i - 1]))) continue;
      for (let j = i + 1; j <= Math.min(n, i + token.length + 4); j++) {
        if (j < n && (/[A-Za-z0-9]/.test(t[j]) || ('./,'.includes(t[j]) && j + 1 < n && /\d/.test(t[j + 1])))) continue;
        if (key(t.slice(i, j)) === k) return t.slice(i, j);
      }
    }
    return null;
  }
  const FAMILY = {thread: /(?:M\s?\d{1,2}(?:[.,]\d+)?\s?x\s?\d(?:[.,]\d+)?|W\s?\d{1,2}(?:[.,]\d+)?|G\s?\d\/\d|\d{1,2}\s?x\s?\d(?:[.,]\d+)?(?=\s|$|[,;)]))/gi, hose: /\d{1,2}(?:[.,]\d)?\s?\/\s?\d{1,2}(?:[.,]\d)?(?=\s*mm\b|\s|$|[,;)])/gi, watt: /\d{1,4}(?:[.,]\d)?\s?W\b/g};
  function quoteVerdict(title, hostValue, family, opts) {   // -> {verdict: fits|block|warn|unknown, basis, quote, ro}
    opts = opts || {}; const rx = family instanceof RegExp ? family : FAMILY[family];
    if (!hostValue) return {verdict: 'unknown', basis: null, quote: null, ro: 'Spune-ne ce ai tu (valoarea din sloturile tale) ca să verificăm.'};
    const vals = (title || '').match(new RegExp(rx.source, rx.flags.includes('g') ? rx.flags : rx.flags + 'g')) || [], hit = titleHasToken(title, hostValue);
    if (hit && (vals.some(v => key(v) === key(hostValue)) || !vals.length)) return {verdict: 'fits', basis: 'title', quote: hit, ro: 'Titlul spune «' + hit + '», ca al tău.'};
    if (vals.length) { const other = Array.from(new Set(vals.map(v => v.trim()))).join(', ');
      return opts.adapter ? {verdict: 'warn', basis: 'title', quote: vals[0], ro: 'Titlul spune «' + other + '», nu «' + hostValue + '» ca la tine; e un adaptor? Verifică ambele capete pe pagina produsului.'}
                          : {verdict: 'block', basis: 'title', quote: vals[0], ro: 'Nu se potrivește: titlul spune «' + other + '», iar tu ai «' + hostValue + '».'}; }
    return {verdict: 'unknown', basis: null, quote: null, ro: 'Valoarea nu e scrisă în titlu; verifică pe pagina produsului.'};
  }
  // ---- 2 show more
  function showMoreInfo(total, shown, step) {
    step = step || 80; const more = total > shown;
    return {hasMore: more, next: more ? Math.min(total, shown + step) : shown, remaining: Math.max(0, total - shown),
            text: more ? 'Se afișează ' + shown + ' din ' + total + ' produse.' : (total ? 'Se afișează toate cele ' + total + ' produse.' : ''), button: more ? 'Arată mai multe (' + Math.min(step, total - shown) + ')' : null};
  }
  // ---- 3 number input (iter 08, L78: '19 mm', '3/4', '3/4"', '1/2 țol', '1 1/2', '16,0' must all parse; decimal comma; zero/negative/NaN rejected)
  const INCH_MM = 25.4, UNIT_RX = /^(.*?)\s*(milimetri|milimetru|mm|centimetri|cm|metri|m|bari|bar|atm|lei|ron|buc|l\/h|wați|wati|watt|w|inch|țoli|toli|țol|tol|in|")\s*$/i;
  const toNum = str => parseFloat(str.replace(/(\d)\.(\d{3})(?!\d)/g, '$1$2').replace(',', '.'));
  function parseNumberInput(text, opts) {
    opts = opts || {}; const label = opts.label || 'Valoarea', min = opts.min === undefined ? 0 : opts.min, max = opts.max === undefined ? 1e6 : opts.max, unit = opts.unit ? ' ' + opts.unit : '', target = opts.unit || null;
    let s = String(text === undefined || text === null ? '' : text).trim().replace(/[”“″'‘’]/g, m => /[”“″]/.test(m) ? '"' : "'");
    if (!s) return {ok: true, value: null, empty: true, error: null};
    let u = null; const um = UNIT_RX.exec(s); if (um && um[1] !== '' ) { u = um[2].toLowerCase().replace('ț', 't'); s = um[1].trim(); }
    const bad = {ok: false, value: null, error: label + ': scrie un număr, de exemplu ' + (target === 'mm' ? '19, 12,5 sau 3/4' : '60 sau 12,5') + '.'};
    let v, inch = null, isInch = ['inch', 'toli', 'tol', 'in', '"'].includes(u);
    const fr = /^(?:(\d+)\s+)?(\d+)\s*\/\s*(\d+)$/.exec(s);
    if (fr) { const w = fr[1] ? +fr[1] : 0, a = +fr[2], b = +fr[3]; if (!b) return bad; v = w + a / b; inch = (w ? w + ' ' : '') + a + '/' + b; isInch = true; if (u && !['inch', 'toli', 'tol', 'in', '"'].includes(u)) return bad; }
    else { const c = s.replace(/\s+/g, ''); if (!/^[+-]?\d+(?:[.,]\d+)?$/.test(c.replace(/(\d)\.(\d{3})(?!\d)/g, '$1$2'))) return bad; v = toNum(c); }
    if (isInch) { if (target && target !== 'mm' && target !== 'cm' && target !== 'm') return bad; inch = inch || String(v).replace('.', ','); v = v * INCH_MM; if (target === 'cm') v /= 10; if (target === 'm') v /= 1000; v = Math.round(v * 100) / 100; }
    else if (u && target) { if (['w', 'wati', 'watt'].includes(u) && String(target).toLowerCase() === 'w') u = target.toLowerCase(); const F = {mm: 1, milimetri: 1, milimetru: 1, cm: 10, centimetri: 10, m: 1000, metri: 1000}, T = {mm: 1, cm: 10, m: 1000}; if (F[u] !== undefined && T[target] !== undefined) v = v * F[u] / T[target]; else if (u !== String(target).toLowerCase() && !(u === 'bari' && target === 'bar') && !(u === 'ron' && target === 'lei')) return {ok: false, value: null, error: label + ': aici se scrie în ' + target + ', nu în ' + u + '.'}; }
    if (!(v > min)) return {ok: false, value: null, error: label + ' trebuie să fie mai mare decât ' + min + unit + '.'};
    if (v > max) return {ok: false, value: null, error: label + ' nu poate depăși ' + max + unit + '.'};
    return {ok: true, value: v, inch, error: null};
  }
  function mmToInchClass(mm, table, tol) {   // table {'1/2': 12.7, '3/4': 19.1} -> nominal inch label within tol mm (default 1.2): '19 mm' -> '3/4'
    tol = tol === undefined ? 1.2 : tol; let best = null, bd = 1e9; Object.keys(table || {}).forEach(k => { const d = Math.abs(table[k] - mm); if (d <= tol && d < bd) { best = k; bd = d; } }); return best;
  }
  // ---- 4 intent synonyms
  const SYNONYMS = {starter: ['incep', 'incepator', 'incepatori', 'primul', 'prima', 'nou', 'noua', 'pornire', 'pornesc', 'start', 'de la zero', 'set de inceput', 'nu stiu de unde sa incep'], gift: ['cadou', 'cadouri', 'cadoul', 'sigur', 'universal', 'nu stiu ce sa aleg', 'surpriza', 'pentru prieten', 'aniversare', 'craciun', 'zi de nastere', 'ofer']};
  const RELATIVES = ['tata', 'mama', 'bunic', 'bunicul', 'bunica', 'bunicii', 'sot', 'sotul', 'sotie', 'sotia', 'socru', 'socrul', 'nas', 'nasul', 'cumnat', 'coleg', 'colega', 'prieten', 'prietena', 'vecin', 'vecina', 'unchi', 'matusa', 'frate', 'sora', 'fiu', 'fiica', 'sefa', 'seful'];
  function isGiftQuery(q, domainWords) {   // iter 08, L79: 'ceva pentru gradina', 'cadou pentru tata gradinar', 'pentru mama care iubeste florile' = a gift even without the word 'cadou'
    const f = ' ' + fold(q).replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim() + ' ', dom = (domainWords || []).map(fold);
    const hasDom = dom.some(d => f.includes(' ' + d) ), cue = (SYNONYMS.gift || []).some(sy => f.includes(' ' + sy + ' ') || (sy.length >= 5 && f.includes(' ' + sy)));
    if (cue) return {gift: true, why: 'cuvânt de cadou'};
    if (hasDom && /\bpentru\s+(?:un\s+|o\s+)?(?:\w+\s+)?(?:\w+\s+)?(?:\w+\s+)?(?:gradinar|gradinarit|pasionat|iubitor)/.test(f)) return {gift: true, why: 'pentru un pasionat'};
    if (hasDom && RELATIVES.some(r => f.includes(' ' + r + ' '))) return {gift: true, why: 'rudă + domeniu'};
    if (/\bceva pentru\b/.test(f) && hasDom) return {gift: true, why: '«ceva pentru» + domeniu'};
    return {gift: false, why: null};
  }
  function matchIntents(q, intents, opts) {   // intents: [{id, kind?: 'starter'|'gift', phrases:[...]}] -> ids best first; kind joins SYNONYMS[kind]
    const f = ' ' + fold(q).replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim() + ' '; const out = [];
    intents.forEach(it => {
      let score = 0;
      if (it.requires_any && it.requires_any.length && !it.requires_any.some(w => f.includes(' ' + fold(w)))) return;   // iter 08, L82: 'conector 3/4' must not open the click intent; the intent states the words it needs
      if (it.excludes_when && new RegExp(it.excludes_when, 'i').test(f)) return;
      (it.phrases || []).forEach(p => { const fp = fold(p).trim(); if (fp && f.includes(' ' + fp + ' ')) score = Math.max(score, 3); });
      ((SYNONYMS[it.kind] || []).concat(((opts && opts.extraSynonyms) || {})[it.kind] || []).map(fold)).forEach(sy => { if (sy && (f.includes(' ' + sy + ' ') || (sy.length >= 5 && f.includes(' ' + sy)))) score = Math.max(score, 2); });   // 10b (L113): opts.extraSynonyms = the pack's intent_synonyms {starter: [...], gift: [...]}
      if (!score && it.kind === 'gift' && opts && opts.domainWords && isGiftQuery(q, opts.domainWords).gift) score = 2;
      if (score) out.push({id: it.id, score});
    });
    return out.sort((a, b) => b.score - a.score);
  }
  // ---- 5 budget in the query
  function parseBudget(q, opts) {   // v15: opts.words = the currency words of the shop (default lei / ron), e.g. ['usd']
    let s = ' ' + fold(q) + ' ', max = null, min = null;
    const cw = ((opts && opts.words) || ['lei', 'ron']).map(w => String(w).toLowerCase().replace(/[^a-z0-9]/g, '')).filter(Boolean), cwx = cw.join('|');
    const num = '(\\d{1,3}(?:[.\\s]\\d{3})+|\\d+)(?:[.,](\\d+))?', cur = '\\s*(?:' + cwx + ')?';
    const val = m => parseFloat((m[1].replace(/[.\s]/g, '')) + (m[2] ? '.' + m[2] : ''));
    const rules = [[new RegExp('\\b(?:sub|pana la|maxim|max|cel mult|mai ieftin de|nu mai mult de|buget|bugetul|pret|pretul)\\s*(?:de\\s*)?' + num + cur + '(?!\\w)'), 'max'], [new RegExp('\\b(?:peste|minim|min|cel putin|mai mult de)\\s*' + num + cur + '(?!\\w)'), 'min'], [new RegExp('(?:^|\\s)' + num + '\\s*(?:' + cwx + ')\\b'), 'max']];
    for (const [rx, kind] of rules) { const m = rx.exec(s); if (m) { const v = val(m); if (kind === 'max' && max === null) max = v; if (kind === 'min' && min === null) min = v; s = s.replace(m[0], ' '); } }
    return {query: s.replace(/\s+/g, ' ').trim(), max, min};
  }
  function applyBudget(q, fields, lastAuto, opts) {   // v15: opts = {words, label}: the shop currency (default lei)   // iter 08, L79: the budget typed in the search box MUST fill 'Preț max' (and confirm it); a field the buyer already filled is never overwritten.
    // iter 09, L87: while typing 'cadou sub 150 lei telefon' the box first reads 'sub 1' and fills 1; that auto value is not the buyer's: lastAuto = {pmax, pmin} remembers what the SITE wrote, so the next keystroke may replace it (or clear it when the budget words are deleted).
    const b = parseBudget(q, opts), cl = (opts && opts.label) || 'lei', orig = fields || {}; lastAuto = lastAuto || {}; const f = Object.assign({}, orig), fill = {}, clear = {}; let confirm = '';
    ['pmax', 'pmin'].forEach(k => { if (f[k] !== undefined && f[k] !== '' && lastAuto[k] !== undefined && String(f[k]) === String(lastAuto[k])) { f[k] = ''; if ((k === 'pmax' ? b.max : b.min) === null) clear[k] = true; } });
    if (b.max !== null && !f.pmax) { fill.pmax = b.max; confirm = 'Buget din căutare: până la ' + String(b.max).replace('.', ',') + ' ' + cl + ', pus la «Preț max».'; }
    if (b.min !== null && !f.pmin) { fill.pmin = b.min; confirm += (confirm ? ' ' : '') + 'Minim ' + String(b.min).replace('.', ',') + ' ' + cl + ', pus la «Preț min».'; }
    return {query: b.query, max: b.max, min: b.min, fill, clear, confirm, auto: Object.assign({}, lastAuto, fill)};
  }
  // ---- 6 no results
  function noResultsMessage(q, opts) {
    opts = opts || {}; const nu = (opts.notSold || []).find(w => fold(q).includes(fold(w)));
    if (nu) return 'Nu avem «' + nu + '» în acest magazin. ' + (opts.alternative ? opts.alternative : 'Poți căuta altceva sau alege o categorie.');
    const tips = (opts.suggest || []).slice(0, 4).map(x => '«' + x + '»').join(', ');
    return 'Nu am găsit «' + q + '». ' + (tips ? 'Încearcă ' + tips + ', ' : 'Încearcă ') + 'alege o categorie sau scrie mai puține cuvinte.' + (opts.priceHint ? ' Dacă ai scris un preț, îl punem la «Preț max».' : '');
  }
  // ---- 7 plain Romanian units
  const GLOSS = [
    [/\bW\/l\b/, 'W/l = wați pe litru de apă: cât de puternic e încălzitorul față de volumul acvariului (potrivit: 0,5 până la 2).'],
    [/\b(?:l\/h|lph|l \/ h)\b/i, 'l/h = litri pe oră: câtă apă trece prin aparat într-o oră.'],
    [/\b\d+(?:,\d+)?x pe or[ăa](?!\w)/i, '„de 3x pe oră” = toată apa din acvariu trece de 3 ori într-o oră prin filtru; potrivit între 3 și 10.'],
    [/\bM10x1\b/i, 'M10x1 = filetul buteliilor de CO2 de unică folosință (diametru 10 mm, pas 1).'],
    [/\bW21[.,]8\b/i, 'W21.8 = filetul standard al buteliilor de CO2 reîncărcabile.'],
    [/\b\d{1,2}\s?\/\s?\d{1,2}\s?mm\b/i, '12/16 mm = diametrul interior / exterior al furtunului, în milimetri.']
  ];
  function explainUnits(text) { const out = []; GLOSS.forEach(([rx, ro]) => { if (rx.test(text || '')) out.push(ro); }); return out; }
  // ---- 8 host slots feed every verdict
  function mergeHost(slots, derive, opts) {   // slots: {model, hose, vol, ...}; derive: {model: m => ({hose: '12/16'})}. Explicit values win UNLESS opts.derivedWins (iter 09, L85: a value derived from a KNOWN identity beats a contradicting typed slot); derived values are flagged in host._src; contradictions in host._conflicts.
    opts = opts || {}; const host = Object.assign({}, slots), src = {}, conflicts = []; Object.keys(slots || {}).forEach(k => { if (slots[k] !== null && slots[k] !== undefined && slots[k] !== '') src[k] = 'slot'; });
    Object.keys(derive || {}).forEach(k => { if (host[k]) { const d = derive[k](host[k]) || {}; Object.keys(d).forEach(dk => { if (host[dk] === null || host[dk] === undefined || host[dk] === '') { host[dk] = d[dk]; src[dk] = 'derivat din ' + k; } else if (String(host[dk]) !== String(d[dk])) { src[dk + '_conflict'] = 'slotul tău (' + host[dk] + ') ≠ filtrul ales (' + d[dk] + ')'; conflicts.push({attr: dk, typed: host[dk], derived: d[dk], from: k}); if (opts.derivedWins) { host[dk] = d[dk]; src[dk] = 'derivat din ' + k + ' (peste ce ai ales)'; } } }); } });
    host._src = src; host._conflicts = conflicts; return host;
  }

  // ---- 9 verdict aggregation (L72)
  const LABELS = {fits: 'Se potrivește', warn: 'Atenție', block: 'Nu se potrivește', unknown: 'Nu știm încă'};
  function aggregateVerdict(parts) {   // parts: [{slot, lvl: fits|warn|block|unknown|null, main?: bool, optional?: bool, empty?: bool, msg}] -> {lvl, label, why, skipped, notes}
    const used = [], skipped = [];
    (parts || []).forEach(p => { const empty = p.empty || p.lvl === null || p.lvl === undefined || p.lvl === 'empty'; if (empty && p.optional && !p.main) skipped.push(p.slot); else used.push(empty ? Object.assign({}, p, {lvl: 'unknown'}) : p); });
    if (!used.length) return {lvl: null, label: null, why: [], skipped, notes: []};
    const any = l => used.some(p => p.lvl === l), mains = used.filter(p => p.main);
    let lvl;
    if (any('block')) lvl = 'block';
    else if (mains.some(p => p.lvl === 'unknown')) lvl = 'unknown';            // fits on an optional attribute never lifts an unknown main one
    else if (any('warn')) lvl = 'warn';
    else if (any('unknown') && !mains.length) lvl = 'unknown';
    else lvl = 'fits';                                                          // an unknown OPTIONAL attribute with a fitting main one stays fits, listed in notes
    const order = {block: 0, unknown: 1, warn: 2, fits: 3}, why = used.slice().sort((a, b) => order[a.lvl] - order[b.lvl]).map(p => ({slot: p.slot, lvl: p.lvl, msg: p.msg}));
    const notes = lvl === 'unknown' ? used.filter(p => p.lvl === 'fits').map(p => p.msg) : used.filter(p => p.lvl === 'unknown').map(p => p.msg);
    const warnings = lvl === 'unknown' ? used.filter(p => p.lvl === 'warn').map(p => ({slot: p.slot, msg: p.msg})) : [];   // (iter 10, L103) a warning that does not depend on the unknown value (abrasive fibre + brass nozzle) is ALWAYS shown, even when the label is 'unknown'
    return {lvl, label: LABELS[lvl], why, skipped, notes, warnings};
  }
  const POS = /(ca al t[ăa]u|ca în titlu|ca in titlu|încape|incape|intr[ăa] în|se potrive[sș]te(?! doar)|este cel pu[țt]in cât)/i, NEG = /(nu se potrive[sș]te|nu știm|nu stim|mai mic[ăa] decât|nu încape|nu incape|alt produs)/i;
  function lintExplanation(lvl, msg, ctx) {   // -> list of problems (empty = consistent). ctx (iter 09, L89) = {hostModel: bool, hostBrand: 'iphone'|'android'|..., filled: bool}
    const out = [], m = msg || ''; ctx = ctx || {};
    if (ctx.hostModel && /(?:nu ai ales|nu ai spus)[^.]{0,40}model/i.test(m)) out.push('says_no_model_but_model_chosen');
    if ((ctx.productBrand || ctx.hostBrand) && (ctx.productBrand || ctx.hostBrand) !== 'iphone' && lvl === 'unknown' && /nu ai ales[^.]{0,60}iPhone 15, 15 Plus/i.test(m)) out.push('wrong_brand_example');
    if (lvl === 'unknown' && /nimic din ce ai completat/i.test(m) && ctx.relevant) out.push('says_nothing_matches_but_slot_relevant');
    const tf = /titlul\s*\(([^)]+)\)\s*(?:și|si)\s*fi[sș]a[^()]*\(([^)]+)\)\s*numesc/i.exec(m); if (tf && fold(tf[1]).trim() === fold(tf[2]).trim()) out.push('self_comparison');
    if (lvl === 'unknown' && /nu știm|nu stim/i.test(m) && /\b(?:se potrive[sș]te|ca al t[ăa]u|chiar cât)\b/i.test(m.replace(/nu se potrive[sș]te/gi, '')) && !/(dar|însă|iar|totuși)/i.test(m)) out.push('unknown_with_positive_claim');
    if (lvl === 'unknown' && POS.test(m) && !NEG.test(m)) out.push('label_unknown_over_match');
    if (lvl === 'fits' && NEG.test(m)) out.push('label_fits_over_negative');
    if (lvl === 'fits' && /pagina nu scrie câte|nu scrie câte/i.test(m) && !ctx.allowNote) out.push('fits_label_with_unknown_pack');
    if (lvl === 'block' && POS.test(m) && !NEG.test(m)) out.push('label_block_over_match');
    const self = /(?:Titlul|titlul)\s+(?:numește|numeste|spune)\s+«([^»]+)»,\s*(?:iar\s+)?tu ai\s+«([^»]+)»/.exec(m);
    if (self && self[1].trim().toLowerCase() === self[2].trim().toLowerCase()) out.push('self_comparison');
    return out;
  }
  function labelProblems(res) {   // res from aggregateVerdict (or a site's own {lvl, label?, why:[{lvl,msg}]})
    const out = []; if (!res || !res.lvl) return out;
    if (res.label && LABELS[res.lvl] && res.label !== LABELS[res.lvl]) out.push('label_text_mismatch');
    (res.why || []).forEach(w => lintExplanation(w.lvl, w.msg).forEach(x => out.push(x + ':' + w.slot)));
    const why = res.why || [];
    if (res.lvl === 'unknown' && why.length && why.every(w => w.lvl === 'fits' || w.lvl === 'warn')) out.push('unknown_without_unknown_part');
    if (res.lvl === 'fits' && why.some(w => w.lvl !== 'fits')) out.push('fits_with_nonfits_part');
    return out;
  }
  function ageVerdict(userAge, minAge, who) {   // plain Romanian; never 'sub vârsta ta'
    who = who || 'jucătorul'; if (!minAge) return {lvl: 'unknown', ro: 'Nu scrie vârsta recomandată.'};
    if (userAge === null || userAge === undefined || userAge === '') return null;
    return userAge >= minAge ? {lvl: 'fits', ro: 'Recomandat de la ' + minAge + ' ani; ' + who + ' are ' + userAge + ' ani, deci e în regulă.'} : {lvl: 'warn', ro: 'Recomandat de la ' + minAge + ' ani; ' + who + ' are ' + userAge + ' ani, deci e prea mic pentru acest produs.'};
  }
  // ---- 10 whole packs, always shown
  function packCount(need, packSize, opts) {   // need = units wanted (cards), packSize = units per pack
    opts = opts || {}; const unit = opts.unit || 'bucăți', one = opts.packWord || 'pachet', many = opts.packWords || 'pachete';
    if (!need || need <= 0) return null;
    if (!packSize || packSize <= 0) return {packs: null, total: null, extra: null, price: null, note: true, unknownPack: true, ro: 'Ai nevoie de ' + need + ' ' + unit + ', dar pagina nu scrie câte ' + unit + ' are un ' + one + '; verifică pe pagina produsului.'};   // iter 09, L90: `note` = shown BESIDE the label, never inside a 'Se potrivește' text, and without the words 'nu știm'
    const packs = Math.ceil(need / packSize - 1e-9), total = packs * packSize, extra = total - need, price = opts.price ? Math.round(packs * opts.price * 100) / 100 : null;
    const ro = need + ' ' + unit + ' → ' + packs + ' ' + (packs === 1 ? one : many) + ' de ' + packSize + ' (' + total + ' ' + unit + (extra ? ', ' + extra + ' în plus' : ', fără surplus') + ')' + (price !== null ? ', în total ' + String(price).replace('.', ',') + ' ' + (opts.currency || 'lei') : '') + '.';
    return {packs, total, extra, price, ro};
  }
  // ---- 11 gift plan: finished + self-contained + spec data supports the claim (iter 08, L79); accessories that need an existing system never in the gift list
  function giftPlan(products, opts) {   // products: [{id, role, finished?, needsHost?, hasSpec?: bool, price, rank?, brand?}]; opts {budget, brand, sort: 'rank'|'asc'|'desc', offset, limit, includeAccessories?: false}
    // iter 09, L88: budget / brand / sort run on the FULL safe set BEFORE the page is cut (the 6 closest to the ceiling hid the 12-lei picks); cheap picks lead; 'Arată mai multe' pages through the rest
    opts = opts || {}; const okp = p => p && (opts.budget ? p.price <= opts.budget : true) && (!opts.brand || fold(p.brand || p.b || '') === fold(opts.brand));
    const cmp = opts.sort === 'desc' ? ((a, b) => b.price - a.price) : opts.sort === 'asc' ? ((a, b) => a.price - b.price) : ((a, b) => ((b.rank || 0) - (a.rank || 0)) || (a.price - b.price));
    const fin = (products || []).filter(p => okp(p) && p.finished && !p.needsHost).sort(cmp);
    const safeAll = fin.filter(p => p.hasSpec !== false), unsupported = fin.filter(p => p.hasSpec === false);   // hasSpec undefined = legacy caller, treated as supported
    const acc = (products || []).filter(p => okp(p) && !p.finished), lim = opts.limit || 12, off = opts.offset || 0, page = safeAll.slice(off, off + lim);
    const note = safeAll.length ? 'Alegere sigură: un produs gata de folosit, care nu depinde de ce are deja cel care primește darul.'
      : unsupported.length ? 'Nu putem promite că vreun produs e „alegere sigură”: kiturile de mai jos sunt gata făcute, dar pagina lor nu listează ce conțin sau cu ce se leagă; verifică înainte să cumperi.'
      : 'Nu avem un produs gata de folosit în bugetul ales' + (opts.brand ? ' și marca aleasă' : '') + '.';
    const nextOff = off + lim;
    return {safe: page, total: safeAll.length, shown: Math.min(safeAll.length, off + page.length), hasMore: nextOff < safeAll.length, nextOffset: nextOff < safeAll.length ? nextOff : null, moreButton: nextOff < safeAll.length ? 'Arată mai multe (' + Math.min(lim, safeAll.length - nextOff) + ')' : null,
            unsupported: unsupported.slice(0, lim), accessories: acc.slice(0, lim), list: page.concat(unsupported).slice(0, lim), note, hasSafe: safeAll.length > 0,
            accessoriesNote: acc.length ? 'Piesele separate (aspersoare, duze, conectori) sunt pentru cine are deja instalația; nu sunt cadou de sine stătător.' : ''};
  }
  // ---- 12 search helpers
  const SYN_PACKS = {
    boardgames: [['insert', 'inserturi', 'organizator', 'organizatoare', 'organizer', 'sortator', 'cutie interior', 'depozitare'], ['extensie', 'extensii', 'expansiune', 'expansiuni', 'expansion', 'extension'], ['huse', 'husa', 'sleeves', 'sleeve', 'protectori', 'protectoare', 'folii carti'],
      ['playmat', 'covoras', 'covorase', 'mat'], ['zar', 'zaruri', 'dice'], ['joc', 'jocuri', 'game', 'games'], ['carti de joc', 'cartile jocului', 'carti']]
  };
  function expandQuery(q, packs) {   // -> {groups: [[alt,...], ...], matchedPacks}  AND of OR; words outside every pack are single-alt groups
    let rest = ' ' + fold(q).replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim() + ' '; const groups = [];
    (packs || []).forEach(g => { const alts = g.map(fold).sort((a, b) => b.length - a.length); let hit = false;
      alts.forEach(w => { if (rest.includes(' ' + w + ' ')) { hit = true; rest = rest.split(' ' + w + ' ').join('  '); } });
      if (hit) groups.push(g.map(fold)); });
    rest.trim().split(/\s+/).filter(Boolean).forEach(w => groups.push([w]));
    return {groups, matchedPacks: groups.filter(g => g.length > 1).length};
  }
  const NUMW = {un: 1, unu: 1, doi: 2, doua: 2, trei: 3, patru: 4, cinci: 5, sase: 6, sapte: 7, opt: 8};
  function parsePlayers(q) {   // '2 jucatori', 'pentru 3 persoane', 'in doi', 'de la 2 la 4 jucatori' -> {players, min, max, query}
    let s = ' ' + fold(q) + ' '; const W = '(?:jucatori|jucator|persoane|oameni|players|jucatorii)';
    let m = new RegExp('(?:de la\\s+)?(\\d{1,2})\\s*(?:-|la|pana la)\\s*(\\d{1,2})\\s*' + W).exec(s);
    if (m) { s = s.replace(m[0], ' '); return {players: null, min: +m[1], max: +m[2], query: s.replace(/\s+/g, ' ').trim()}; }
    m = new RegExp('(?:pentru|in|de|cu)?\\s*(\\d{1,2})\\s*' + W).exec(s);
    if (!m) { const wm = new RegExp('(?:pentru|in|de|cu)?\\s*(' + Object.keys(NUMW).join('|') + ')\\s*' + W + '|\\bin\\s+(doi|trei|patru|cinci)\\b').exec(s); if (wm) { const v = NUMW[wm[1] || wm[2]]; s = s.replace(wm[0], ' '); return {players: v, min: v, max: v, query: s.replace(/\s+/g, ' ').trim()}; } return {players: null, min: null, max: null, query: s.replace(/\s+/g, ' ').trim()}; }
    s = s.replace(m[0], ' '); const v = +m[1]; return {players: v, min: v, max: v, query: s.replace(/\s+/g, ' ').trim()};
  }
  function parseAge(q) {   // 'copil de 8 ani', 'de 10 ani' -> {age, query}
    let s = ' ' + fold(q) + ' '; const m = /(?:pentru\s+)?(?:un\s+|o\s+)?(?:copil|baiat|fata|fiica|fiu|nepot|nepoata)?\s*(?:de\s+|in varsta de\s+)?(\d{1,2})\s*ani\b/.exec(s);
    if (!m) return {age: null, query: s.replace(/\s+/g, ' ').trim()}; s = s.replace(m[0], ' '); return {age: +m[1], query: s.replace(/\s+/g, ' ').trim()};
  }
  const STOP = new Set('de la cu pe in un o si sau pentru ce cel cea cei care mai din al ale a ai sa se e ca nu vreau caut as vrea ceva cumpar'.split(' '));
  function offDomain(q, ctx) {   // ctx {vocab: Set|Array of folded catalog tokens, domain: [words that mean 'in scope'], notSold: []} -> {off, words, ro}
    ctx = ctx || {}; const vocab = ctx.vocab instanceof Set ? ctx.vocab : new Set(ctx.vocab || []), dom = new Set((ctx.domain || []).map(fold));
    const words = fold(q).replace(/[^a-z0-9 ]+/g, ' ').split(/\s+/).filter(w => w && !STOP.has(w) && !/^\d+$/.test(w));
    if (!words.length) return {off: false, words: [], ro: ''};
    const hit = w => vocab.has(w) || dom.has(w) || (w.length >= 5 && (vocab.has(w.replace(/(?:ul|ele|ilor|uri|ii|i|e|a)$/, '')) || Array.from(dom).some(d => d.startsWith(w.slice(0, 5)))));
    const off = !words.some(hit);
    return {off, words, ro: off ? 'Nu am găsit «' + q + '»: nu vindem așa ceva aici. ' + (ctx.sells ? 'Aici găsești ' + ctx.sells + '.' : 'Încearcă o categorie din meniu.') : ''};
  }
  const GLOSS_BOARDGAMES = [
    [/\bsleeves?\b|\bhuse?\b/i, 'Huse = folii transparente în care pui cărțile ca să nu se uzeze.'], [/\binner\b/i, '„Inner” = husă interioară, subțire, se pune sub husa obișnuită.'], [/\b(?:thin|subtire)\b/i, '„Thin” = subțire (mai ieftină, mai puțină protecție).'],
    [/\bthick\b/i, '„Thick” = groasă (mai multă protecție, intră mai greu în ea).'], [/\bmatte?\b/i, '„Matte” = mată, fără reflexii.'], [/\binsert\b|\borganizator\b|\borganizer\b/i, 'Insert = suport în cutie care ține piesele sortate.'],
    [/\bplaymat\b/i, 'Playmat = covoraș de joc pus pe masă.'], [/\bD6\b|\bD8\b|\bD10\b|\bD20\b/, 'D6 = zar cu 6 fețe (la fel D8, D10, D20).'], [/\bpromo\b/i, 'Promo = piesă bonus, de obicei mică.'], [/\bextensie\b|\bexpansion\b/i, 'Extensie = completare pentru un joc pe care îl ai deja; nu se joacă singură.'],
    [/\bjoc de baz[ăa]\b|\bbase game\b/i, 'Joc de bază = jocul complet, cu care începi.'], [/\bjoc\b/i, null]
  ];
  // 10b (L113): words a buyer does not understand ('citatul', 'practică', 'titlu / etichete'): the verdict texts of every pack must be free of them (tests_from_iter10b.py scans all packs)
  const JARGON_RO = [[/\bcitatul\b/i, 'citatul'], [/\btitlu \/ etichete\b/i, 'titlu / etichete'], [/\bpractic[ăa](?![a-zăâîșț])/i, 'practică']];
  function jargonProblems(text) { return JARGON_RO.filter(([rx]) => rx.test(text || '')).map(x => x[1]); }
  function explainJargon(text, glossary) { const out = []; (glossary || GLOSS_BOARDGAMES).forEach(([rx, ro]) => { if (ro && rx.test(text || '')) out.push(ro); }); return out; }
  // ---- 13 hidden-by-filter (iter 08, L80): host slots never hide adapters / bridges; hiding is explained, never 'Nu am găsit'
  const BRIDGE_RX = /\b(?:adaptor|reductor|reduc[țt]ie|redus[ăa]?|trecere|bridge|convertor|racord\s+de\s+trecere|inserț?ie)\b/i;
  function isBridge(p, opts) { opts = opts || {}; return !!(p && (p.bridge === true || (opts.bridgeRoles || []).includes(p.role || p.r) || BRIDGE_RX.test(fold(p.title || p.t || '')))); }
  function partitionVisible(rows, opts) {   // rows [{p, f: {lvl}}] -> {shown, hidden, keptBridges}; a 'block' row is hidden unless the buyer ticked show-blocked or the part is an adapter/bridge (then it is shown WITH its verdict)
    opts = opts || {}; const shown = [], hidden = [], keptBridges = [];
    (rows || []).forEach(r => { const blocked = r.f && r.f.lvl === 'block'; if (!blocked || opts.showBlocked) shown.push(r); else if (isBridge(r.p, opts)) { shown.push(r); keptBridges.push(r); } else hidden.push(r); });
    return {shown, hidden, keptBridges};
  }
  function hiddenNote(nHidden, nBridges) {
    if (!nHidden && !nBridges) return ''; const parts = [];
    if (nHidden) parts.push(nHidden + (nHidden === 1 ? ' produs există, dar nu se potrivește' : ' produse există, dar nu se potrivesc') + ' cu ce ai ales (bifează «arată-le» ca să le vezi)');
    if (nBridges) parts.push(nBridges + (nBridges === 1 ? ' adaptor e arătat' : ' adaptoare sunt arătate') + ' cu verdictul lui, chiar dacă nu se potrivește direct, ca să vezi că există');
    return parts.join('; ') + '.';
  }
  function emptyListMessage(q, ctx) {   // 0 visible rows -> never 'Nu am găsit' when something exists but is hidden by the buyer's own slots
    ctx = ctx || {}; if (ctx.hidden) return ctx.hidden + (ctx.hidden === 1 ? ' produs există' : ' produse există') + ' pentru «' + (q || 'căutarea ta') + '», dar nu se potrivesc cu ce ai ales; bifează «arată-le» sau schimbă un filtru.';
    return noResultsMessage(q || 'filtrele alese', ctx);
  }
  // ---- 14 category the shop does not sell (iter 08, L80)
  function notSoldMessage(q, items, opts) {   // items: ['pompa submersibila' | {match: 'regex on folded query', label: 'furtun de grădină', unless: 'regex'}]; 'furtun 19 mm' -> 'Magazinul nu vinde furtun de grădină...'
    opts = opts || {}; const f = fold(q);
    for (const it of items || []) { const o = typeof it === 'string' ? {match: fold(it).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), label: it} : it;
      if (new RegExp(o.match, 'i').test(f) && !(o.unless && new RegExp(o.unless, 'i').test(f))) return 'Magazinul nu vinde ' + o.label + '. ' + (o.alt || opts.alternative || 'Poți căuta altceva sau alege o categorie.'); }
    return null;
  }
  // ---- 19 magnetic accessory + case (iter 09, L90) and search with a host set (L89)
  function magnetCaseVerdict(lvl, host, opts) {   // lvl of a MagSafe-class accessory (charger, ring) -> never 'fits' while the case is unknown or non-magnetic. host {mag: 'yes'|'no'|null (phone/case has magnets), cs: 'yes'|'no'|null (has a case), caseMagnet: 'yes'|'no'|null}
    opts = opts || {}; host = host || {}; if (lvl !== 'fits') return {lvl, msg: null};
    if (host.cs === 'no' || host.caseMagnet === 'yes') return {lvl, msg: null};
    if (host.caseMagnet === 'no') return {lvl: 'warn', msg: 'Atenție: ai spus că husa ta nu are magneți; o husă fără inel magnetic slăbește sau oprește prinderea accesoriului MagSafe. Scoate husa sau alege una „MagSafe”.'};
    return {lvl: 'warn', msg: host.cs === 'yes' ? 'Atenție: ai husă pe telefon, dar nu știm dacă are magneți; fără inel magnetic în husă, accesoriul MagSafe se prinde slab sau deloc. Verifică husa ta.' : 'Atenție: nu ai spus dacă telefonul are husă și dacă husa are magneți; o husă fără magneți slăbește prinderea accesoriului MagSafe.'};
  }
  function combineSearch(textHits, hostRows, opts) {   // textHits [ids or rows matching the typed words]; hostRows [{id, lvl}] verdicts for the chosen host. The host MARKS (verdict) and may SORT; it never zeroes a typed search.
    opts = opts || {}; const has = new Set((textHits || []).map(x => (x && x.id !== undefined) ? x.id : x)), by = {}; (hostRows || []).forEach(r => { by[r.id] = r; });
    const rows = (textHits || []).map(x => { const id = (x && x.id !== undefined) ? x.id : x; return {id, f: by[id] || null}; });
    const hostOnly = (hostRows || []).filter(r => r.lvl !== 'block').length;
    return {rows, count: rows.length, mode: 'text+host', note: rows.length === 0 && hostOnly ? 'Nu am găsit «' + (opts.query || 'căutarea ta') + '» printre produsele care se potrivesc cu ' + (opts.hostLabel || 'telefonul ales') + '. Poți schimba telefonul sau șterge căutarea.' : ''};
  }
  const api = {magnetCaseVerdict, combineSearch, isGiftQuery, applyBudget, mmToInchClass, isBridge, partitionVisible, hiddenNote, emptyListMessage, notSoldMessage, LABELS, aggregateVerdict, lintExplanation, labelProblems, ageVerdict, packCount, giftPlan, SYN_PACKS, expandQuery, parsePlayers, parseAge, offDomain, GLOSS_BOARDGAMES, explainJargon, jargonProblems, titleHasToken, quoteVerdict, FAMILY, showMoreInfo, parseNumberInput, SYNONYMS, matchIntents, parseBudget, noResultsMessage, GLOSS, explainUnits, mergeHost};
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.SiteUX = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
