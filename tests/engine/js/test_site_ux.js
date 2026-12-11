// Tests for extract/site_ux.js (iter 06, L68). Run: node teste/test_site_ux.js
const U = require(process.env.PM_LEVERS + '/site_ux.js'); const bad = [];
const ok = (n, c) => { if (!c) bad.push(n); };
// 1 title quote
let r = U.quoteVerdict('Adaptor reductor 10x1 la butelie reincarcabile', 'W21.8', 'thread'); ok('Q1_other_thread_not_fits', r.verdict === 'block' && r.quote === '10x1');
r = U.quoteVerdict('Adaptor reductor 10x1 la butelie reincarcabile', 'W21.8', 'thread', {adapter: true}); ok('Q1b_adapter_warn', r.verdict === 'warn');
r = U.quoteVerdict('Butelie CO2 de unica folosinta Blau 95 g', 'M10x1', 'thread'); ok('Q2_no_token_unknown', r.verdict === 'unknown' && !/ca în titlu/.test(r.ro) && r.quote === null);
r = U.quoteVerdict('Reductor CO2 filet M10x1 unica folosinta', 'M10x1', 'thread'); ok('Q3_fits_with_quote', r.verdict === 'fits' && r.quote === 'M10x1' && /«M10x1»/.test(r.ro));
ok('Q4_10x1_is_not_M10x1', U.titleHasToken('Reductor 10x1', 'M10x1') === null && U.titleHasToken('Reductor M10x1', '10x1') === null);
ok('Q5_hose_boundary', U.titleHasToken('Furtun 12/160 mm', '12/16') === null && U.titleHasToken('Furtun 12/16 mm', '12/16') === '12/16');
r = U.quoteVerdict('Furtun Transparent 16/22 mm 1m', '12/16', 'hose'); ok('Q6_hose_differs_block', r.verdict === 'block');
ok('Q7_decimal_comma_token', U.titleHasToken('Garnitura W21,8 14', 'W21.8') !== null);
// 2 show more
let s = U.showMoreInfo(480, 80); ok('S1', s.hasMore && s.next === 160 && /80 din 480/.test(s.text) && /Arată mai multe/.test(s.button));
s = U.showMoreInfo(60, 60); ok('S2', !s.hasMore && s.button === null && /toate cele 60/.test(s.text));
s = U.showMoreInfo(100, 80); ok('S3_last_page', s.next === 100 && /\(20\)/.test(s.button));
// 3 number inputs
ok('N1_comma', U.parseNumberInput('120,5').value === 120.5);
ok('N2_zero', !U.parseNumberInput('0', {label: 'Volumul'}).ok && /mai mare decât 0/.test(U.parseNumberInput('0', {label: 'Volumul'}).error));
ok('N3_negative', !U.parseNumberInput('-5').ok);
ok('N4_text', !U.parseNumberInput('abc').ok && /număr/.test(U.parseNumberInput('abc').error));
ok('N5_empty_ok', U.parseNumberInput('').ok && U.parseNumberInput('').value === null);
ok('N6_too_big', !U.parseNumberInput('99999999', {max: 100000}).ok);
ok('N7_thousands', U.parseNumberInput('1.000').value === 1000 && U.parseNumberInput('12.5').value === 12.5);
// 4 intent synonyms
const I = [{id: 'start', kind: 'starter', phrases: ['pornire acvariu']}, {id: 'gift', kind: 'gift', phrases: ['cadou acvariu']}, {id: 'heat', phrases: ['incalzitor acvariu']}];
const top = q => (U.matchIntents(q, I)[0] || {}).id;
ok('Y1', top('incep') === 'start' && top('vreau sa incep cu acvariu') === 'start' && top('acvariu nou') === 'start' && top('primul acvariu') === 'start' && top('set acvariu incepator') === 'start');
ok('Y2', top('cadou pentru un acvarist') === 'gift' && top('cadou') === 'gift' && top('ceva ca surpriză') === 'gift');
ok('Y3_no_false', top('incalzitor') !== 'start' && top('furtun 12/16') === undefined);
// 5 budget
let b = U.parseBudget('cadou filtru acvariu sub 150 lei'); ok('B1', b.max === 150 && b.query === 'cadou filtru acvariu');
b = U.parseBudget('filtru acvariu pret 150 lei'); ok('B2', b.max === 150 && b.query === 'filtru acvariu');
b = U.parseBudget('heater maxim 1.000 lei'); ok('B3', b.max === 1000);
b = U.parseBudget('filtru 300 lei'); ok('B4', b.max === 300 && b.query === 'filtru');
b = U.parseBudget('filtru peste 200 lei'); ok('B5', b.min === 200 && b.max === null);
b = U.parseBudget('furtun 12,5 mm'); ok('B6_no_budget', b.max === null && b.min === null && b.query === 'furtun 12,5 mm');
b = U.parseBudget('cadou sub 299,99 lei'); ok('B7_decimals', b.max === 299.99);
// 6 no results
ok('R1', /Nu avem «hrana pesti»/.test(U.noResultsMessage('hrana pesti', {notSold: ['hrana pesti']})));
ok('R2', /Nu am găsit «xyz»/.test(U.noResultsMessage('xyz', {suggest: ['filtru', 'lampa']})) && /«filtru»/.test(U.noResultsMessage('xyz', {suggest: ['filtru']})));
// 7 units
ok('U1', U.explainUnits('1,7 W/l (0,5-2)').length === 1 && /wați pe litru/.test(U.explainUnits('1,7 W/l')[0]));
ok('U2', U.explainUnits('Debit 300 lph, 3x pe oră').length === 2);
ok('U3', U.explainUnits('butelie M10x1 sau W21.8').length === 2 && U.explainUnits('Furtun 12/16 mm').length === 1);
// 8 host feeds
const derive = {model: m => ({'Eheim professionel 4 800': {hose: '12/16'}}[m])};
let h = U.mergeHost({model: 'Eheim professionel 4 800', hose: null}, derive); ok('H1_derived_hose', h.hose === '12/16' && /derivat din model/.test(h._src.hose));
h = U.mergeHost({model: 'Eheim professionel 4 800', hose: '4/6'}, derive); ok('H2_explicit_wins_conflict_flagged', h.hose === '4/6' && /≠ filtrul ales/.test(h._src.hose_conflict));
h = U.mergeHost({model: null}, derive); ok('H3_no_model_no_derive', h.hose === undefined);
// ---- iter 07 (L72-L74)
{ const parts = (a, b, c, d) => [{slot: 'game', lvl: a, main: true, msg: 'Titlul numește «Karak II», ca al tău.'}, {slot: 'players', lvl: b, optional: true, msg: 'Jocul e pentru 2-4 jucători, ca la tine.'}, {slot: 'age', lvl: c, optional: true, msg: 'Recomandat de la 8 ani; copilul are 10 ani, deci e în regulă.'}, {slot: 'lang', lvl: d, optional: true, msg: 'Ediție în limba română.'}];
  let a = U.aggregateVerdict(parts('unknown', 'fits', 'fits', null)); ok('A1_fits_optional_unknown_main_is_unknown', a.lvl === 'unknown' && a.label === 'Nu știm încă' && a.notes.length === 2);
  a = U.aggregateVerdict(parts('fits', 'fits', null, null)); ok('A2_empty_optional_skipped', a.lvl === 'fits' && a.skipped.join() === 'age,lang');
  a = U.aggregateVerdict(parts('fits', 'warn', 'fits', null)); ok('A3_warn_wins_over_fits', a.lvl === 'warn');
  a = U.aggregateVerdict(parts('block', 'fits', 'fits', null)); ok('A4_block_wins', a.lvl === 'block' && a.why[0].slot === 'game');
  a = U.aggregateVerdict([{slot: 'game', lvl: null, main: true, empty: true, msg: 'Spune-ne jocul.'}, {slot: 'players', lvl: 'fits', optional: true, msg: 'ok'}]); ok('A5_empty_main_is_unknown', a.lvl === 'unknown');
  a = U.aggregateVerdict([{slot: 'players', lvl: null, optional: true}, {slot: 'age', lvl: null, optional: true}]); ok('A6_all_empty_no_verdict', a.lvl === null);
  a = U.aggregateVerdict(parts('fits', 'unknown', 'fits', null)); ok('A7_unknown_optional_is_unknown_never_fits', a.lvl === 'unknown' && a.notes.length === 2);   // lead decision 2026-12-11: an explicit unknown part is never lifted to fits
  a = U.aggregateVerdict(parts('fits', 'unknown', 'warn', null)); ok('A7b_unknown_optional_and_warn_is_unknown_warning_kept', a.lvl === 'unknown' && a.warnings.length === 1);
  ok('A8_aggregate_never_has_label_problems', ['unknown', 'fits', 'warn', 'block'].every(x => U.labelProblems(U.aggregateVerdict(parts(x, 'fits', 'fits', null))).filter(q => !/^label_(unknown|block)_over_match/.test(q)).length === 0));
  // label vs explanation
  ok('L1_unknown_over_match_flagged', U.lintExplanation('unknown', 'Titlul numește «Karak II», ca al tău.').includes('label_unknown_over_match'));
  ok('L2_fits_over_negative_flagged', U.lintExplanation('fits', 'Nu se potrivește: husa e mai mică.').includes('label_fits_over_negative'));
  ok('L3_self_comparison_flagged', U.lintExplanation('unknown', 'Titlul numește «Karak II», tu ai «Karak II»: nu știm.').includes('self_comparison'));
  ok('L4_consistent_ok', U.lintExplanation('block', 'Nu se potrivește: husa e mai mică decât cartea.').length === 0 && U.lintExplanation('fits', 'Încape: husa e cel puțin cât cartea.').length === 0);
  ok('L5_site_result_unknown_but_all_fits', U.labelProblems({lvl: 'unknown', label: 'Nu știm încă', why: [{slot: 'players', lvl: 'fits', msg: 'ok'}, {slot: 'age', lvl: 'fits', msg: 'ok'}]}).includes('unknown_without_unknown_part'));
  ok('L6_fits_with_unknown_part_flagged', U.labelProblems({lvl: 'fits', label: 'Se potrivește', why: [{slot: 'game', lvl: 'unknown', msg: 'x'}]}).includes('fits_with_nonfits_part'));
  r = U.ageVerdict(8, 10, 'copilul'); ok('L7_age_text_plain', r.lvl === 'warn' && /prea mic/.test(r.ro) && !/sub vârsta/.test(r.ro)); ok('L8_age_empty_no_verdict', U.ageVerdict(null, 10) === null);
}
// 10 packs always shown
r = U.packCount(72, 50, {unit: 'huse', price: 19.9}); ok('P1_72_cards_2_packs', r.packs === 2 && r.total === 100 && r.extra === 28 && /72 huse → 2 pachete de 50/.test(r.ro) && /39,8 lei/.test(r.ro));
r = U.packCount(72, 100, {unit: 'huse'}); ok('P2_one_pack', r.packs === 1 && /1 pachet de 100/.test(r.ro)); r = U.packCount(100, 100); ok('P3_exact', r.packs === 1 && /fără surplus/.test(r.ro));
r = U.packCount(72, null, {unit: 'huse'}); ok('P4_pack_unknown_still_text', r.packs === null && /nu scrie câte huse/.test(r.ro) && r.note === true && !/nu știm/i.test(r.ro)); ok('P5_no_quantity_null', U.packCount(0, 50) === null && U.packCount(null, 50) === null);
r = U.packCount(51, 50); ok('P6_rounds_up', r.packs === 2);
// 11 gift
{ const prods = [{id: 'a', role: 'base', finished: true, needsHost: false, price: 120, rank: 5}, {id: 'b', role: 'sleeve', finished: false, needsHost: true, price: 30}, {id: 'c', role: 'expansion', finished: false, needsHost: true, price: 60}, {id: 'd', role: 'base', finished: true, price: 250, rank: 9}, {id: 'e', role: 'dice', finished: true, needsHost: false, price: 25, rank: 1}];
  r = U.giftPlan(prods, {budget: 200}); ok('G1_safe_picks_finished_only', r.safe.map(x => x.id).join() === 'a,e' && r.hasSafe && /Alegere sigură/.test(r.note)); ok('G2_accessories_separate', r.accessories.map(x => x.id).join() === 'b,c');
  r = U.giftPlan(prods, {budget: 10}); ok('G3_no_safe_in_budget_says_so', !r.hasSafe && /Nu avem/.test(r.note));
  ok('G4_gift_synonyms_safe', U.matchIntents('cadou joc de societate sigur', [{id: 'g', kind: 'gift', phrases: []}])[0].id === 'g' && U.matchIntents('cadou universal', [{id: 'g', kind: 'gift', phrases: []}]).length === 1); }
