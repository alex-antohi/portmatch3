# Goal status (see GOAL_10_MARKETS.md)

| market | step | review | open |
|---|---|---|---|
| craft | published (36 shops) | not reviewed | deep-research files to check |
| network | published (9 shops) | not reviewed | deep-research files to check |
| wheels | 18 shops, published: 11 ports, 19.4% of 2,997 pairs missing | PASS with line 9 OPEN (lead, after review round 2) | held-out set: port a v1 golden set for a shop crawled in both v1 and v3 |
| carbulbs | pack + research done; 12 of 29 shops passed dry run; crawl running | not reviewed | ECE R37 text not reachable (maker sheets cite it); hid_kit_legal 1 source |
| 3dprint | pack + research done (9 ports, 11 rules); shop scan running | not reviewed | nozzle_family 1 maker source (warn) |
| aquarium | not started | | |
| irrigation | not started | | |
| powertools | not started | | |
| coffee | not started | | |
| bike | not started | | |

## Wheels pack round 2 (from the AI answers of w01-w11, 2026-12-11)
- Role false positives: exhaust/turbo flanges, cylinder-head studs, steering-wheel spacers, balancing-machine nuts and flanges get wheel roles; valves get wrench_size questions.
- Missing values: valve_hole 11.3 mm; mounting_seat «ghidaj» (flat seat with guide, Japanese nuts); bolt patterns of steering-wheel hubs (out of scope).
- Universal wheel covers have no role (car_part is for model parts); no rim, centre cap or tyre role (O2).
- Role labels in English (tyre valve, wheel bolt, wheel nut, wheel centering ring): need Romanian.
- O1 centring ring >0.2 mm too large: make warn.

## Review wheels (2026-12-11, round 1)
Review agent, measured on the working tree at 6343970 (data folder: shops/w*, public/wheels/, store/shops/w*). Verdict: **FAIL**.

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 29 shop.json with pack `wheels`; 18 with raw rows and a build (wc -l raw/products.jsonl; store/shops/w*). |
| 2 | PASS | 9,138 built (9,154 raw rows); 17 shops with 200+ built (data/products.json). Only 4 shops have 200+ products with a wheel role. |
| 3 | PASS | market_gap publishable, schema-valid; 11 ports, all 11 with shops_counted >= 5 and products_should_have >= 100; 11 non-null medians. |
| 4 | PASS | fit_funnel, value_sources, index: schema-valid (jsonschema vs schema/); fit_funnel and value_sources publishable. But all built at f9f867b, before round 2: funnel now gives scope 2,756 (published 2,737), no_value 12.3% (published 7.2%). |
| 5 | PASS | 35 engine rules. 24 can block: bases physical / standard / identity / list (list blocks only with a page quote). 8 practice rules: none blocks (engine caps practice to warn; no case-level basis override). |
| 6 | PASS | 35/35 evidence_id (and every evidence_also) found in evidence/wheels.json; evidence_url and evidence_quote match the file. |
| 7 | PASS | `pytest -q tests`: 1013 passed, 1 skipped (generic test_w1a_units Classify skip, not wheels). test_wheels_pack.py exists; test_no_shop_data and generic-engine tests pass. |
| 8 | FAIL | No open job: every ai_* job folder with items is answered (page reads 136/136 etc.); 5 unanswered folders have 0 items. But data-folder ai/ files missing: category_map.json in w01; key_map.json in w01, w02, w04, w11; ai_reads.json in w17, w27, w29 (all from empty jobs). store flow_ai_pending.json files still list answered jobs as open (stale). |
| 9 | OPEN | `measure.check w02`: no held-out set; port fill 89.1%, role known 99.8%, no move over 1 pp. No wheels shop has a held-out set. The CLI still prints «PASS: 0 false allows» with no held-out set (misleading). |
| 10 | PASS | Scope 2,756 (current builds; 2,737 published). Unknown-role share 70% (6,382 of 9,138). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence: id, url, quote, rules, read | PASS | 29 quotes, all fields present; quotes 5-14 words; every listed rule exists. |
| block rule: 2 independent domains, 1 standard body or maker | PASS | 24/24 block rules have a maker or ISO source plus a second domain (Wikipedia counted once for all languages). |
| quotes under 15 words | PASS (evidence) | Evidence quotes max 14 words. The v1 `src.quote` of bolt_thread, spacer_thread (15) and spacer_thread_list (17) are 15+ words (invented test-shop quotes, not evidence). |
| URLs live + quote on page | PASS | 6 GETs, all 200, quote found on all 6 (ISO 14960, McGard, H&R, wheel-size, Wegmann TR413, Wikipedia rounding). |
| decisions.md | PASS | 12 principles with standard name/number, rule ids, basis; v1 rules: 31 kept, 12 changed, 1 refuted, 33 dropped. |
| terms.md | FAIL | 59 terms; 37 seen in 2+ shops (22 marked †, under 2). Goal: 40+, each in 2+ shops. Spot check of 6 counts from titles: within 1 shop of the file. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 8, known_gaps 12, open_questions 10; rounds.json 0 rounds and pair_slots 0 rows (as in network). |
| tolerances | PASS | 6 tolerances, source `rounding_half_unit` (a quote id); none assumed; a tolerance only widens a warn band. |

### Risks
- Shop name or domain in git or public files: none for wheels (all 119 data-folder domains and name stems vs git ls-files and public/wheels; 3 stem hits are common Romanian words of craft files).
- Port row under 3 shops / median under 5 / min or max: none (min/max keys only as method thresholds).
- Pooled count over 85% from one shop: none; top shop share per port 49-68%.
- One shop over 50% of products: no; top shop 15.9% of built, 19.0% of role-known products.
- Thin ports: many counted shops add 1-2 products. valve_hole: 157 of 167 products from 2 shops; 7 other ports have only 5 shops with 5+ products. The median counts a 1-product shop like a 500-product shop.
- Terms in 1 shop only: 22 of 59 terms (†). Rule shop basis per shop not measured.
- Domain words outside pack: only in code comments (category_map.py, map_attrs.py, make_config.py); the generic-engine test passes.
- Practice or assumed tolerance blocking: none. Paid API, POST: none seen.

### Fixes needed (most important first)
1. Write the missing AI files (empty answers) for w01, w02, w04, w11, w17, w27, w29, or change goal line 8 to "a file for each job with items".
2. Add 3+ terms seen in 2+ shops to terms.md (37 now, 40 needed), or drop the † rows from the count.
3. Rebuild and republish public/wheels after round 2 (files are from f9f867b; funnel no_value 7.2% vs 12.3% now).
4. Make one wheels held-out set so line 9 can pass; make `measure.check` print OPEN, not PASS, with no held-out set.
5. Say in the method text that valve_hole rests on 2 shops, or count a shop for a median only with 5+ products.
6. Clear the stale flow_ai_pending.json lists in store/shops/w*.