// 12 search
{ const P = U.SYN_PACKS.boardgames; let e = U.expandQuery('organizator cutie', P); ok('S1_insert_synonym_group', e.groups[0].includes('insert') && e.groups[0].includes('organizator'));
  e = U.expandQuery('expansiune carcassonne', P); ok('S2_extensie_expansiune', e.groups.some(g => g.includes('extensie') && g.includes('expansiune')) && e.groups.some(g => g.length === 1 && g[0] === 'carcassonne'));
  e = U.expandQuery('insert carcassonne', P); ok('S3_insert_group_plus_game', e.groups.length === 2);
  r = U.parsePlayers('joc cadou 2 jucatori sub 200 lei'); ok('S4_players_from_query', r.players === 2 && !/jucatori/.test(r.query)); r = U.parsePlayers('joc de petrecere pentru 2 persoane'); ok('S5_persoane', r.players === 2 && r.query === 'joc de petrecere');
  r = U.parsePlayers('joc in doi'); ok('S6_in_doi', r.players === 2); r = U.parsePlayers('jocuri de la 2 la 4 jucatori'); ok('S7_range', r.min === 2 && r.max === 4 && r.players === null); r = U.parsePlayers('huse 63x88'); ok('S8_no_players', r.players === null);
  r = U.parseAge('joc pentru copil de 8 ani'); ok('S9_age_from_query', r.age === 8 && r.query === 'joc'); ok('S10_no_age', U.parseAge('huse 100 buc').age === null);
  const ctx = {vocab: ['huse', 'catan', 'carcassonne', 'zaruri', 'extensie', 'joc', 'jocuri'], domain: ['joc', 'jocuri', 'huse', 'zar', 'zaruri', 'carti', 'extensie', 'insert', 'organizator'], sells: 'jocuri de societate, extensii și accesorii'};
  ok('S11_cafea_is_off_domain', U.offDomain('set cadou pentru prietenul care bea cafea', ctx).off === true && /Nu am găsit/.test(U.offDomain('ceva pentru cafea', ctx).ro)); ok('S12_domain_query_not_off', U.offDomain('huse carcassonne', ctx).off === false && U.offDomain('cadou joc de societate sigur', ctx).off === false);
  ok('S13_stopwords_only_not_off', U.offDomain('un o de', ctx).off === false);
  ok('S14_jargon_glossary', U.explainJargon('Gamegenic Inner Sleeves thin matte').length >= 3 && U.explainJargon('Matte sleeves').some(x => /mată/.test(x))); }