## Review wheels (2026-12-11, round 2)
Review agent, measured on the working tree at faa04ff (fixes in 460d70b; data folder: shops/w*, public/wheels/, store/shops/w*). Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (one fix: the public files are not current).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 29 shop.json with pack `wheels`; 18 with raw rows and a build (store/shops/w*/data/products.json). |
| 2 | PASS | 9,138 built; 17 shops with 200+ (only w29 under, 92). Top shop 15.9% of built. |
| 3 | PASS | Published file: 11 ports, shops_counted 6-9, products_should_have 131-482, 6 non-null medians. Regenerated now (to scratch, not published): 11 ports, shops_counted 7-11, 10 non-null medians. Both pass. |
| 4 | PASS (but stale, see risks) | market_gap, fit_funnel, value_sources and index (public_index schema) are schema-valid; all three data files publishable. |
| 5 | PASS | 35 engine rules: physical 18, practice 8, standard 4, list 4, identity 1. Practice is capped to warn by engine.js `capBasis`. The 4 list rules and ring_inner_unread give only `unknown` (no block). |
| 6 | PASS | 35/35 evidence_id and every evidence_also found in evidence/wheels.json; evidence_url and evidence_quote equal the file. |
| 7 | PASS | `pytest -q tests`: 1043 passed, 1 skipped (67.9 s). test_wheels_pack.py exists; test_no_shop_data and the generic-engine test pass. |
| 8 | PASS | All 18 built shops have category_map.json, key_map.json and ai_reads.json in shops/<id>/ai/ (the 7 missing files of round 1 now hold empty answers). Every store ai_* folder with items has an answer (ai_jobs: jobs = answers in each folder). No flow_ai_pending file left in store. |
| 9 | OPEN | `measure.check w02 --no-save`: build hit, no held-out set, products 525, role known 99.8%, port fill 89.1%, «OPEN: no held-out set, the gate did not run», exit 3. Same for w11 (exit 3). No wheels shop has a held-out set. |
| 10 | PASS | Scope 2,756 (1,447 no fit port + 1,309 checkable, current funnel). Unknown-role share 69.8% (6,382 of 9,138). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 29 quotes (maker 13, reference 12, standard 4); every field present; every listed rule exists. |
| block rule: 2 domains, 1 standard or maker | PASS | Every rule that can block has 2+ domains with a maker or ISO source. The 4 with one source (tpms_fit, tool_fit, vehicle_part, ring_inner_unread) give only `unknown`. |
| quotes under 15 words | PASS | Evidence quotes max 14 words. The v1 `src.quote` history fields of 3 rules are still 15+ words (test-shop quotes, not evidence). |
| URLs live + quote on page | PASS | 7 GETs, all 200, quote found on all 7: ISO 4107 and ISO 24163 committee pages, de.wikipedia Radschraube (2 quotes), McGard lug bolts, Unified Thread Standard, Lug nut. |
| decisions.md | PASS | Principles with standard, rule ids and basis; every v1 rule marked kept / changed / refuted / dropped. |
| terms.md | PASS | 70 terms, 49 seen in 2+ shops (was 37). 7 of the 49 carry no port (material, finish, strength class, short head, alloy/steel rim, imbus, thread length): 42 with a port or role. Spot check of 10 counts from titles and spec lines: equal to the file (one within 1). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 8, known_gaps 12, open_questions 10; rounds.json 0 rounds, pair_slots 0 rows (as in network). |
| tolerances | PASS | 6 tolerance blocks, source `rounding_half_unit` (a quote id); none assumed. 3 range_fit rules (spacer_rim, spacer_hub, adapter_hub) have an edge band of 0.2 mm with no source; it gives only warn. |