// 13-16 (iter 08, L78-L82): measurement input, hidden adapters, not-sold, budget fill, gift synonyms, safe-pick data, intent guards
{ const pn = (t, o) => U.parseNumberInput(t, Object.assign({label: 'Diametrul', min: 3, max: 60, unit: 'mm'}, o || {}));
  ok('M1_19_mm', pn('19 mm').ok && pn('19 mm').value === 19); ok('M2_fraction_3_4', pn('3/4').ok && Math.abs(pn('3/4').value - 19.05) < 0.01 && pn('3/4').inch === '3/4');
  ok('M3_fraction_quote', pn('3/4"').ok && pn('3/4"').inch === '3/4'); ok('M4_tol', pn('1/2 țol').ok && Math.abs(pn('1/2 țol').value - 12.7) < 0.01 && pn('1/2 toli').ok);
  ok('M5_16_0', pn('16,0').ok && pn('16,0').value === 16); ok('M6_mixed_inch', pn('1 1/2').ok && pn('1 1/2').inch === '1 1/2'); ok('M7_cm_to_mm', pn('1,9 cm').value === 19);
  ok('M8_garbage_still_rejected', !pn('abc').ok && !pn('1,5x').ok && !pn('0').ok && !pn('3/0').ok && !pn('19 kg').ok);
  ok('M9_error_mentions_fraction', /3\/4/.test(pn('abc').error)); ok('M10_old_behaviour_kept', U.parseNumberInput('120,5').value === 120.5 && U.parseNumberInput('1.000').value === 1000 && !U.parseNumberInput('-5').ok);
  ok('M11_mm_to_inch_class', U.mmToInchClass(19, {'1/2': 12.7, '5/8': 15.9, '3/4': 19.1, '1': 25.4}) === '3/4' && U.mmToInchClass(30, {'1/2': 12.7}) === null);
  const rows = [{p: {t: 'Adaptor 7 mm pentru microaspersor / microtub', r: 'emitter'}, f: {lvl: 'block'}}, {p: {t: 'Dop capăt', r: 'drip_fit'}, f: {lvl: 'block'}}, {p: {t: 'Tub 16', r: 'drip_line'}, f: {lvl: 'fits'}}];
  let v = U.partitionVisible(rows, {}); ok('H1_adapter_not_hidden_by_slot', v.shown.length === 2 && v.hidden.length === 1 && v.keptBridges.length === 1 && v.hidden[0].p.t === 'Dop capăt');
  v = U.partitionVisible(rows, {showBlocked: true}); ok('H2_show_blocked_shows_all', v.shown.length === 3);
  ok('H3_note_not_nu_am_gasit', /există, dar nu se potrivește/.test(U.hiddenNote(1, 0)) && !/Nu am găsit/.test(U.hiddenNote(2, 1)) && /adaptor e arătat/.test(U.hiddenNote(0, 1)));
  ok('H4_empty_list_with_hidden_explains', /există/.test(U.emptyListMessage('adaptor 7 mm', {hidden: 1})) && !/Nu am găsit/.test(U.emptyListMessage('adaptor 7 mm', {hidden: 1})) && /Nu am găsit/.test(U.emptyListMessage('xyz', {})));
  ok('H5_isBridge', U.isBridge({t: 'Reductor 3/4 - 1/2'}) && U.isBridge({t: 'x', bridge: true}) && !U.isBridge({t: 'Dop capăt'}));
  const NS = [{match: '^furtun(?!.*(racord|adaptor|stut|mufa|conector|picurare))', label: 'furtun de grădină', alt: 'Are racorduri pentru furtun.'}, 'pompa submersibila'];
  ok('N1_not_sold_furtun', /Magazinul nu vinde furtun de grădină/.test(U.notSoldMessage('furtun 19 mm', NS)) && U.notSoldMessage('adaptor furtun 3/4', NS) === null && /pompa submersibila/.test(U.notSoldMessage('pompa submersibila 1 cp', NS)));
  const ab = U.applyBudget('cadou pentru tata sub 250 lei', {}); ok('BU1_budget_fills_pmax', ab.fill.pmax === 250 && /pus la «Preț max»/.test(ab.confirm) && ab.query === 'cadou pentru tata');
  ok('BU2_does_not_overwrite_typed', U.applyBudget('sub 250 lei', {pmax: '100'}).fill.pmax === undefined && U.applyBudget('peste 50 lei', {}).fill.pmin === 50);
  const CU = {words: ['usd'], label: 'USD'};   // v15: the budget works in the shop currency
  { const b2 = U.parseBudget('cafea sub 50 usd', CU); ok('CUR1_budget_word_usd', b2.max === 50 && b2.query === 'cafea'); const ab2 = U.applyBudget('cafea sub 50 usd', {}, {}, CU); ok('CUR2_confirm_names_shop_currency', ab2.fill.pmax === 50 && /50 USD/.test(ab2.confirm) && !/lei/.test(ab2.confirm));
    ok('CUR3_default_still_lei', /100 lei/.test(U.applyBudget('sub 100 lei', {}).confirm) && U.parseBudget('sub 100 usd').query !== '' ); const pc = U.packCount(72, 50, {unit: 'huse', price: 19.9, currency: 'USD'}); ok('CUR4_pack_price_in_shop_currency', /39,8 USD/.test(pc.ro) && !/lei/.test(pc.ro)); }
  const DW = ['gradina', 'gradinar', 'irigatii', 'flori'];
  ok('GS1_ceva_pentru_gradina', U.isGiftQuery('ceva pentru gradina', DW).gift && U.isGiftQuery('cadou pentru tata gradinar', DW).gift && U.isGiftQuery('pentru mama care iubeste florile', DW).gift);
  ok('GS2_relative_plus_domain', U.isGiftQuery('ceva pentru bunica gradina', DW).gift && U.isGiftQuery('tata gradinar', DW).gift && !U.isGiftQuery('robinet tata', DW).gift && !U.isGiftQuery('furtun 3/4', DW).gift);
  ok('GS3_matchIntents_uses_domain_words', U.matchIntents('ceva pentru gradina', [{id: 'g', kind: 'gift', phrases: []}], {domainWords: DW}).length === 1 && U.matchIntents('ceva pentru gradina', [{id: 'g', kind: 'gift', phrases: []}]).length === 0);
  ok('IG1_requires_any', U.matchIntents('conector 3/4', [{id: 'click', phrases: ['conector'], requires_any: ['click', 'rapid', 'gardena']}, {id: 'filet', phrases: ['conector']}]).map(x => x.id).join() === 'filet' && U.matchIntents('conector rapid', [{id: 'click', phrases: ['conector'], requires_any: ['click', 'rapid']}])[0].id === 'click');
  ok('IG2_excludes_when', U.matchIntents('tub 16', [{id: 'a', phrases: ['tub'], excludes_when: '\\b16\\b'}]).length === 0);
  const prods2 = [{id: 'k1', role: 'kit', finished: true, needsHost: false, hasSpec: false, price: 30}, {id: 'k2', role: 'kit', finished: true, needsHost: false, hasSpec: true, price: 250}, {id: 'a1', role: 'sprinkler', finished: false, needsHost: true, price: 9}];
  r = U.giftPlan(prods2, {budget: 450}); ok('GP1_safe_needs_spec_data', r.safe.map(x => x.id).join() === 'k2' && r.unsupported.map(x => x.id).join() === 'k1' && r.hasSafe);
  ok('GP2_gift_list_excludes_accessories', r.list.every(x => x.finished && !x.needsHost) && r.accessoriesNote.length > 0 && r.accessories.length === 1);
  r = U.giftPlan(prods2.filter(x => x.id !== 'k2'), {budget: 450}); ok('GP3_no_promise_without_data', !r.hasSafe && !/Alegere sigură/.test(r.note) && /nu putem promite/i.test(r.note));
}