### Risks
- Public files not current (round-1 fix 3 only half done): market_gap.json and index.json were made 2026-12-11T11:03Z at b0a0478; fit_funnel.json and value_sources.json at f9f867b (10:43Z). The fix commit 460d70b is 11:13Z. The published headline is 19.4% of 2,997 pairs; the current code on the same builds gives 22.9% of 3,135 (shops_counted per port 7 -> 10). The published funnel says no_value 7.2%, scope 2,737; current: 12.3%, 2,756. This status row already quotes 22.9%, so the row and the public file disagree.
- Shop name or domain in git or public files: none. 162 domains of all shops/*/shop.json vs every git ls-files file and public/wheels: 0 hits; 58 wheels name and domain stems (word match): 0 hits.
- Port row under 3 shops: none. Median under 5 shops: none (with the 5+ product rule, current code). Min or max: none (only threshold keys).
- Pooled count over 85% from one shop: none; top shop share per listed port 49-68%. valve_hole: 2 shops give 157 of 167 products (median now null; the pooled 70.7% still rests on 2 shops).
- One shop over 50% of products: no (15.9%).
- AI files of round-1 fix 1 carry the time «2026-12-11T18:00:00», later than this review (13:20 local): an invented time, not a product value.
- Robots: every wheels crawl.json records robots. No POST in portmatch/. No paid API call seen.
- Domain words outside the pack: the generic-engine test passes.

### Round-1 fixes re-checked
1. AI files: done (all 54 present). 2. Terms: done (49 in 2+ shops). 3. Rebuild and republish: NOT done (see risks). 4. check prints OPEN, exit 3: done; held-out set: not made (line 9 stays OPEN). 5. A shop enters a median only with 5+ products: done in code and tests, not yet in the published file. 6. Stale flow_ai_pending files: gone; enrich.py deletes the result file after reading.

### Fixes needed (most important first)
1. Republish public/wheels at 460d70b or later (`python -m portmatch.market.publish wheels`), then update this row from the new files.
2. Make one wheels held-out set so line 9 can pass (now OPEN, allowed).
3. Give the edge band of spacer_rim, spacer_hub, adapter_hub a source (or mark it `assumed`); write real times in the AI answer files.

## Irrigation pack: lead decisions (2026-12-11)
- N1 5/8" hose: a class that maps to two connector sizes (15 and 16 mm) must give unknown, not fit (0 false allows rule). Fix in pack round 2.
- N2 «24 V» with no AC/DC: read as unknown current, not AC. Fix in pack round 2.
- N3 pressure above the page max stays a warning. N4 a fitting with no thread named gets no thread part (unknown): kept.

## Queue (lead, 2026-12-11)
- 3dprint: 10 shops built (p01-p03, p07-p12, p14; 6,186 rows), about 2,800 AI questions open: start an AI-jobs agent when a slot frees.
- Crawler bug: p13 crashed with http.client.IncompleteRead (chunked body cut): must be a fetch error, not a crash. Test first, then fix in portmatch/extract.
- p06 out: the crawl stopped on a redirect to a login URL (rule: no logins).
- carbulbs: 11 shops built (l01-l04, l07, l09, l12, l13, l16-l18; 6,077 rows), about 1,500 AI questions open; l14 still crawling. Start an AI-jobs agent when a slot frees.
- aquarium: 13 shops built (6,770 rows), AI agent running; q16 out (HTTP 403 mid-crawl), q18 0 rows.
- irrigation: 12 of 28 candidates passed the dry run; crawl running.

## 3dprint pack round 2 (from the AI answers of p01-p14, 2026-12-11)
- material: add PCTG, PET, PET-CF, PPS, PPA, PPSU, PVB, PEI/ULTEM, LDPE, PCL, PC-ABS, TPE; "Flexible 98A" not matched.
- nozzle_family: MK10, MK7, Creality CR-10 / K2 quick-swap, Flashforge Creator 3, Ultimaker.
- abrasive / hardened_required: allow "no" (a page that says «Nu este abraziv» is lost).
- resin_nm: wide ranges (355-405, 365-410, 385-420, «X si 405 nm») have no value; one convention for all shops.
- temperature patterns miss «⁰C» and «℃» (all p08 temperatures only quoted).
- hardened-nozzle wording missed: «are nevoie de», «obligatoriu», «oțel întărit», «esentiala», «călit», «Duză întărită».
- check how a single-number ai_read fills a range port (`.lo`).
- no role for 3D pens and 3D scanners (out of scope is fine; say so).
- p07 text extraction drops spec-table labels (engine, generic): look at portmatch/text.

## Lead note on wheels review round 2 (2026-12-11)
- Fix 1 (stale public files): republished at HEAD; the files did not change, so write_public kept the old stamps (it keeps stamps when the content is equal). The 19.4% of 2,997 is the current number on the round-2 builds; the review's scratch rebuild (22.9% of 3,135) used pre-round-2 builds.
- Fix 2 (held-out set): queued: port the v1 golden held-out set of a wheels shop that v1 and v3 both crawled.
- Minor: the 0.2 mm edge bands of spacer_rim, spacer_hub and adapter_hub only warn (no source); the time stamp in the 8 empty AI answer files is not a real time: to fix with the held-out task.

## carbulbs pack round 2 (from the AI answers of 11 shops, 2026-12-11)
- bulb_category: the lookahead `(?![a-z0-9/])` misses «W5W/T10/501», «PY21W/BAU15S», «C5W/Sofit», «W21W/5W»; «P21W/5W» not read as P21/5W; add H10W, WY16W, PW24W, PWY24W.
- voltage_v: «12V - 32V» is read as 12 (it means both: a 24 V car gets a false block); ranges 8-48, 9-36, 9-60, 12-28, 12-38 (both) and 9-16 (12) not read; «DC»/«AC» forms.
- power_w: `(?!\s?/)` blocks «55W/bec» and «10W / 24V».
- canbus: «fara eroare de bec ars», «fără erori», «fara eroare in bord».
- light_source carried by shop keys «Sursa lumina», «Tehnologie»: not a port (decide: value only or nothing).