// ---- iter 09 (L85-L90)
{
  // L87: typing 'cadou sub 150 lei telefon' char by char: the site's own auto value must never freeze the field (it09: Preț max = 1)
  let field = {pmax: '', pmin: ''}, auto = {}; const typed = 'cadou sub 150 lei telefon';
  for (let i = 1; i <= typed.length; i++) { const a = U.applyBudget(typed.slice(0, i), field, auto); if (a.fill.pmax !== undefined) field.pmax = String(a.fill.pmax); if (a.clear && a.clear.pmax) field.pmax = ''; auto = a.auto; }
  ok('BU3_typing_ends_at_150_not_1', field.pmax === '150', field.pmax);
  field = {pmax: '', pmin: ''}; auto = {}; for (const q of ['sub 80', 'sub 80 lei', 'sub 80 lei c', 'c']) { const a = U.applyBudget(q, field, auto); if (a.fill.pmax !== undefined) field.pmax = String(a.fill.pmax); if (a.clear && a.clear.pmax) field.pmax = ''; auto = a.auto; }
  ok('BU4_budget_words_deleted_clear_the_auto_value', field.pmax === '', field.pmax);
  let a2 = U.applyBudget('cadou sub 150 lei', {pmax: '100'}, {pmax: 1}); ok('BU5_buyer_value_kept', a2.fill.pmax === undefined && !a2.clear.pmax);
  ok('BU6_all_it09_phrasings', ['cadou sub 150 lei telefon', 'cadou 150 lei telefon', 'telefon sub 150', 'cadou pana la 150 lei', 'cadou maxim 150 ron'].every(q => U.applyBudget(q, {}).fill.pmax === 150));
  // W unit
  ok('N8_W_unit', U.parseNumberInput('25 W', {unit: 'W'}).value === 25 && U.parseNumberInput('25w', {unit: 'W'}).value === 25 && U.parseNumberInput('45 wați', {unit: 'W'}).value === 45 && U.parseNumberInput('20 watt', {unit: 'W'}).value === 20 && U.parseNumberInput('65,5 W', {unit: 'W'}).value === 65.5);
  ok('N9_W_wrong_unit_rejected', !U.parseNumberInput('25 mm', {unit: 'W'}).ok && U.parseNumberInput('25', {unit: 'W'}).value === 25);
  // L88 gift plan: filter the FULL set, cheap first, brand + sort + show more
  const gp = []; for (let i = 0; i < 30; i++) gp.push({id: 'g' + i, finished: true, needsHost: false, hasSpec: true, price: 10 + i * 5, brand: i % 3 ? 'Baseus' : 'Samsung'});
  let g = U.giftPlan(gp, {budget: 150, limit: 6}); ok('GF1_budget_on_full_set_cheap_first', g.safe[0].price === 10 && g.total === 29 && g.hasMore && /Arată mai multe \(6\)/.test(g.moreButton), JSON.stringify([g.safe[0].price, g.total]));
  g = U.giftPlan(gp, {budget: 150, limit: 6, offset: 6}); ok('GF2_show_more_pages', g.safe[0].price === 40 && g.shown === 12);
  g = U.giftPlan(gp, {budget: 150, brand: 'samsung'}); ok('GF3_brand_applies', g.safe.length > 0 && g.safe.every(x => x.brand === 'Samsung') && g.total === 10, g.total);
  g = U.giftPlan(gp, {budget: 150, sort: 'desc', limit: 3}); ok('GF4_sort_applies', g.safe.map(x => x.price).join() === '150,145,140'); g = U.giftPlan(gp, {sort: 'asc', limit: 3}); ok('GF5_sort_asc', g.safe.map(x => x.price).join() === '10,15,20');
  g = U.giftPlan(gp, {budget: 150, brand: 'Nokia'}); ok('GF6_no_pick_says_so', !g.hasSafe && /marca aleasă/.test(g.note));
  // L89 explanation lint with context
  ok('L4_no_model_text_with_model', U.lintExplanation('unknown', 'Nu știm: nu ai ales încă modelul exact al telefonului (iPhone 15, 15 Plus).', {hostModel: true}).includes('says_no_model_but_model_chosen'));
  ok('L5_iphone_example_for_android', U.lintExplanation('unknown', 'Nu știm: nu ai ales încă modelul exact al telefonului (iPhone 15, 15 Plus, 15 Pro și 15 Pro Max sunt modele diferite).', {hostBrand: 'android'}).includes('wrong_brand_example'));
  ok('L6_title_vs_sheet_same_value', U.lintExplanation('unknown', 'Nu știm: titlul (Redmi Note 13 Pro) și fișa produsului (redmi note 13 pro) numesc modele diferite.').includes('self_comparison') && !U.lintExplanation('unknown', 'Nu știm: titlul (iPhone 18 Pro Max) și fișa produsului (iPhone 17 Pro Max) numesc modele diferite.').includes('self_comparison'));
  ok('L7_fits_label_with_unknown_pack_text', U.lintExplanation('fits', 'Titlul scrie «iPhone 15». Ai nevoie de 5 bucăți, dar pagina nu scrie câte bucăți are un pachet.').includes('fits_label_with_unknown_pack') && U.lintExplanation('fits', 'Titlul scrie «iPhone 15».').length === 0);
  // L90 magnet + case, host derived priority, search with host
  ok('MC1_unknown_case_warns', U.magnetCaseVerdict('fits', {mag: 'yes', cs: null}).lvl === 'warn' && U.magnetCaseVerdict('fits', {mag: 'yes', cs: 'yes'}).lvl === 'warn' && /magneți/.test(U.magnetCaseVerdict('fits', {mag: 'yes', cs: 'yes'}).msg));
  ok('MC2_no_case_or_magnetic_case_fits', U.magnetCaseVerdict('fits', {cs: 'no'}).lvl === 'fits' && U.magnetCaseVerdict('fits', {cs: 'yes', caseMagnet: 'yes'}).lvl === 'fits' && U.magnetCaseVerdict('fits', {cs: 'yes', caseMagnet: 'no'}).lvl === 'warn' && U.magnetCaseVerdict('block', {}).lvl === 'block');
  const cs = U.combineSearch(['a', 'b'], [{id: 'a', lvl: 'block'}, {id: 'b', lvl: 'fits'}, {id: 'c', lvl: 'fits'}]); ok('CS1_typed_text_still_searches', cs.count === 2 && cs.rows[0].f.lvl === 'block' && cs.note === '');
  ok('CS2_nothing_found_note', /Nu am găsit «redmi»/.test(U.combineSearch([], [{id: 'c', lvl: 'fits'}], {query: 'redmi', hostLabel: 'iPhone 15'}).note));
  const mh = U.mergeHost({model: 'iphone 15', conn: 'lightning'}, {model: m => ({conn: m === 'iphone 15' ? 'usbc' : 'lightning'})}, {derivedWins: true}); ok('MH1_derived_wins_and_conflict_listed', mh.conn === 'usbc' && mh._conflicts.length === 1 && mh._conflicts[0].typed === 'lightning');
  const mh2 = U.mergeHost({model: 'iphone 15', conn: 'lightning'}, {model: () => ({conn: 'usbc'})}); ok('MH2_legacy_explicit_wins_but_conflict_listed', mh2.conn === 'lightning' && mh2._conflicts.length === 1);
}
console.log(bad.length ? 'test_site_ux: FAIL ' + bad.join(',') : 'test_site_ux: OK'); process.exit(bad.length ? 1 : 0);
