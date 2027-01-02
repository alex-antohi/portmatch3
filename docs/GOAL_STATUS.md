# Goal status (see GOAL_10_MARKETS.md)

| market | step | review | open |
|---|---|---|---|
| craft | 36 shops built (48,314 products), published 2026-12-31: 6 ports, 55.0% of 30,261 pairs missing | FAIL (review round 4, 2026-12-31: 59 false fits); fixed in 44b6934; the lead found the reviewed examples correct in the new builds, no full review after the fix | held-out sets: 17m 87.7 % correct, 24m 88.7 %, 23m 96.3 %, 22m 0 false allows. The fixes of round 4 are covered by tests, not by a new review |
| network | 16 shops built (9,717 products), published 2026-12-31: 16 ports, 62.3% of 17,296 pairs missing | PASS on false fits (review round 5, 2026-12-31: 0 in 939) | held-out: n02 48 of 50, n05: 0 false allows each. The missing share rose from 46.4 to 62.3 % with seven new shops and one new port; the two causes are not split. Open for Alex: a PDU buyer gets «Nu se potrivește» on parts that are no PDU (N6) |
| wheels | 21 shops built (11,018 products), published 2026-12-31: 11 ports, 20.9% of 3,593 pairs missing | PASS (lead, after review round 2); no review tonight | held-out w02: 48 of 50, 0 false allows |
| carbulbs | 26 shops built (8,982 products), published 2027-01-02: 4 ports, 26.0% of 8,858 pairs missing | PASS (review round 2, 2026-12-11); no review tonight | held-out l03: 46 of 50, 0 false allows (47 before the shop was read again from its product pages; the set was used to find fixes: weaker proof) Round 2027-01-02: new shops l32 l34-l44 without l33; 0 open AI questions; the new shops have no held-out set; l43 is weak (17 % role known); in l36 some pages carry the text of another bulb. |
| 3dprint | 17 shops built (8,929 products), published 2026-12-31: 7 ports, 45.4% of 16,272 pairs missing | PASS on false fits (review round 3, 2026-12-31: 0 in 2,280) | held-out p07: 38 of 50, 1 false allow (a warning where the set wants a block): line 9 FAIL. All shops were read again after the review with the corrected page reader |
| aquarium | 16 shops built (4,550 products), published 2026-12-31: 5 ports, 70.2% of 3,260 pairs missing | FAIL (review round 4, 2026-12-31: 6 false fits); fixed in 44b6934; the lead found the reviewed examples correct in the new builds, no full review after the fix | held-out q01: 40 of 50, 5 false allows (all warnings where the set wants a block): line 9 FAIL |
| irrigation | 19 shops built (8,379 products), published 2026-12-31: 10 ports, 70.3% of 11,615 pairs missing | PASS (review round 2, 2026-12-11); no review tonight | held-out i06: 46 of 50, 0 false allows (used to find fixes: weaker proof) |
| powertools | 20 shops built (8,510 products), published 2026-12-31: 6 ports, 56.9% of 2,182 pairs missing | PASS (review round 1, 2026-12-11); no review tonight | held-out t13: 42 of 50, 0 false allows (used to find fixes: weaker proof). t23 was added after the review; it sells mostly one brand |
| coffee | 28 shops built (13,678 products), published 2026-12-31: 4 ports, 22.0% of 2,465 pairs missing | PASS (review round 3, 2026-12-12); no review tonight | held-out c12: 36 of 50, 1 false allow (a warning): line 9 FAIL. A far too small tamper warns because no source gives a limit |
| bike | 18 shops built (9,245 products), published 2026-12-31: 13 ports, 29.3% of 2,648 pairs missing | PASS (review round 3, 2026-12-12); no review tonight | held-out b09: 43 of 50, 4 false allows (all warnings; tube width and rim diameter without a sourced limit): line 9 FAIL. b19, b20, b21 and b28 were added after the review; most of their products are outside the roles of this market. The missing share rose from 26.2 to 29.3 % with these four shops; the listed ports rose from 7 to 13 |
| electronics | 22 shops built (6,834 products), published 2027-01-02: 13 ports, 24.2% of 12,897 pairs missing | review round 3 (last, 2026-12-31): the 10 lines pass by the letter, 1 false fit and 1 false block found; fixed in f1df170, no review after the fix | held-out e01: 41 of 50, 0 false allows. feed_readiness is not published (two crawls have under 100 pages) Round 2027-01-02: 8 new shops (e17 e20 e21 e22 e24 e25 e26 e27), 14 before; 0 open AI questions; the new shops have no held-out set. |
| pets | 18 shops built (5,117 products), published 2026-12-31: 5 ports, 43.8% of 9,296 pairs missing | FAIL (review round 3, last, 2026-12-31): line 9 | held-out d04: 36 of 50, 4 false allows; d06: 41 of 50, 3 false allows (all warnings: a neck or chest far below the range has no sourced limit). 11.6 % of the girth ranges say neck or chest. Open findings: a second weight in the description of a carrier, Flexi leashes without a kg limit |
| chainsaw | 28 shops built (4,391 products), published 2027-01-02: 10 ports, 33.0% of 7,419 pairs missing | review round 2 (2026-12-31): pass, no false fit in about 170 fits read; its two false blocks and one wrong text are fixed; round 3 not run | held-out s01: 41 of 50, 0 false allows. s10 and s12 share 134 of 140 titles (probably one catalogue counted as two shops). Market accepted by Alex (2026-12-31), not in the reserve list. feed_readiness is not published (a crawl has under 100 pages) Round 2027-01-02: new shops s16-s22, s24, s25, s27, s28, s30, s32, s33; 0 open AI questions; the new shops have no held-out set. |
| photo | 15 shops built (6,026 products), published 2027-01-02: 9 ports, 17.4% of 5,377 pairs missing | review round 3 (last, 2026-12-31): FAIL, 1 false fit in 80 fits and 1 more in a targeted search (a load that belongs to one of two heads in the title, caps for binoculars, a mains adapter read as a charger), 0 false blocks in 60; fixed, the lead checked the named products, no review after the fix | held-out f05: 42 of 50, 3 false allows (all warnings: a filter larger than the lens thread, a light modifier with another mount). Market accepted by Alex (2026-12-31). A title with two model codes gives no load, also when both have the same one. A kit that names only one load can show the load of the legs. «X - Y» adapter titles without a stated order count as missing. feed_readiness is not published Round 2027-01-02: new shops f13 f14 f16 f17; 0 open AI questions; the new shops have no held-out set; f13 and f16 are weak (50 % and 58 % role known). |
| plumbing | 19 shops built (10,137 products), published 2027-01-02: 6 ports, 16.9% of 11,086 pairs missing | review round 3 (last, 2026-12-31): FAIL, 1 false fit in 80 fits (a PE-Xa pipe read as multilayer) and 5 elbows whose 90 degrees was read as 90 mm, 0 false blocks in 60, 0 wrong in 50 values; fixed, the lead checked all elbows «N-90» of the 12 shops, no review after the fix | held-out h02: 41 of 50, 2 false allows (warnings by design): line 9 FAIL. Drain sizes 80 and 200-630 have no quote of their own; the pipe_od quotes are only size lists. pump_thread is written on almost no page. A pipe called both «multistrat» and PE-Xa has no known kind. Market accepted by Alex (2026-12-31) Seven shops were added on 2027-01-02 (h15, h16, h18, h19, h22, h23, h25): uncovered = 0, no full review and no held-out set. |
| locks | 15 shops built (4,238 products), published 2026-12-31: 5 ports, 59.3% of 4,171 pairs missing | PASS on false fits (review round 2, 2026-12-31, 14 shops, before k16: 0 in 80 fits read; 1 product with two different hole distances on its page is a doubt) | held-out k04: 44 of 50, 3 false allows (warnings by design: half cylinder, warded key, WC plate): line 9 FAIL. The missing share rose from 53.6 to 60.0 % when the pack stopped reading a bare «Dimensiune» as a hole distance. Market accepted by Alex (2026-12-31) |
| lighting | 27 shops built (14,555 products), published 2027-01-02: 6 ports, 21.2% of 8,292 pairs missing | PASS (review round 2, 2026-12-31: 0 false fits in 80, 0 false blocks in 60, 0 wrong in 50 values read; about 10 of 50 missing values stand on the page and were not read) | held-out g04: 42 of 50, 2 false allows (warnings): line 9 FAIL. Doubt: one floor spot for a 75 mm ceiling hole. feed_readiness is not published (a crawl has under 100 pages). Market accepted by Alex (2026-12-31) Round 2027-01-02: new shops g24-g33, g35-g40, g42 without g34; 0 open AI questions; the new shops have no held-out set. |
| bearings | 22 shops built (9,002 products), published 2027-01-02: 10 ports, 17.1% of 14,530 pairs missing | review round 3 (last, 2026-12-31): 1 false fit in 80 (a special version code written with a space), 0 false blocks in 60, 0 wrong in 50 values, 0 false warnings in 40; fixed in 95cded2, no review after the fix | held-out r13: 37 of 50, 1 false allow (a warning: an o-ring 6 % too small, no sourced limit): line 9 FAIL by the flow gate; `measure.check` counts 36 and 0 for the same shop. The set was used to find fixes: weaker proof. «6905/61905» gives no number. feed_readiness is not published. Market accepted by Alex (2026-12-31) Eight shops were added on 2027-01-02 (r22, r23, r24, r27, r30, r31, r34, r35): uncovered = 0, no review and no held-out set. r27 is a part of the shop (321 rows; the shop answered HTTP 429 and was not read further). r34 has few products with a role. |

Decision (Alex, 2026-12-31): the eight markets added that night stay: electronics, pets, chainsaw, photo, plumbing, locks, lighting, bearings.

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

## Review aquarium (2026-12-11, round 1)
Review agent, measured at HEAD 0075485 (a `git archive` copy of HEAD with its own build cache, because other agents had uncommitted engine edits). Data folder: shops/q*, public/aquarium/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (false fits found; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 20 shop.json with pack `aquarium`; 13 with raw rows and a build (q01-q05, q07, q09, q12, q14, q15, q17, q19, q20). |
| 2 | PASS | 6,269 built (6,270 raw rows); 11 shops with 200+. Top shop 16.5% of built. |
| 3 | PASS | Publishable; 5 ports, shops_counted 10-13, products_should_have 158-1,552, 5 non-null medians. A HEAD rebuild gives the same file. rated_tank_l and rated_tank_max_l count the same 680 products twice in the headline. |
| 4 | PASS | market_gap, fit_funnel, value_sources, index (public_index) schema-valid; all three data files publishable and equal to a HEAD rebuild. |
| 5 | PASS | 10 rules: standard 1, physical 1, list 4, practice 4. Practice is capped to warn (engine.js `capBasis`); a list block needs the page quote. |
| 6 | PASS | 10/10 evidence_id and every evidence_ids entry in evidence/aquarium.json (16 quotes); evidence_url and evidence_quote equal the file. |
| 7 | PASS | `pytest -q tests` at HEAD: 1,149 passed, 2 skipped (187 s). test_aquarium_pack.py exists; test_no_shop_data and test_engine_is_generic pass. |
| 8 | PASS | 13 built shops have category_map, key_map, ai_reads in shops/<id>/ai/; every store ai_* folder has as many answers as jobs. |
| 9 | OPEN | `measure.check q01 --no-save`: no held-out set, products 1,033, role known 61.4%, port fill 38.7%, «OPEN», exit 3. No aquarium shop has a golden folder. |
| 10 | PASS | Scope 2,607 (699 no fit port + 1,908 checkable). Unknown-role share 58.4% (3,662 of 6,269). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 16 quotes, all fields; max 14 words; every listed rule exists; no unused quote. |
| block rule: 2 domains, 1 standard or maker | FAIL | co2_thread (maker + de.wikipedia), hose_size (2 makers), rated_volume_max (2 makers), water_type (2) pass. `rated_volume_upto` (list, blocks with the page quote) has 2 quotes from ONE maker domain. filter_part_model gives only unknown. |
| URLs live + quote on page | PASS | 5 GETs, quote found on all 5: EHEIM classic 250, EHEIM thermocontrol e 300, JBL e902, de.wikipedia Gasflasche (W 21,80 x 1/14, connection 6, CO2), Seachem FAQ. |
| decisions.md | PASS | 9 principles with source, rule ids, basis; 14 v1 rules kept / changed / refuted / dropped with reasons; round 2 table. |
| terms.md | FAIL | 70 rows; 56 rows still have «seen in» = unknown. Own count (title, categories, spec, description lines of the raw rows of the 13 built shops, diacritics folded): 66 of 70 rows in 2+ shops. Not in 2+: «mânere extensibile», «M10x1,25», «adaptor CO2», «valvă antiretur». |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 5, known_gaps 11, open_questions 7; rounds 0, pair_slots 0 rows (as in wheels). |
| tolerances | PASS | 1 tolerance (heater_power, source eheim_tc300_upto, a quote id; practice, warn only). None assumed. |

### Risks
- **False fits (most important).** A gear product (filter, pump, heater) with no rated volume read gets no `volume` part (the rules have `applies: not empty`), so the practice rule `water_type_gear` alone makes the verdict «Se potrivește». 149 fit verdicts on 33 products. Proven false: q02 «Boyu EF-05» (page: «până la 40 L» and «până la 60 L», a conflict, no value) fits the 112, 240 and 400 l buyers; q07 «Oase BioMaster2 250 Thermo» (page: «până la maximum 250 L» not read) fits the 400 l buyer; q02 a 10,000 l/h pond pump (role circulation_pump) fits the 25 l marine buyer. A missing main-slot value must give unknown, not a skip.
- Role errors in the 20-product sample: 2 of 20 wrong (terrarium UVB lamp = aquarium_light; professional dishwasher = circulation_pump). In the whole set: cat food = uv_sterilizer, cat pheromone diffuser = co2_diffuser, cat litter = aquarium_substrate, pet bowl = aquarium_cooler, washing-machine hose = aquarium_hose, a pump for an air cooler = circulation_pump (gets fits), a dosing pump = circulation_pump. 56 terrarium products have aquarium roles.
- Values: every page and ai_read quote (742) is in the crawled row text; no invented value in the sample. 101 page values carry no quote field (value in the shape only).
- Shop name or domain in git or public files: none (162 domains of all shops/*/shop.json vs every git ls-files file and public/aquarium; stem hit «acvarist» is a common word in a JS test).
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85% from one shop: none (top shop 24-32% of should-have, 39-55% of present values per port). One shop over 50% of products: no (16.5%).
- Thin data: co2_thread has 5 values in 3 shops; hose_mm 36 values.
- Robots: all 34 q/p crawl.json files record robots. No POST, no paid API call (AI reads are `claude-desktop-agent`).
- Note: other agents' uncommitted claude_read/map_attrs edits change the numbers (a rebuild with them: light_tank_cm missing 86.6% -> 91.1% median). The published files equal HEAD. This review built 23 cache entries for that tree in store/cache (key of the dirty tree).

### Fixes needed (most important first)
1. Stop the false fits: for gear roles, an empty rated_tank_l and rated_tank_max_l must give unknown in the main `volume` slot (or a practice-only fit must not make the verdict «fits»). Add a test with a page that writes two different maxima. Read «până la maximum 250 L».
2. Role rules: keep pet food, pet accessories, terrarium items, pond pumps, household machines and their hoses out of aquarium roles (q04 and q02 kinds). Recheck the 20-product sample after.
3. Fill «seen in» in terms.md from the builds (66 of 70 rows are in 2+ shops by this count; drop or mark the 4 others).
4. Give `rated_volume_upto` a second independent domain (for example a JBL or AQUAEL «up to» page), or make it warn.
5. Make one aquarium held-out set so line 9 can pass.

## Review 3dprint (2026-12-11, round 1)
Review agent, measured at HEAD 0075485 (same HEAD copy and cache as the aquarium review). Data folder: shops/p*, public/3dprint/. Verdict: **FAIL** (false fits and wrong values found; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 14 shop.json with pack `3dprint`; 10 with raw rows and a build (p01-p03, p07-p12, p14). |
| 2 | PASS | 6,130 built (6,186 raw rows); all 10 shops with 200+ (lowest 401). Top shop 20.3%. |
| 3 | PASS | Publishable; 6 ports, shops_counted 6-7, products_should_have 146-2,199, 5 non-null medians (resin_nm null). Equal to a HEAD rebuild. |
| 4 | PASS | All four files schema-valid; three data files publishable; equal to a HEAD rebuild. |
| 5 | PASS | 11 rules: standard 1, physical 1, list 5, practice 4. |
| 6 | PASS | 11/11 evidence_id and every evidence_ids entry in evidence/3dprint.json (19 quotes); url and quote equal the file. |
| 7 | PASS | Same run: 1,149 passed, 2 skipped. test_3dprint_pack.py exists; generic-engine and no-shop-data tests pass. |
| 8 | PASS | 10 built shops have the 3 AI files; no open ai_* job. |
| 9 | OPEN | `measure.check p08 --no-save`: no held-out set, products 1,244, role known 86.4%, port fill 48.3%, «OPEN», exit 3. |
| 10 | PASS | Scope 3,775 (1,336 no fit port + 2,439 checkable). Unknown-role share 38.4% (2,355 of 6,130). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 19 quotes, all fields; max 14 words; no unused quote. |
| block rule: 2 domains, 1 standard or maker | FAIL | filament_diameter (Prusa + UltiMaker), print_technology (Wikipedia + Prusa), nozzle_temperature (Prusa + UltiMaker), hardened_required (Prusa + Wikipedia) pass. `bed_temperature` and `min_nozzle_diameter` (list, block with the page quote) have 1 quote each, both from one maker domain. |
| URLs live + quote on page | PASS | 5 GETs, quote found on all 5: Prusa ABS, Prusa composites, UltiMaker S5, Wikipedia stereolithography, Creality K2 Plus nozzle kit. |
| decisions.md | PASS | 11 principles; 17 v1 rules kept / changed / dropped with reasons; round 2 table. |
| terms.md | FAIL | 62 rows, all «seen in» = unknown. Own count (same method): 61 of 62 in 2+ shops (only «MK10, MK7» in 1). «nu este abraziv» is 238 products in 1 shop and 2 in another: in effect a one-shop term. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 6, known_gaps 13, open_questions 9; rounds 0, pair_slots 0 rows. |
| tolerances | PASS | No tolerance field; the v1 assumed tolerances are dropped (decisions.md). |

### Risks
- **False fits (most important).**
  - A nozzle with a family fits every FDM buyer who gave no nozzle family: `nozzle_family` is skipped when the host value is empty, and `print_technology` alone says «Se potrivește». 192 fit verdicts on 64 nozzles. Worst case: «Duza ... Volcano 0.8mm – 1.75mm» and «Duza ... MK8, 0.5mm, filament 1.75mm» fit the 2,85 mm printer buyer: `filament_diameter` does not cover the print_nozzle role, and the nozzle's filament size is not read.
  - Wrong role print_resin, then «rășina este pentru imprimante cu rășină» fits the resin-printer buyer: solder rosin flux (p11), a two-part silicone resin for electronics (p14), a resin cleaner (p03), a resin filter (p01), two non-product pages «Marime Rasina», «Tipuri Rasina» (p10).
- **Wrong values (false blocks).** `min_nozzle_mm` = 1.75 on 343 filaments and 2.85 on 5 (p08 321, p09 19, p03 2, 1 inferred): the third pattern `^\s*(?:minim...)?(\d[.,]\d{1,2})\s*mm\s*$` has the «minim» word optional, so a bare «1.75 mm» line (the filament diameter) becomes the smallest nozzle. 5 of the 20 sampled products carry it. It gives about 690 blocks «duza ta are doar 0,4 mm». `bed_temp_c` holds print temperatures on 52 filaments (230-250, 215-230, 350-450 °C; the bare-range pattern has no bed word): false blocks for a 110 °C bed.
- Inferred values (rule `family`, 51 values): the quote is from a sibling product page, not this page (27 not found on the own page), but list blocks show it as «pagina scrie ...».
- «210 ± 10 °C» gives a single 210 (lower bound read as 210, the maker says 200): small, block side.
- Sample of 20: roles 19 of 20 right (1 wrong: the silicone resin above). Every page and ai_read quote (2,012) is in the crawled row text.
- Shop name or domain in git or public files: none (same check as aquarium). Port row under 3 / median under 5 / min or max: none. Pooled over 85% from one shop: none (top shop 32-44% of should-have; min_nozzle_mm 80% of present values from one shop, and those are the wrong 1.75 values). One shop over 50%: no (20.3%).
- One shop with 387 filaments has filament_dia_mm on none of them (all unknown).
- Robots recorded; no POST; no paid API call.
- Note: other agents' uncommitted edits change the numbers (print_temp_c median 62.3% -> 71.4%, headline 47.5% -> 50.6%). The published files equal HEAD.

### Fixes needed (most important first)
1. Stop the false fits: a rule in a main slot (`nozzle`) with an empty host value must give unknown, not a skip, when the product has the value; add print_nozzle (and its filament size) to `filament_diameter`, or give a nozzle unknown for the diameter. Test: a «1.75mm» nozzle and a 2,85 mm printer must not fit.
2. Role rules: print_resin only with a printing word (UV, 405 nm, LCD, MSLA, 3D, imprimantă); keep rosin, flux, silicone, epoxy, cleaners, filters and category pages out.
3. Fix the `min_nozzle_mm` bare pattern (the «minim» word or a min-nozzle key must be required) and the `bed_temp_c` bare range (only under a bed key); a test with a page that writes «Diametru 1.75 mm» and «230-250°C» alone. Rebuild and republish.
4. Give `bed_temperature` and `min_nozzle_diameter` a second independent domain, or make them warn.
5. Fill «seen in» in terms.md (61 of 62 rows are in 2+ shops by this count).
6. Show an inferred value's quote as from a sibling product, not as «pagina scrie»; make one 3dprint held-out set so line 9 can pass.

## Lead queue after review round 1 of aquarium and 3dprint (2026-12-11)
- Top priority, next free slot: one fix agent for the false fits in both markets (a fit verdict while a role's key check had no value; nozzle family skipped when the buyer gave none; filament_diameter not on print_nozzle; non-resin products as print_resin), the 3dprint false blocks (min_nozzle_mm read from a filament-diameter line; bed_temp_c holding print temperatures), wrong aquarium roles, single-domain block rules (second domain or warn), fill «seen in» in both terms.md.
- Then republish both and run review round 2.
- carbulbs published on the round-2 pack (12 shops): 4 ports, 36.0% of 3,167 pairs missing; 6,288 products, 1,415 in scope. Before its review: answer the l14 AI jobs (99) and recheck the false-fit pattern (a fit while a key check had no value).
- Open AI jobs after recrawl: l14 (99), i10 (145), p13 (61).
- coffee: 15 of 26 candidates passed the dry run (c02-c04, c06-c13, c15-c17, c19); bike: 12 of 24 (b01-b03, b05, b06, b08, b09, b12-b16). Full crawls running.
- Bug: feed_scan crashed with UnicodeEncodeError on a zero-width space (U+200B), probably in a header value: test first, then fix.

## Review irrigation (2026-12-11, round 1)
Review agent, measured at HEAD e8448ad (a `git archive` copy of HEAD with its own build cache, because other agents had uncommitted engine and pack edits). Data folder: shops/i*, public/irrigation/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (false fits found; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 23 shop.json with pack `irrigation`; 12 with raw rows and a build (i06, i08, i10-i12, i14, i16-i19, i22, i23). |
| 2 | PASS | 5,457 built (5,662 raw rows); 10 shops with 200+ (i14 132, i23 74 under). Top shop 16.9% of built. |
| 3 | PASS | Publishable; 9 ports, shops_counted 7-12, products_should_have 221-1,000; 7 non-null medians (suction_m, head_m null). A HEAD rebuild gives the same file (only the stamps differ). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index (public_index) schema-valid; the three data files publishable and equal to a HEAD rebuild. feed_readiness not publishable (crawls under 100 product pages). The published stamp says build_commit b8dfe83, but the content is round 2 (equal to e8448ad). |
| 5 | PASS | 12 rules: standard 4, physical 2, list 5, practice 1. pump_suction and pump_head block only with the page quote; pressure_max and pressure_range are capped at warn; pump_unread gives only unknown; emitter_flow (practice) warns. |
| 6 | PASS | 12/12 evidence_id and every evidence_ids entry in evidence/irrigation.json (27 quotes, none unused); evidence_url and evidence_quote equal the file. |
| 7 | PASS | `pytest -q tests` at HEAD: 1,220 passed, 2 skipped (173 s). test_irrigation_pack.py exists (23 tests); test_no_shop_data, test_engine_is_generic and the no-domain-words tests pass. |
| 8 | PASS | 12 built shops have category_map, key_map, ai_reads in shops/<id>/ai/. Every store job file has an answer for each key (i08 5 and i10 3 jobs: all answered); catmap, keymap and valuemap answered. |
| 9 | OPEN | `measure.check i06 --no-save`: build hit, no held-out set, products 521, role known 52.0%, port fill 30.8%, «OPEN», exit 3. No irrigation shop has a golden folder. |
| 10 | PASS | Scope 1,302 (47 no fit port + 1,255 checkable). Unknown-role share 76.1% (4,155 of 5,457). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 27 quotes, all fields; 3-13 words; every listed rule exists. |
| block rule: 2 domains, 1 standard or maker | PASS | pipe_diameter (ISO, Rain Bird, Gardena), thread_size (ISO, Gardena, Kärcher), thread_gender (ISO, Wikipedia, Gardena), thread_standard (ISO, Wikipedia), hose_size (Gardena, Kärcher), coil_voltage (Rain Bird, Gardena), pump_suction and pump_head (Kärcher, Metabo). The warn rules have 1 domain (Rain Bird). Weak: the ISO 4427 quote only says the standard covers PE pipes. |
| URLs live + quote on page | PASS | 6 GETs, all 200, 11 quotes found: ISO 7-1 committee page, Wikipedia BSP (3), Gardena 19 mm connector, Metabo P 3300 G (2), Rain Bird XFD sheet (2, PDF text in columns), Kärcher BP 6000 (3). |
| decisions.md | PASS | 12 principles with standard, rule ids, basis; 21 v1 rules kept / changed / dropped with reasons; N1-N4; round 2 table. |
| terms.md | PASS | 64 rows, 58 in 2+ shops (6 marked †). Own count of 14 rows (title, categories, spec, description of the raw rows, diacritics folded): 13 equal; «femelă / mascul» 5 shops (file 3). Shops write «colier de branșare», not «branșament» (not in the variants). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 8 (8 host_sources), known_gaps 11, open_questions 6; rounds 0, pair_slots 0 rows. |
| tolerances | PASS (minor) | No tolerance field. The 80% edge of emitter_flow (practice, warn only) has no source and no `assumed` mark. |

### Risks
- **False fits (most important).** 248 fit verdicts on 224 products, all read. Proven false (9 verdicts, 7 products, all from a wrong role that skips a key check):
  - i06 «Racord tub picurare16x1/2 fe» and «Racord tub picurare Ø16×3/4″ FE» have role drip_line (category «picurare»; the drip_line veto has no «racord»), so no thread rule runs: both fit the drip buyer whose tap is 3/4" FE (1/2" vs 3/4"; male on male). As drip_fitting they block.
  - i14 «Racord FE D32x1″», «D40x1″», «D50x1″» (PE compression adaptors) have role threaded_fitting (pe_fitting needs «compresiune» or «NN mm»; «D50x1» is not read as a pipe size): they fit the 25 mm PE pipe buyer. «Racord FI D32x3/4″» fits the 16 mm drip buyer and the hose buyer. As pe_fitting the pipe rule blocks.
  - i22 «Set rola 15m furtun ... 1/2 inch ... adaptor robinet 3/4-1/2 inch» fits the 3/4" hose buyer: hose_in reads the tap adaptor's 3/4 from the title.
  - Doubtful: i22 «Filtru plastic cot cu sita 32mmx1 tol» (filter role has no pipe rule) fits the 25 mm pipe buyer.
- **Fits on thread size with the product gender unread.** 25 thread fits for a buyer who gave a gender have no gender part; about 19 of them have no gender on the page (pumps, tap timers, sprinklers, filters). The gender is an optional slot by design, so the size alone says «Se potrivește». A female 1" pump port on the buyer's female 1" end would not join. Decide: main for these roles, or say it in the message.
- **Drippers.** 18 drippers; 2 fit verdicts, both for the 16 mm drip buyer (a 2 l/h PC dripper on pressure and flow; a 4 l/h dripper on flow alone, a practice rule). Neither is false. The hose buyer gets unknown (flow needs the emitter count), so pressure alone never made a dripper fit here.
- **Wrong value (false blocks).** The female pattern `(?:^|[\s\-/(])fi(?=...)` matches «Wi-Fi»: 34 controllers in 4 shops carry thread_gender female from the title. 59 blocks «două filete interioare» for the 25 mm PE buyer, and the thread rule now applies to them. Also: i16 sprinkler stand thread_in 2 from variants «2 1/2" X 2"»; i16 lay-flat hose hose_in 1/2 from «cu adaptor 1/2"».
- **Role errors.** Sample of 20 checkable products: 2 wrong (sprinkler stand = sprinkler; «Racord 32 x 1″ FI ... electrovalve» = irrigation_valve). In the whole set: 34 non-line products as drip_line (punch drill, stakes, gaskets, a pressure reducer, drippers, micro-tube); a 9 V battery = controller (fits the 9 V buyer); an AC condensate pump = garden_pump; a condensate drain hose = garden_hose; a ball valve = sprinkler; a disc filter = garden_pump. i16 gives 328 of 370 garden_pump products, mostly industrial pumps (centrifugal, in-line circulation, drainage).
- **Pooled count over 85% from one shop:** suction_m and head_m: 328 of 370 should-have products (88.6%) from i16. market_gap has no 85% share check (only fit_funnel and value_sources have one).
- Values: every value quote (480) is in the crawled row text (10 join two adjacent cells with « | »); 673 title or shape values have no quote field. The random sample of 30 products (240 verdicts) has no false fit; its blocks are right except the Wi-Fi ones.
- Hose buyer semantics: a sprinkler with a 1/2" thread is blocked against the tap's 3/4" FE, but a hose buyer joins a sprinkler to the hose, not to the tap. Check the host meaning.
- Shop name or domain in git or public files: none (219 domains of all shops/*/shop.json and 22 irrigation stems vs every git ls-files file and public/irrigation).
- Port row under 3 shops / median under 5 / min or max: none (suction_m, head_m: 4 shops with 5+ products, median null). One shop over 50% of products: no (16.9% built; i16 31.0% of role-known).
- Robots recorded in all 12 crawl.json; no POST in portmatch/; AI reads all `claude-desktop-agent` (1,264); no paid API call.

### Fixes needed (most important first)
1. Stop the false fits from role errors: add «racord», «inel», «garnitură», «valvă», «conexiune», «prelungitor», «duză», «reductor» (and the drill and stake items: «burghiu», «freză», «perforator», «tijă», «cârlig») to the drip_line veto; give «Racord FE/FI D32x1″» the pe_fitting role and read «D32x» as the pipe size. Tests: «Racord tub picurare16x1/2 fe» against the 3/4" FE tap must block; «Racord FE D50x1″» against a 25 mm pipe must block.
2. Fix the gender pattern so «Wi-Fi» is not FI (test with a controller title «Wi-Fi ready»).
3. hose_in: do not read a size that follows «adaptor robinet» (the tap thread) or «cu adaptor»; test with the hose set title.
4. Decide the gender-unread case for pumps, filters, tap timers and sprinklers (unknown in the thread slot, or state it in the fit message).
5. Keep industrial pumps (in-line circulation, centrifugal process pumps, AC condensate) and 9 V batteries out of irrigation roles, or state in the method text that the pump rows rest on one shop (88.6%).
6. Rebuild and republish; then make one irrigation held-out set so line 9 can pass. Minor: mark the emitter_flow 80% edge `assumed`; add «branșare» to the terms variants.

### Lead decisions on the irrigation review (2026-12-11)
- Fix 4: a thread check where the buyer gave a gender and the page names none gives unknown, never fit (0 false allows).
- The 85% risk is generic: market_gap must apply the same «no shop over 85% of a count» rule per port row as the pooled counts (drop the row or the shop's share), with a test.
- powertools: 15 of 26 candidates passed the dry run (t04-t06, t08-t15, t17, t19-t21); full crawl running. A redirect to the www host of the same shop is accepted (origin set to www).
- Bug: the --max-requests cap did not hold on one sitemap (150 cap, 729 requests): test first, then fix in portmatch/extract.

## Review carbulbs (2026-12-11, round 1)
Review agent, measured at HEAD 3604552 (includes 0fee087; a `git archive` copy of HEAD with its own store, build cache and public folder in scratch, because other agents had uncommitted irrigation and market edits). Data folder: shops/l*, public/carbulbs/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (false fits found; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS (weak) | 18 shop.json with pack `carbulbs`; 12 with raw rows and a build (l01-l04, l07, l09, l12-l14, l16-l18). But 3 of the 12 sell no car bulb: l09 and l13 are general car-parts shops (0 bulb roles), l14 is a home-lighting shop (230 V fixtures, 0 bulb roles); l07 and l12 have 8 bulbs each. 9 shops add to the port rows. |
| 2 | PASS (weak) | 6,288 built (6,289 raw rows); 11 shops with 200+ (l01 108). Top shop 23.6% of built. Only 1 shop has 200+ products with a bulb role (l02 268). |
| 3 | PASS | Publishable; 4 ports (bulb_category, power_w, canbus, voltage_v), shops_counted 9 each, products_should_have 533-712; 4 non-null medians. A HEAD rebuild gives the same 4 files (only the stamps differ; the stamp says build_commit 3177530). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index (public_index) schema-valid; the three data files publishable. feed_readiness not publishable (crawls under 100 product pages). |
| 5 | PASS | 12 rules: standard 6, practice 4, physical 1, list 1. Block rules: bulb_category, bulb_voltage (standard), xenon_ballast (physical). Practice is capped to warn; category_title_other, hid_kit_legal, led_road_approval, offroad_only, model_part give only warn or unknown. No tolerance (bulb_power has none). |
| 6 | PASS | 12/12 evidence_id and every evidence_ids entry in evidence/carbulbs.json (16 quotes, none unused); evidence_url and evidence_quote equal the file. |
| 7 | PASS | `pytest -q tests` at HEAD: 1,295 passed, 2 skipped (485 s). test_carbulbs_pack.py exists (35 tests); test_no_shop_data and the generic-engine tests pass. No test for an LED page with no CAN-bus word against a CAN-bus buyer. |
| 8 | PASS | 12 built shops have category_map, key_map, ai_reads in shops/<id>/ai/. Every store job file has an answer (l02 2, l04 1, l16 1, l17 1 jobs: all answered); catmap, keymap (and l03 valuemap) answered. l14: no job file left (9 reads). |
| 9 | OPEN | `measure.check l03 --no-save`: build hit, no held-out set, products 495, role known 39.6%, port fill 76.0%, «OPEN», exit 3. No carbulbs shop has a golden folder. |
| 10 | FAIL | Funnel scope 1,256 (544 no fit port + 712 checkable): passes on paper. But about 330 of the 516 car_part products are not light parts: phone holders («Suport auto/telefon», 60+), USB, HDMI, network, PC power and trailer cables («Cablu ...», 100+), engine and gearbox mounts, a towel holder, a TV mount, bike items. The title rule `^(?:adaptor|suport|soclu|mufa|conector|cablu...)` has no light word. Without them the scope is about 925. Unknown-role share 80.0% (5,032 of 6,288). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 16 quotes, all fields; 1-13 words; every listed rule exists. Weak: osram_pw24w quote is one table word («PWY24W»); osram_24v is about LED retrofits, not filament bulbs. |
| block rule: 2 domains, 1 standard or maker | PASS | ECE R37 / R99 text not read; every block rule still has 2 independent domains with a maker: bulb_category (hella.com, osram.com, wikipedia.org), bulb_voltage (hella.com, osram.com), xenon_ballast (hella.com, wikipedia.org). hid_kit_legal has 1 domain and only warns. |
| URLs live + quote on page | PASS | 8 GETs (all evidence URLs), all 200, all 16 quotes found on the page text: HELLA basic principles (4), Wikipedia bulb list (2), OSRAM FAQ (5), OSRAM PSX table, OSRAM glass wedge (URL now redirects to another path, quote still there), Wikipedia HID lamp, Wikipedia Headlamp, OSRAM UK Night Breaker LED. |
| decisions.md | PASS | 11 principles with standard, rule ids, basis, quotes; 7 v1 rows kept / changed / dropped with reasons; N1-N5; round 2 (R2-1 to R2-6); pre-review B-1 to B-9. B-9 («0 fits with no category») is true, but see the CAN-bus false fits below. |
| terms.md | PASS | 62 rows, 52 in 2+ shops (10 marked «fewer than 2»). Own recount of 15 terms from raw text (title, categories, spec, facts, variants; diacritics folded): every row the file puts at 2+ is at 2+ (kit xenon 7, off-road 10, soclu 10, 55W/bec 5, 100W/set 6, 12V DC 8, 9-16V 6, decodor 6, plafonieră 8, H10W 2). The file counts lower for value terms (it counts built values, not text). 4 rows marked under 2 are in 2 shops by text: H16, R5W, 60/55W, «fără CAN-bus» (4). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 8 (each with 2-3 host_sources), known_gaps 8, open_questions 7; rounds 0, pair_slots 0 rows. |
| tolerances | PASS | No tolerance field; the v1 assumed tolerances are dropped. |

### Risks
- **False fits (most important).** Read all 86 fit verdicts (86 products). 10 are false fits by the pack's own rule: an LED bulb with no CAN-bus word on the page fits the W5W and PY21W buyers whose car checks its bulbs (l01 3, l02 3, l03 2, l04 2). `led_canbus` writes «Nu știm: pagina nu scrie dacă becul LED e CAN-bus», but the slot `canbus` is not in main_slots, so engine.js marks the part optional and drops it: the verdict is «Se potrivește» with no CAN-bus word. decisions B6 and N3 say «unknown». Same pattern as the irrigation gender case (lead: unknown, never fit).
- Doubtful fits (colour, no rule): 6 W5W bulbs for the position-light buyer are amber, red, blue or multicolour («portocaliu», «Rosu», «Dual color (rosu si alb)», «Multicolor»); ECE W5W is white. LED W5W, P21/5W and PY21W bulbs fit with no road-approval warning (led_road_approval covers only headlamp and D categories; the OSRAM source is about headlamps).
- Power unread: 20 fit verdicts have no power on the product while the buyer gave one (practice, warn only; e.g. «H4 12V 60W / 55W» with power not read).
- The other 70 fits are right: category, voltage and power on the page match the buyer (H7, H4, H7 24 V, D2S, D3S, W5W, PY21W, P21/5W).
- **Wrong values (false blocks).** «Instalare posibilă în mașini cu instalație de 12V și 24V (camioane)» on an LED H7 (l07) is read as 12: false block for the 24 V truck H7 buyer. A W5W with title «12v» and spec «Volti: 12-24V» reads 12. Only 2 of 399 «12» values; 128 «both» and 11 «24» values checked: all have a range or 24 V on the page.
- 2 HID retrofit bulbs with their own ballasts («Becuri xenon H11 ... cu 2 balastri», «Bec xenon H7 35W - 55W») are xenon_bulb, so the halogen buyer gets «needs a xenon headlamp» (block) instead of the hid_kit warning. 2 xenon cables are hid_kit.
- Sample of 20 checkable products (random, seed 20261211): roles 19 of 20 right (1 doubtful: an Angel Eyes marker set for one car model as led_car_bulb). Every value in the sample is on the page (category, voltage, power, CAN-bus, off-road); 9 ai_read values carry a quote and the code check `quoted`. Pages that list several categories give «nu știm» (conflict), as decided (N4).
- Blocks: 3,291; reasons are category (2,900+), voltage 12 vs 24 (216), xenon in a halogen headlamp (59). None from a missing value.
- Shop name or domain in git or public files: none (219 domains of all shops/*/shop.json and 12 carbulbs name stems vs every git ls-files file and public/carbulbs).
- Port row under 3 shops / median under 5 / min or max: none (min/max only as method thresholds). Pooled count over 85% from one shop: none; top shop share per port row 34-38% of should-have, 33-37% of present values, 36-50% of missing. One shop over 50% of products: no (23.6% built, 37.2% of role-known).
- Thin market: most port rows rest on 4 shops (l02, l03, l16, l17 give 79% of bulb products).
- Robots recorded in all 18 crawl.json; no POST in portmatch/; AI reads all `claude-desktop-agent`; no paid API call.
- Status row before this review quoted 36.0% of 3,167 pairs; the published files (equal to HEAD) say 29.3% of 2,583.

### Fixes needed (most important first)
1. Stop the CAN-bus false fits: an LED bulb with no CAN-bus value for a buyer whose car checks its bulbs must give unknown, not fit (put `canbus` in main_slots for led_car_bulb, or apply the irrigation lead decision generically). Test: «Becuri LED T10 W5W 5 SMD 12V» against the W5W CAN-bus buyer gives unknown.
2. car_part role: require a light word (bec, LED, xenon, far, balast, H-/D-code, CAN-bus) next to «suport», «cablu», «adaptor», «mufă», «conector»; keep phone holders, USB/HDMI/network/PC cables, engine mounts and trailer cables out. Recount line 10 after (now about 925 real).
3. Read «12V și 24V» (and «12V / 24V» in prose) as both; when the title says 12 V and a spec says a 12-24 V range, take the range or unknown. Test with the two pages above.
4. Decide colour (an amber, red or blue W5W for a white position light) and LED approval for signal categories: a warn rule with a source, or state it in the method text.
5. HID retrofit bulbs with ballasts as hid_kit (warn), not xenon_bulb; xenon cables as car_part.
6. Say in the method text that 3 of 12 shops add no bulb; then make one carbulbs held-out set so line 9 can pass. Minor: mark H16, R5W, 60/55W and «fără CAN-bus» as seen in 2 shops.

### Lead decision after the carbulbs review (2026-12-11)
- Generic engine rule (0 false allows): when any rule writes an explicit «nu știm» part for a pair, the verdict can never be «Se potrivește»; at best it is unknown. Today a part in a slot that is not a main slot is dropped, so a pack's own unknown turns into a fit (carbulbs led_canbus: 10 false fits; irrigation thread gender: same pattern). A rule that should not hold back a fit must write no part, not an unknown. Next free work slot: an engine agent makes this change with a test, then re-measures every published market (fit counts before/after) and fixes any pack whose wanted fits drop.
- Then a carbulbs fix agent: review fixes 2-6.
- aquarium: 0 open AI jobs (754 page reads answered); republished: 5 ports, 71.8% of 3,105 pairs missing; 5,008 products, 2,463 in scope. Gap: 17 «both» water-type answers dropped (orders like «apă dulce şi ... marine», «apa dulce | apa sarata»). Review round 2 after the engine «unknown never fits» change.
- coffee: 13 shops built (c03, c04, c06-c12, c15-c17, c19); bike: 12 built. AI jobs agent running.
- 3dprint: 0 open AI jobs (1,838 page reads answered); republished: 6 ports, 50.5% of 10,644 pairs missing; 6,623 products, 3,874 in scope. Pack bug for the next 3dprint fix: the abrasive yes pattern matches inside «non-abraziv» (a false yes); add «non-abraziv»/«neabraziv» to no. Review round 2 after the engine «unknown never fits» change (5,567 fits over 6 buyers looks high: check).

## Review craft (2026-12-11, round 1)
Review agent, measured at HEAD 0088405 (a `git archive` copy of HEAD with its own store, build cache and public folder in scratch; the HEAD build keys of all 36 craft shops equal the existing cache entries, so the builds were copied, not rebuilt). Data folder: shops/<craft ids>, public/craft/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (deep research not done; no false fit found; line 9 PASS).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 43 shop.json with pack `craft`; 36 with raw rows and a build (7 have no raw rows). |
| 2 | PASS | 48,314 built (= raw rows); 33 shops with 200+ (3 under: 123, 157, 173). Top shop 26.2% of built; the same shop gives 50.7% of all fit verdicts. |
| 3 | PASS | Publishable; 6 ports, shops_counted 10-35, products_should_have 395-26,642; 4 non-null medians (rec_hook, rec_needle null: 2 shops with 5+ products). A HEAD rebuild gives the same rows; the published file differs only in a method note (it was written at 13:15Z with the uncommitted market/gap.py, but stamped 0088405). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index (public_index) schema-valid; the three data files publishable and equal to a HEAD rebuild. feed_readiness not publishable (crawls under 100 product pages). |
| 5 | PASS | 36 rules: physical 17, practice 19. Every block comes from a physical rule (thing thicker than the hole; page says «no through hole»); the assumed 0,1-0,5 mm margins only make a warn band. Practice is capped to warn. |
| 6 | FAIL | 0 of 36 rules have an `evidence_id`; evidence/craft.json is the v1 list (fields pack, rule number, from, to, url, quote: no id). 13 rules carry an evidence_url, all on placeholder hosts (`shop-k.example.test` ...). |
| 7 | FAIL (file) | `pytest -q tests` at HEAD: 1,300 passed, 2 skipped (166 s); test_no_shop_data and the generic-engine tests pass. `tests/packs/test_craft_pack.py` does not exist (craft is tested through the craft1-3 fixtures and test_craft_reads_17m / roles_23m / roles_24m, which are tied to single shops). |
| 8 | PASS | 36 built shops have category_map, key_map, ai_reads in shops/<id>/ai/; the 6 shops with ai_catmap / ai_keymap folders have an answer for each job; no other job folder. AI reads all `claude-desktop-agent`. |
| 9 | PASS | `measure.check --no-save` on 17m, 19m, 21m, 22m, 23m, 24m: build hit, every held-out set 0 false allows (holdout 35-55 correct of 40-60; holdout_final 49-55 of 53-59), exit 0. Lost cases include 2 false blocks (23m f41, 24m h24). |
| 10 | PASS | Scope 38,982 (8,805 no fit port + 30,177 checkable). Unknown-role share 19.3% (9,332 of 48,314). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | FAIL | 18 v1 entries; no `id`, `rules[]` or `read`; 16 of 18 URLs are placeholders (`shop-j/k/m/n/p.example.test`); 1 entry `not_found`. 11 of 18 quotes are 15+ words (up to 26). 5 entries are for sewing / knitting / embroidery rules the pack does not have. |
| block rule: 2 domains, 1 standard or maker | FAIL | No rule is linked to a quote. The 17 physical rules rest on 3 placeholder retailer pages. No standard or maker sheet. |
| URLs live + quote on page | FAIL (2 checkable) | Only 2 URLs are real (a sewing-machine maker manual, an embroidery-thread maker page): both 200, 5 quotes found, but they back no pack rule. One placeholder resolved by hand (a US bead retailer crimp chart): 200, quote found. The other placeholders cannot be checked. |
| decisions.md | FAIL | M1-M5 with rule ids and basis, but no standard name or number and no v1 rule table (kept / changed / refuted / dropped), although the pack came from v1 (evidence rule numbers 1-529, converted_craft.engine.json). M6 (jump ring) is listed as open with «nu știm», but rule `jump_ring_wire` now gives fits by the ring wire alone (51 fit verdicts). |
| terms.md | FAIL | 30 rows (3 port rows + 27 terms), no «seen in» column. Own count (title, categories, spec, facts; diacritics folded): 27 of 30 rows in 2+ shops. Under 40. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | rounds 3, hosts 9 (4 profile hosts with invented sources), pair_slots 5 rows, known_gaps 23, open_questions 1. |
| tolerances | PASS | 15 tolerances `assumed` (0,1-0,5 mm clearance, needle / hook 0,5 mm): each only widens a warn band; the block is the physical edge. |

### Risks
- False fits: none found. Read 40 random fit verdicts (seed 20261211) plus 4 per role for 16 roles: every hole, thickness, inner diameter and ring wire is on the page (spec «Orificii», title «gaură», description), and the cord or wire is thinner than the hole.
- **Wrong values.** 448 products whose hole is written «AxB mm» (oval or slot hole, «Orificii: 6x3mm», «10.5x4mm») read the LARGER side as hole_mm (440 of 448). A cord between the two sides would get a false fit; today's reference buyers (cords up to 2 mm) do not hit it. Read the smaller side, or unknown as for a flat cord (M3).
- Roles: sample of 20 checkable products: 18 right, 2 doubtful (flat-back half pearls «emisferă» as bead; they have no hole value, so no verdict). Also seen: «Fir transparent, gută, 0.2 mm» as elastic_cord (terms.md says gută is not elastic); no verdict changes.
- Values: 16,350 port values; every page and ai_read quote found in the crawled row text except 76 (68 page quotes that join the title and a sibling title of the same page, giving a hole range: conservative; 3 ai_read; 5 inferred from a sibling page).
- Shop name or domain in git or public files: none (219 domains of all shops/*/shop.json and their name stems vs every git ls-files file and public/craft; stem hits are common Romanian words).
- Port row under 3 shops / median under 5 / min or max: none (min/max only as method thresholds). Pooled count over 85% from one shop: none (top shop 21-50% per port). One shop over 50% of products: no (26.2%); one shop gives 50.7% of fit verdicts.
- Rules tuned to one shop: pack tests and roles named after single shops (17m, 23m, 24m); terms.md was «written from two shops».
- Robots recorded for all 36 shops (crawl.json or crawl notes); no POST in portmatch/; no paid API call.

### Fixes needed (most important first)
1. Port the deep research to the goal format: evidence/craft.json with id, real URL, quote under 15 words, rules[], read; an `evidence_id` on all 36 rules; every rule that can block with 2 independent domains, one a maker sheet or standard (for example a bead maker hole table and a beading-wire maker sheet).
2. Read an «AxB mm» hole as its smaller side (or unknown); test with «Orificii: 10.5x4mm» against a 5 mm cord (must not fit).
3. terms.md: 40+ terms with port, unit, variants and «seen in» (2+ shops).
4. decisions.md: standard names, a v1 rule table (kept / changed / refuted / dropped), and close M6 as the pack now works (`jump_ring_wire`).
5. Add tests/packs/test_craft_pack.py (synthetic pages, not tied to one shop).

## Review network (2026-12-11, round 1)
Review agent, measured at HEAD 0088405 (same HEAD copy; the 9 network shops had no cache entry for the HEAD key, so they were rebuilt in scratch, 56 s). Data folder: shops/n*, public/network/. Verdict: **FAIL** (false fits found; line 9 PASS).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 15 shop.json with pack `network`; 9 with raw rows and a build (n02, n04-n07, n11, n13, n16, n17). |
| 2 | PASS | 5,909 built (= raw rows); all 9 shops with 200+ (lowest 366). Top shop 18.3%. |
| 3 | PASS | Publishable; 14 ports, shops_counted 5-9, products_should_have 178-837; 12 non-null medians. Equal to a HEAD rebuild except the method note (same as craft). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index schema-valid; publishable. fit_funnel: HEAD gives 1,311 fits and 2,498 decided, the published file 1,310 and 2,497. feed_readiness.json in public/network is the old 2026-12-02 file on 4 shops (HEAD says not publishable); it was never removed. |
| 5 | PASS | 33 rules: physical 14, standard 8, practice 4, safety 3, list 3, identity 1. Practice warns; list blocks need the page quote. |
| 6 | PASS | 33/33 evidence_id in evidence/network.json (16 quotes); evidence_url and evidence_quote equal the file. |
| 7 | PASS | Same run: 1,300 passed, 2 skipped. test_network_pack.py exists; generic-engine and no-shop-data tests pass. |
| 8 | PASS | 9 built shops have the 3 AI files; n02, n04-n06 job folders (catmap, keymap, n04 valuemap) all answered. |
| 9 | PASS | `measure.check --no-save` on n02, n04, n05, n06: 0 false allows in every held-out set (holdout 56-59 of 53-60; holdout_final 37-48 of 39-50), exit 0. Lost cases include 4 false blocks (n02 g007, n05 g028, n06 h037, g027). |
| 10 | PASS (weak) | Scope 4,753 (3,596 no fit port + 1,157 checkable). But the «no fit port» part is mostly not this market: cameras 551, alarm 315, access points 200, access control 192, gate automation 167, fire alarm 112, solar 79 ... Rack, cabling and rack-power roles: about 1,160 checkable plus about 530 tools, fibre and connector parts: still over 1,000. Unknown-role share 19.6% (1,156 of 5,909). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | FAIL | 16 quotes with id, url, quote, rules, read. 7 quotes are 15+ words (15, 15, 16, 16, 18, 18, 18). 7 URLs are placeholders (`shop-a.example.test` x3, `shop-26/27/28.example.test`, `n04.example.test` x2), so 12 rules point to a URL nobody can open. |
| block rule: 2 domains, 1 standard or maker | FAIL | Every rule cites ONE quote. 23 rules can block; their only sources are en.wikipedia.org (14 rules), a placeholder vendor blog (4: conductor, conductor_cable, od_plug, od_cable) or a shop page (rack_load, pdu_count, rack_floor_for_wall, dev_rack_depth_list). No IEC, EIA or TIA text and no maker sheet. |
| URLs live + quote on page | PASS (live ones) | 6 GETs (all Wikipedia evidence URLs), all 200, 8 quotes found: 19-inch rack (3), Category 6 cable, American wire gauge, IEC 60320, Schuko, Low smoke zero halogen. The 7 placeholder URLs cannot be checked. |
| decisions.md | PASS (weak) | P1-P13 with standard names (EIA-310, IEC 60297, TIA-568, IEC 60320, CEE 7), rule ids and basis; N1-N5 open. No v1 pack existed for network, so no v1 table is due. |
| terms.md | FAIL | 33 rows (9 port rows + 24 terms), no «seen in» column. Own count (same method as craft, rough): 23 of 33 rows in 2+ shops. Under 40. |
| rounds, hosts, pair_slots, known_gaps, open_questions | FAIL | hosts 15, pair_slots 7 rows, open_questions 2; rounds 0; `pack/known_gaps.json` does not exist. |
| tolerances | PASS | dev_depth and rack_depth: a 100 mm margin `assumed`, warn only (block only when the device is as deep as the rack). Others `standard`, `physical`, `page`. |

### Risks
- **False fits (most important).** Read 40 random fit verdicts (seed 20261211): 1 false, 1 doubtful, 38 right (racks, shelves, patch cords, PDUs: values on the page match the buyer).
  - A rack device with no depth read fits a buyer who gave his rack depth: `dev_depth` applies only when the product has a depth and there is no unknown twin (racks have `rack_depth_unknown`, units have `dev_u_unknown`). 143 fit verdicts for the 800 mm and 450 mm rack buyers have no depth part (rack_device 12, switch 10, shelf 19, PDU 28, patch panel 26, accessory 34, cable manager 14). Proven false: 4 KVM consoles (n04) whose page says «Dimensiuni: 640.2 x 483 x 44 mm (adâncime x lățime x înălțime)» (585-689 mm) fit the «Rack de perete 19″ 9U, adâncime 450 mm» buyer. The depth is on the page and not read.
  - Same pattern on `cable_od` (a main slot): 82 cable and patch-cord fits for the «mufe ... cablu până la Ø 7 mm» buyer and 2 plug fits for the Ø 6 mm buyer have no diameter on the product. Doubtful: a Cat6A F/FTP 23 AWG LSZH bulk cable fits the Ø 7 mm plug buyer (such cables are often over 7 mm).
- Roles: sample of 20 checkable products: 19 right, 1 wrong (a DIN-rail holder for keystones as keystone). Also seen: a 0,5 m Cat6A patch cable as network_cable.
- Values: 3,015 port values; every page and ai_read quote is in the crawled row text or crawl page facts (15 page quotes differ only by diacritics); 3 values inferred from a sibling page (rack load 60 kg, rack depth).
- Shop name or domain in git or public files: none (same check as craft). terms.md names the brand behind placeholder shop-a, which makes that placeholder easy to undo.
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85% from one shop: none (top shop 30-66% per port). One shop over 50% of products: no (18.3%).
- Rules from one shop: rack_floor_for_wall and dev_rack_depth_list rest on one n04 page; rack_load and pdu_count on one shop-a page (page-quote rules, so acceptable as list or safety with the product's own quote, but not 2 domains).
- Robots recorded for all 9 shops; no POST; no paid API call.

### Fixes needed (most important first)
1. Stop the false fits: a device role (at least rack_device, switch) with no depth for a buyer who gave a rack depth must give unknown (a `dev_depth_unknown` twin, as for racks); read «Dimensiuni: A x B x C mm (adâncime x lățime x înălțime)» as the device depth. Test: the KVM console page against the 450 mm rack must block. Same for `cable_od` (cable or plug with no diameter, buyer gave one: unknown).
2. Give every rule that can block a second independent source, one a standard text or a maker sheet (IEC 60297 / EIA-310, TIA-568 / ISO 11801, IEC 60320, a plug maker sheet); replace the 7 placeholder URLs with real ones; cut the 7 long quotes under 15 words.
3. terms.md: 40+ terms with «seen in» (2+ shops).
4. Add pack/known_gaps.json (not empty).
5. Remove or regenerate the stale public/network/feed_readiness.json; in the funnel or method text, say that most «no fit port» products are security and active-network gear outside the market.
- bike: 0 open AI jobs; published: 5 ports (shops 12, should-have 114-533, 5 medians), 32.3% of 1,096 pairs missing; 5,590 products, 1,083 in scope. Round 2 list: see the AI agent's pack gaps (wrong roles for tools, pedals, moto/scooter/pram tyres; missed cassette/freewheel/chain/brand-first titles; valve codes S42/S60/A34/AV13F; 650x18/25C; SQ; 35 mm clamp; 1" steerer; BSD 501/609/456/585; tyre_width key).
- coffee: 0 open AI jobs; published but line 3 FAILS: only 2 port rows (pf_mm 129 products, no median; capsule_system 1,107). Round 2: roles and ports that reach water_filter, burr_mm, v60/aeropress, induction; tamper size from the URL slug is not allowed (not page text) unless the title says it; moka coffee is not a moka pot; maybe more niche shops (espresso parts, filters).
- powertools: 0 open AI jobs; published: 6 ports (13-15 shops, 159-514 products, 6 medians), 71.6% of 1,850 pairs missing; 6,954 products, 1,312 in scope. Round 2 running (lead decisions: Bosch Pro blue model codes «G?? 18V-…» count as Bosch Professional 18V only with a maker source for the naming rule; speeds with a dot thousands separator are read only when followed by a speed unit; possible t14 parse bug: a page carrying another product's title).

### Lead notes after the engine change (2026-12-11, 31b9815)
- Engine: an explicit «nu știm» part now holds back a fit. Fits over the reference buyers: craft, aquarium, wheels unchanged; network -1; carbulbs 86 → 76 (the 10 review cases); irrigation 206 → 186; 3dprint 5,591 → 4,382 (buyers carry no hotend/bed maximum, so temperature checks are unknown). Lead decision: keep the 3dprint unknowns (honest); adding hotend/bed maxima to the 3dprint reference buyers needs two sources each and is optional.
- Carbulbs fix 6 (method line «3 of 12 shops add no bulb»): generic note to add in portmatch/market/common.py later (shops with 0 products in scope are listed as a count in method.notes).

## Review irrigation (2026-12-11, round 2)
Review agent, measured at HEAD e511099 (fixes in 31b9815) in a `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit network, coffee, powertools and roles.json). Data folder: shops/i*, public/irrigation/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **PASS with line 9 OPEN**.

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 23 shop.json with pack `irrigation`; 12 with raw rows and a build (i06, i08, i10-i12, i14, i16-i19, i22, i23). Weak: i17 adds 6 and i19 2 products in scope. |
| 2 | PASS | 5,457 built; 10 shops with 200+ (i14 132, i23 74 under). Top shop 16.9% of built. |
| 3 | PASS | Publishable; 7 ports (thread_std, max_bar, thread_gender, work_bar, thread_in, pipe_od_mm, valve_v), shops_counted 6-12, products_should_have 177-874; 6 non-null medians (valve_v null). The pump rows (suction_m, head_m) are gone: one shop gave over 85%. |
| 4 | PASS | market_gap, fit_funnel, value_sources and index pass their schemas. The published files equal a HEAD rebuild (content equal; only stamps differ). feed_readiness not publishable (crawls under 100 product pages). |
| 5 | PASS | 12 rules: standard 4, physical 2, list 5, practice 1. The list rules block only with a page quote; emitter_flow (practice) warns, its 80% edge is now `edge_source: assumed`. |
| 6 | PASS | 12/12 evidence_id and every evidence id in evidence/irrigation.json (27 quotes, none unused). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,341 passed, 1 skipped (113 s). test_irrigation_pack.py has tests for every round-1 case («Racord tub picurare16x1/2 fe», «Racord FE D50x1″», «Wi-Fi ready», the hose set, gender unread). test_no_shop_data, the generic-engine test and test_gap (85% row rule) pass. |
| 8 | PASS | 12 built shops have category_map, key_map, ai_reads in shops/<id>/ai/. Every store job file has an answer (catmap, keymap, i12 valuemap); no open jobs_*.jsonl. |
| 9 | OPEN | `measure.check i06 --no-save`: build hit, no held-out set, products 521, role known 43.8%, port fill 33.7%, «OPEN», exit 3. No irrigation shop has a golden folder. |
| 10 | PASS (weak) | Funnel scope 1,130 (51 no fit port + 1,079 checkable). Not irrigation: about 67 drainage and sewage pumps, 12 pond and aquarium pumps, about 32 normalised process pumps (all garden_pump): real scope about 1,020. Unknown-role share 79.3% (4,327 of 5,457). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields, quotes, domains | PASS | Unchanged since round 1 (27 quotes, 3-13 words; URLs live then). Every block rule has 2+ domains with ISO or a maker. |
| decisions.md | PASS | New table «Review round 1: fixes» lists each case before / now, and the generic 85% row rule. |
| terms.md | PASS | «colier de branșament» now has the variant «branșare» (round-1 minor fix). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 8 (8 host_sources), known_gaps 11, open_questions 7; rounds 0, pair_slots 0 rows. |
| tolerances | PASS | The emitter_flow edge is marked `assumed` and only warns. |

### Risks
- **False fits: none.** Read all 186 fit verdicts (8 buyers): 9 V buyer 37, 24 V AC buyer 34, drip buyer 62, 1/2" hose buyer 28, 3/4" hose buyer 12, PE 25 mm buyer 11, well buyer 2, NPT buyer 0. Each key value is on the page (title, spec, description or an AI read with a quote found in the row text). No thread fit lacks the product gender when the buyer gave one (0 of 186).
- Doubtful fits (no rule is broken; listed for the lead):
  - 10 pop-up rotors and spray sprinklers (3/4" FI) and 1 pressure regulator fit the drip buyer and the 1/2" hose buyer through the tap thread (3/4" FE). A buyer joins a rotor to a buried pipe, not to the tap; the host meaning (round 1) is still open. Some of these makers also sell NPT inlets; the thread standard is unread, and the drip and hose buyers give none.
  - A tap adaptor («Adaptor robinet ... 3/4" FI») and a hose adaptor («13/16X3/4" cu FI») fit the drip buyer on the tap end only; the other end is a hose click or barb, not the 16 mm tube.
  - 3 drip products fit the 25 mm PE pipe buyer (drip tape ⌀25, a blind drip tube ⌀25, a drip tape valve 25x25): the pipe rule compares the diameter only.
- Role errors (no false fit from them now): garden_pump is 328 products, 300 from one shop; drainage, sewage («ape murdare», «drenaj»), pond and normalised process pumps (EN 733 types, titles with no «normalizat») stay garden_pump. An elbow «Cot 25 x 1″ FI ... pentru electrovalve» and a manifold «Distribuitor pentru 4 electrovane» are irrigation_valve. Sample of 20 checkable products (seed 20261211): roles 19 of 20 right (the manifold doubtful); every value is on the page.
- Blocks: 1,215; reasons are thread size (about 660), pipe size (262), valve voltage (120), thread gender (about 95), hose size (45), pump suction or head (19), thread standard (6). The 35 blocks «24 V with no AC/DC» are only against the 9 V buyer (right). No block from a missing value; 0 «Wi-Fi» FI reads.
- Shop name or domain in git or public files: none (232 domains of all shops/*/shop.json and the 41 irrigation and carbulbs stems vs every file of HEAD and public/irrigation).
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85% from one shop: none (market_gap now applies the rule). One shop over 50% of products: no (16.9% built; 31.0% of the products in scope).
- Robots recorded in all 12 crawls; no POST in portmatch/; no paid API call.

### Round-1 fixes re-checked
1. Role errors that skipped a key check: done. «Racord tub picurare16x1/2 fe» and «Ø16×3/4″ FE» are drip_fitting and block the drip buyer; «Racord FE D32x1″», «D40x1″», «D50x1″», «FI D32x3/4″» are pe_fitting with the pipe read and block the 25 mm buyer; drip_line holds only tubes and tapes (67).
2. «Wi-Fi» as FI: done (0 controllers with a gender).
3. hose_in after «adaptor robinet»: done (the hose set reads 1/2, fits only the 1/2" buyer).
4. Gender unread: done (unknown, lead decision).
5. Industrial pumps and 9 V batteries: partly. In-line circulation, condensate pumps and the battery are out; drainage, sewage, pond and normalised process pumps stay in (see risks). The pump rows left market_gap by the 85% rule.
6. Republish: done (equal to HEAD). Held-out set: not made. Minor: emitter_flow `assumed` and «branșare»: done.

### Fixes needed (most important first)
1. Decide the host meaning of the drip and hose buyers' tap thread: should a pop-up rotor, a pressure regulator or a tap adaptor fit on the tap thread alone? If not, limit the tap check to the roles that join a tap (tap_connector, tap timer, hose set) or give unknown.
2. Keep drainage and sewage pumps, pond and aquarium pumps and EN 733 process pumps out of garden_pump (or state in the method text that the pump role rests on one shop), then recount line 10.
3. Make one irrigation held-out set so line 9 can pass.
4. Minor: «Cot ... pentru electrovalve» and «Distribuitor pentru N electrovane» out of irrigation_valve.

## Review carbulbs (2026-12-11, round 2)
Review agent, measured at HEAD e511099 (fixes in 31b9815) in the same `git archive` copy of HEAD with its own store, cache, build and publish folders. Data folder: shops/l*, public/carbulbs/. Verdict: **PASS with line 9 OPEN** (line 10 passes by 1 to 3 products).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS (weak) | 18 shop.json with pack `carbulbs`; 12 with raw rows and a build. 3 of the 12 add no product in scope (l09, l13, l14); l12 adds 9. 9 shops add to the port rows. |
| 2 | PASS (weak) | 6,288 built; 11 shops with 200+ (l01 108). Top shop 23.6% of built. Only 1 shop has 200+ products in scope (l02 484). |
| 3 | PASS | Publishable; 4 ports (bulb_category, power_w, canbus, voltage_v), shops_counted 9 each, products_should_have 543-720; 4 non-null medians. |
| 4 | PASS | market_gap, fit_funnel, value_sources and index pass their schemas. The published files equal a HEAD rebuild (content equal; only stamps differ). feed_readiness not publishable. |
| 5 | PASS | 14 rules: standard 8, practice 4, physical 1, list 1. Block rules: bulb_category, bulb_voltage (standard), xenon_ballast (physical). The new signal_colour and led_signal_approval only warn; category_title_other and led_canbus give only unknown. |
| 6 | PASS | 14/14 evidence_id and every evidence id in evidence/carbulbs.json (18 quotes, none unused). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,341 passed, 1 skipped. test_carbulbs_pack.py has the CAN-bus case («Becuri LED T10 W5W 5 SMD 12V» = unknown), the voltage and role fixes; test_rule_kinds tests the engine change. |
| 8 | PASS | 12 built shops have category_map, key_map, ai_reads. l04 had 3 new page-read jobs (18:52): all 3 answered and in shops/l04/ai/ai_reads.json. No open job. |
| 9 | OPEN | `measure.check l03 --no-save`: build hit, no held-out set, products 495, role known 35.2%, port fill 75.1%, «OPEN», exit 3. No carbulbs shop has a golden folder. |
| 10 | PASS (weak) | Funnel scope 1,003 (283 no fit port + 720 checkable). I read all 283 no-fit-port titles (car_part 250, hid_kit 18, canbus_decoder 15) and scanned the 720 bulbs: all are vehicle light parts except a phone holder («Suport auto ... „H3 Shiny” pentru bord», the «H3» is read as a bulb code) and maybe one trailer plug. Real scope about 1,001. Unknown-role share 84.0% (5,285 of 6,288). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 18 quotes, 1-13 words, all fields; every listed rule exists. |
| block rule: 2 domains, 1 standard or maker | PASS | Unchanged: bulb_category, bulb_voltage, xenon_ballast each have 2+ domains with a maker. The two new warn rules have 1 domain each (allowed for warn). |
| URLs live + quote on page | PASS | The 2 new quotes checked today: Wikipedia «Automotive lighting» (front position lights white) and the OSRAM FAQ (LEDriving: no ECE approval): both found. The other 16 were checked in round 1. |
| decisions.md | PASS | New table F-1 to F-6 (one row per round-1 fix, with why). |
| terms.md | PASS | H16, R5W, 60/55W and «fără CAN-bus» now say 2 shops (round-1 minor fix). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 8, known_gaps 8, open_questions 7; rounds 0, pair_slots 0 rows. |
| tolerances | PASS | No tolerance field. |

### Risks
- **False fits: none.** Read all 43 fit verdicts (was 86): H7 12 V 15, H4 12 V 8, H7 24 V 1, D2S 9, D3S 6, W5W CAN-bus 3 (halogen), PY21W CAN-bus 1 (halogen), P21/5W 0. Category, voltage and power are on the page (title, spec or description) for each; I checked the description values of 7 by hand. Before/after on the largest shop: the lost fits are LED signal bulbs that now warn (no ECE approval) or are unknown (no CAN-bus word), as decided.
- Doubtful fit: a halogen «W5 W/T10, B12.3D, 12 V, 2 W» fits the W5W buyer (a W5W is 5 W; this may be another bulb).
- LED bulbs against the two CAN-bus buyers: 0 fits (923 block, 667 unknown, 39 warn).
- Values: the voltage fix holds: of 397 products read 12 V, only 1 page names 24 V, and it says «nu este potrivit pentru 24V». The two round-1 pages read `both`. Sample of 20 checkable products (seed 20261211): roles 20 of 20 right; every value is on the page. Gaps (unknown, not wrong): 254 of 720 bulbs have no category, mostly because the description carries related-product text with other codes (a conflict, N4); some «HIR2» titles too.
- Blocks: 3,285; reasons are category (about 3,000), voltage 12 vs 24 (219), xenon in a halogen headlamp (51). None from a missing value.
- Shop name or domain in git or public files: none (same scan as irrigation). Some product titles carry a shop or brand name: they stay in the data folder.
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85%: none. One shop over 50% of products: no, but close: 23.6% of built, **48.3% of the products in scope** (l02); the method text does not say it.
- Thin market: 9 shops add, one gives about half.
- Robots recorded in all 12 crawls; no POST in portmatch/; no paid API call.

### Round-1 fixes re-checked
1. CAN-bus false fits: done (engine change; 0 LED fits for the CAN-bus buyers; test).
2. car_part: done. 516 → 250, all light parts except one phone holder (the «H3» bulb code in its title).
3. «12V și 24V» and title 12 + spec 12-24 V: done (`both`; test).
4. Colour and LED signal approval: done (two warn rules with a source).
5. HID retrofit bulbs as hid_kit, xenon cables as car_part: done («... cu 2 balastri» and «Bec xenon H7 35W - 55W» are hid_kit).
6. Method line «3 of 12 shops add no bulb»: not done (lead: a generic note in portmatch/market/common.py later). Held-out set: not made.

### Fixes needed (most important first)
1. Make one carbulbs held-out set so line 9 can pass.
2. Write the method line for shops that add no product in scope, and say that one shop gives about half the products in scope.
3. Line 10 has no margin (about 1,001): one more shop with car bulbs, or more bulbs from the current shops, before any role is tightened.
4. Minor: keep «Suport auto ... pentru bord» (phone holders) out of car_part even with an H-code; read the title category when the description conflict comes from related-product text, if a rule can tell them apart.

## Review network (2026-12-11, round 2)
Review agent, measured at HEAD 756bdc2 (fixes in cb85838 and 31b9815) in a `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit coffee, powertools, craft, 3dprint, aquarium and roles.json). Data folder: shops/n*, public/network/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (the round 1 false fits are gone, but the same «missing value = fits» pattern stays on two other main slots; line 9 PASS).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 15 shop.json with pack `network`; 9 with raw rows and a build (n02, n04-n07, n11, n13, n16, n17). |
| 2 | PASS | 5,909 built (= raw rows); all 9 shops 200+ (lowest 366). Top shop 18.3% of built, 31.0% of checkable (n02). |
| 3 | PASS | Publishable; 15 ports, shops_counted 5-9, products_should_have 178-837 (all 15 have 5+ shops and 100+ products); 13 non-null medians. The published files equal a HEAD rebuild (content equal; only stamps differ). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index pass their schemas. The stale feed_readiness.json is gone; HEAD says not publishable (crawls under 100 product pages). Funnel: 1,123 fits, 244 warn, 931 block over 15 buyers. |
| 5 | PASS | 36 rules: physical 17, standard 8, practice 4, safety 3, list 3, identity 1. Practice rules warn; list rules block only with the page quote; cat_system and shield (standard) only warn. |
| 6 | PASS | 36/36 rules have evidence ids, all in evidence/network.json (38 quotes, none unused; each quote lists its rules). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,348 passed, 2 skipped (178 s). test_network_pack.py has the KVM case (640 mm in the 450 mm rack blocks, in 800 mm fits) and the «adâncime x lățime x înălțime» reading. |
| 8 | PASS | 9 built shops have category_map, key_map, ai_reads. Store job files: n02 323, n04 203, n05 195, n06 92 jobs, every key answered and in ai_reads; n07-n17 no jobs. The HEAD build made no new job. |
| 9 | PASS | `measure.check --no-save`: n02 holdout 57/60, holdout_final 48/50; n05 holdout 51/60, holdout_final 41/43; 0 false allows in each, exit 0. Lost: n02 g007 and n05 g028 false blocks, the rest «wrong». |
| 10 | PASS | Funnel scope 4,753 (3,596 no fit port + 1,157 checkable). Checkable roles: rack 357, switch 246, patch_cord 151, rack_accessory 83, network_cable 55, rj45_plug 45, rack_shelf 42, pdu 36, patch_panel 35, others 107. Not in the market inside checkable: about 15 (n13 furniture, table legs and hubcaps, n07 smart thermostats and a lock as rack_accessory; an alarm-panel cabinet as rack; an earth conductor as network_cable). Real checkable about 1,140, plus network tools, fibre parts and cable fixing in «no fit port»: over 1,000 even without the 246 switches. Unknown-role share 19.6% (1,156 of 5,909). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 38 quotes with id, url, quote, rules, read, kind; 0 quotes of 15+ words; 0 placeholder URLs. |
| block rule: 2 domains, 1 standard or maker | PASS | Every rule that can block has 2-4 domains with a maker sheet (Vertiv, Tripp Lite, Rittal, Leviton, Platinum Tools, Interpower, Fluke) or a standard page (IEC webstore, ASTM). cat_system and shield have 1 domain (Belden) and only warn. |
| URLs live + quote on page | PASS | 17 quotes found today: Leviton PDF (3: solid and stranded, insulated OD 0.037-0.042″, max cable OD 6.985 mm), Leviton Cat6A page, Platinum Tools (2), Tripp Lite SRW12US PDF (4), Interpower, Fluke, Rittal strip, Rittal load, IEC 60754 page, Wikipedia IEC 60320. Vertiv (5 quotes), Belden (2) and ASTM answer 403 to a plain GET (bot block, not passed): not checkable today; each rule on them keeps a second domain that was checked, except the warn rules cat_system and shield. |
| decisions.md | PASS | New table: every round-1 rule kept / changed with why; P1-P13 with standard names. |
| terms.md | PASS | 55 terms with port, unit, variants and «seen in» (shops: products); every row 2+ shops. Some rows are general words (kg, lățime, porturi). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 15, pair_slots 7 rows, known_gaps 8, open_questions 5; rounds 0. |
| tolerances | PASS | The 100 mm depth margin is `assumed` and only warns; a device as deep as the rack blocks (physical). |

### Risks
- **False fits.** Read all 1,123 fit verdicts, grouped by buyer and role (13 buyers have fits; the 10″ rack and the C20 cord buyers have none). Racks for the two device buyers (187 and 59): every rack has depth 100+ mm over the device, enough units and load, all from the title or spec; floor-only for the floor buyer. Rack buyers (30, 13): each device or shelf has a depth or a page list of rack depths. LSZH buyer (106): all 36 cables and patch cords have LSZH on the page. Power cords (3): C13-C14 on the page. Found:
  - **False (1):** «Patchcord S/FTP CAT 6A» (n05) fits the «cerută Cat6A» buyer with NO category: the page says «Tip cablare: CAT6A» but also «Categorie: CAT 6» and «Patchcord Cat. 6», so the category is a conflict (unknown, right), yet cat_required applies only when the product has a category and has no unknown twin. The buyer demands Cat6A (a block rule): a missing category must give «Nu știm». Same product fits the other 4 cable buyers (warn rules there; acceptable).
  - **Doubtful (2), same pattern:** two RJ45 plugs (n07, «Conector RJ45 Cat5e / Cat6 UTP ... camere IP») fit the «Cat5e UTP litat 26 AWG» buyer with no AWG on the page; awg_range (physical, block) applies only when the product has an AWG. Cat6 plugs are often made for 23-24 AWG. A keystone (n02, «Keystone Jack Cat6A, Toolless») fits 4 AWG buyers with no AWG read; its page says «fire de 23 până la 26 AWG» (right by luck; a missed read).
  - **Doubtful (1):** «Patchcord UniFi CAT 6 10 cm» fits the plug buyer («caut cablu», 23-24 AWG) with no AWG and a 3 mm jacket: at worst a warn (thinner wire), and a 10 cm cord with plugs is not cable to crimp.
  - Meaning, no rule broken: the two PDU buyers get 87 and 84 fits, but only 4 and 12 are PDUs; the rest (KVM consoles, switches, shelves, blank panels, patch panels) fit by width and units. A shelf «gabarit 450 mm» (list 450, 600) fits the 450 mm device buyer through the 600 mm entry.
- Values: 199 AI reads with a value; every quote is in the crawled row or the crawl page facts (4 only in page_facts descriptions). Spot check of 20 (seed 20261211; 10 risky: «Tava Rack 1U 300/350/500/550/700 mm» as the tray depth, «AWG 27/7» as 27): 19 right. 1 wrong: «Cablu FTP CAT 5E 24 AWG + 2x0.75mm» read conductor `litat` from the POWER pair line «Cablul de alimentare: CUPRU MASIV LITAT 2 X 0.75»; the data conductor is «cupru masiv 0.52 mm» (solid). No false fit from it (the plug buyer takes both), but a solid-only plug buyer would get a false block.
- Shop name or domain in git or public files: none (232 domains and stems of all shops/*/shop.json vs every HEAD file and public/network). The brand named in round 1 is gone from terms.md; no house brand in knowledge/network.
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85% from one shop: none (top shop at most about 62% of a row). One shop over 50% of products: no.
- Robots recorded in all 9 crawls (round 1); no POST; no paid API call.

### Round-1 fixes re-checked
1. Depth and diameter false fits: done. dev_depth_unknown, od_plug_unknown, od_cable_unknown exist; the 4 KVM consoles block the 450 mm rack (585-689 mm read from «adâncime x lățime x înălțime»); 20 devices with no depth give «Nu știm» for that buyer; the Ø 7 mm plug buyer has 8 cable fits (was 82), each with a diameter.
2. Second sources: done (see deep research); 0 placeholder URLs; 0 long quotes.
3. terms.md: done (55 terms, «seen in»).
4. known_gaps.json: done (8).
5. Stale feed_readiness: removed. The method text still does not say that most «no fit port» products are security and active-network gear; only known_gaps says it.

### Fixes needed (most important first)
1. Add an unknown twin for cat_required (buyer demands a category, product has none: «Nu știm»), and for the AWG rules on both sides (awg_range / awg_one for plugs, keystones and patch panels when the buyer gave his AWG; cable_awg_thick when the plug buyer gave a range). Test: the n05 Cat6A/Cat 6 patch cord against the «cerută Cat6A» buyer gives unknown.
2. Read «compatibil cu fire de 23 până la 26 AWG» as an AWG range (the keystone page); do not read a conductor kind from a power-pair line («Cablul de alimentare: ... LITAT»).
3. Say in the funnel method text that most «no fit port» products are outside the market (cameras, alarms, access control, gate automation).
4. Minor: keep furniture, hubcaps, smart-home items (n13, n07) out of rack_accessory and an alarm-panel cabinet out of rack; decide whether the PDU buyers should see non-PDU parts.
- Alex (2026-12-11): the brand word removed from knowledge/network in cb85838 stays in the git history (no rewrite, no force push). Current files are clean.

## Review powertools (2026-12-11, round 1)
Review agent, measured at HEAD ee99b8a (round 2 fixes in 5282ebb) in a `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit network, aquarium, 3dprint, coffee, craft, bike and roles.json). Data folder: shops/t*, public/powertools/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **PASS with line 9 OPEN** (0 false fits; fixes below).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 21 shop.json with pack `powertools`; 15 with raw rows and a build (t04-t06, t08-t15, t17, t19-t21). |
| 2 | PASS | 6,949 built (raw 7,075); all 15 shops 200+ (lowest t06 287, t08 305). Top shop 7.2% of built, 14.4% of the products in scope (t09). |
| 3 | PASS | Publishable; 6 ports, shops_counted 13-15, products_should_have 143-473 (all 6 have 5+ shops and 100+ products); 6 non-null medians. The published files equal a HEAD rebuild (content equal; only stamps differ). |
| 4 | PASS | market_gap, fit_funnel, value_sources and index pass their schemas. feed_readiness not publishable (crawls under 100 product pages). Funnel: 148 fits, 180 warn, 496 block over 9 buyers. |
| 5 | PASS | 18 rules: safety 8, physical 4, standard 3, practice 3. Practice rules only warn (disc_diameter_small, blade_diameter_small, lxt_star). osc_interface never blocks. No tolerance. |
| 6 | PASS | 18/18 rules have an evidence_id; every id is in evidence/powertools.json (33 quotes, none unused). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,352 passed, 2 skipped (232 s). test_powertools_pack.py has 22 tests (two-size disc, «8.500 rot/min», M18 model code, Bosch blue code not read). |
| 8 | PASS | 15 built shops have category_map, key_map, ai_reads (1,149 reads, 128 with a value). Every store job folder has its answer; the HEAD build made no new job. |
| 9 | OPEN | `measure.check t09 --no-save`: build hit, no held-out set, products 481, role known 41.2%, port fill 44.8%, «OPEN», exit 3. No powertools shop has a golden folder. |
| 10 | PASS | Funnel scope 1,377 (270 no fit port + 1,107 checkable). I read all 1,377 titles. Outside the market: about 15 (a laser level, a tiller, a barrel pump, a sprayer, hedge shears, garden-tool batteries, a 3,7 V cell, a rangefinder battery, a trimmer attachment, a hand multitool, a manual earth auger, 2 drill pumps). Real scope about 1,360. Unknown-role share 80.2% (5,572 of 6,949). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 33 quotes with id, url, quote, rules, read; 4-14 words; every listed rule exists. |
| block rule: 2 domains, 1 standard or maker | PASS (weak) | bit_shank 3, chuck_capacity 3, disc_diameter 2, disc_speed 3, grinder_mount 4, blade_diameter 2, blade_speed 2, blade_bore 2 domains, each with a maker sheet. Weak: blade_bore's second source (SafeWork NSW) is about grinding wheels on a spindle, not saw blades; the platform rules have one maker per platform, and no quote says that two platforms do not fit (identity of the battery rail). Warn and unknown twins have 1 domain (allowed). |
| URLs live + quote on page | PASS | 21 quotes found today on 12 pages: Bosch IN manual (3), SafeWork NSW (2), Weiler (3), Bosch X-LOCK (2), Makita USA X-LOCK, Bosch SDS help (2), RUKO (3), Milwaukee M18, Makita NZ XGT, Makita NZ LXT, Einhell, Bosch USA Starlock. |
| decisions.md | PASS | P1-P13 with standards and quote ids; a table of the 15 v1 rules (kept / changed / dropped / refuted, why); round 2 and the fit review. Stale: «Left out» still says Einhell and Makita XGT have no maker page (both are in P11 now). |
| terms.md | PASS (weak) | 76 rows, 68 seen in 2+ shops. 8 rows under 2 shops (disc de polizare 0; inel de reducție, StarlockPlus, StarlockMax, SDS - MAX, Li-HD, pânză sabie, pânză bandă 1). «OIS 14 shops» counts the variant «universal»; OIS itself is in 1 shop. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 9, known_gaps 7, open_questions 7; rounds 0, pair_slots 0 rows. One open question is stale (XGT and Einhell were added in round 2). |
| tolerances | PASS | No tolerance field. |

### Risks
- **False fits: none.** Read all 148 fit verdicts: SDS-plus hammer 95 (90 bits and chisels with «SDS-plus» or «SDS+» in the title, spec or description; I read the page text of the 4 short titles «<maker> <code>» and the formwork bit (spec «Sistem de prindere: SDS-Plus»)), grinder 125 mm classic 4 (diameter, 22,23 mm and 12,200-12,250 rpm on each page), StarlockPlus 7 (all Starlock blades), Makita LXT 19, Milwaukee M18 23 (LXT or M18 in the title or spec; the 2 AI reads quote «Tip acumulator: LXT» and the model page). 0 fits for the drill, X-LOCK and saw buyers.
- Doubtful fits (2): a DeWalt «set înșurubat și găurit ... SDS Plus» fits the SDS-plus buyer (the set may hold hex bits that need a holder); an SDS+ extension for core bits fits as a drill bit (the fit is right, the role is wrong).
- **False block (1 product, 2 verdicts):** a 125 mm flap disc whose page says «Viteza ideală de lucru: 6.000 – 7.000 rpm» is read as maximum 7,000 rpm and blocks both grinder buyers. The page gives no maximum speed: this must be warn (as disc_speed_missing). The other 26 speed values read from pages are maximum speeds (checked in the row text).
- «A check that can block is skipped when the value is missing»: disc_speed and blade_speed skip a missing speed and the twins give **warn**, not unknown (40 warns carry this part; in 21 of them it is the only reason, so the product would fit if the speed were known). decisions.md marks it as a lead decision; the hard rule says missing = unknown. All other block rules have an unknown twin or write no part (the product then gets «Nu știm: nimic ... nu se leagă»).
- Values: spot check of 20 AI reads with a value (seed 20261211): 20 of 20 on the page. Sample of 20 checkable products: values right; 1 wrong role (the extension as drill_bit). Wrong roles found in the scope read: tool_battery 12 of 49 (laser level, tiller, pumps, sprayer, hedge-shear kit, heated-jacket pack, an impact wrench, a concrete vibrator, cells), oscillating_blade 3 of 11 (a StarlockMax tool, a dust-extraction part, a trimmer attachment), multitool 3 of 15. None gives a fit.
- **t14 related-product titles:** 10 rows are category pages that carry the title of one listed product, and about 25 product pages carry another product's title (a title-to-URL compare). 11 of the 35 get a role, all wrong (a drill page as a Bosch battery, a hammer page as an SDS-max bit). Effect on verdicts: 0 fits, 2 blocks (the Bosch 18V battery against the LXT and M18 buyers; right by chance, the real product is a Bosch 18V drill), the rest unknown. They also add about 11 wrong rows to the port counts of t14.
- Public numbers: battery_platform (82.3% missing) counts corded tools: at least 96 of the 362 tools in the row have a watt rating and no battery word. shank_mm (98.5% missing) counts 110 SDS and hex bits, which have no round shank diameter. Both rows overstate «missing».
- Shop name or domain in git HEAD or public files: none (every domain and name stem of the shops/t* shop.json vs every HEAD file and public/powertools; only generic words match).
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85% from one shop: none (top shop at most 20% of a row's products; t09 54.5% of the 11 discs with no diameter). One shop over 50% of products: no.
- Robots recorded in all 15 crawls; no POST in portmatch/; no paid API call.

### Fixes needed (most important first)
1. Do not read an «ideal» or working speed range («Viteza ideală de lucru: 6.000 – 7.000 rpm») as the maximum speed; test with this text (warn, not block).
2. Lead decision: disc_speed_missing and blade_speed_missing give warn; make them unknown if a warn counts as an allow (the hard rule says missing = unknown).
3. Add port_applies: battery_platform only for cordless tools (and batteries and chargers), shank_mm only for round shanks; republish (the two rows overstate «missing»).
4. Fix the t14 parse: skip category pages (`-c<digits>`) and take the title of the page's own product, not of a related-product block; rebuild t14.
5. Roles: keep garden tools, pumps, sprayers, measuring tools, heated-clothing packs and loose cells out of tool_battery; a tool or a dust part out of oscillating_blade; a hand multitool and sanding sheets out of multitool; an extension or adapter out of drill_bit.
6. Make one powertools held-out set so line 9 can pass.
7. Minor: update open_questions and decisions «Left out» (XGT and Einhell are in the enum); recount «OIS» without the variant «universal»; mark or drop the 8 terms seen in under 2 shops.
- Lead decision (2026-12-11): a missing disc or blade maximum speed gives unknown, not warn (hard rule: missing = unknown; it is a safety value). To do in powertools round 3 with the review fixes 1, 3-5.

## Review bike (2026-12-11, round 1)
Review agent, measured at HEAD e4997f0 (round 2 fixes in e891b20) in a `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit network, aquarium, 3dprint, coffee, portmatch/ai, portmatch/extract). Data folder: shops/b*, public/bike/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (line 9 OPEN; 141 false fit verdicts, fixes below).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 17 shop.json with pack `bike`; 12 with raw rows and a build (b01-b03, b05, b06, b08, b09, b12-b16). b04, b07, b10, b11, b17 have no raw rows. |
| 2 | PASS | 5,590 built; all 12 shops 200+ (lowest b13 260, b03 323). Top shop b09: 12.0% of built, 20.9% of the products in scope. |
| 3 | PASS | Publishable; 5 ports (spindle, tube_width_mm, bsd, speeds, valve), shops_counted 12 each, products_should_have 109-478; 5 non-null medians. The published files equal a HEAD rebuild (content equal; only stamps differ). |
| 4 | PASS | market_gap, fit_funnel, value_sources and index pass their schemas (written by `write_public`). feed_readiness not publishable (crawls under 100 product pages). Funnel: 431 fits, 288 warn, 819 block over 13 buyers. |
| 5 | PASS | 21 rules: physical 8, standard 5, practice 8. Practice rules only warn or give unknown (engine cap; no basis_policy override in the pack). stem_values and cassette_speeds give unknown only. No tolerance. |
| 6 | PASS | 21/21 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/bike.json (63 quotes). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,372 passed, 2 skipped (181 s). test_bike_pack.py has 24 tests. |
| 8 | PASS | 12 built shops have category_map, key_map, ai_reads (445 reads, 112 with a value). Every store job folder (ai_catmap, ai_keymap, ai_jobs, 2 ai_valuemap) has its answer; the HEAD build made no new job. |
| 9 | OPEN | `measure.check b09 --no-save`: build hit, no held-out set, products 672, role known 31.8%, port fill 89.7%, «OPEN», exit 3. No bike shop has a golden folder. |
| 10 | PASS | Funnel scope 1,024 (149 no fit port + 875 checkable). I read all 1,024 titles. Outside the market: about 5 (a motorcycle tube, a tube from a wheelchair category, scooter disc pads, an 8" and an 8 1/2" scooter or pram tube). Real scope about 1,019. Unknown-role share 81.7% (4,566 of 5,590). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 63 quotes with id, url, quote, rules, read; 2-14 words. |
| block rule: 2 domains, 1 standard or maker | PASS (weak) | tyre_bsd 3 (Schwalbe, Park Tool, Sheldon Brown), tube_valve 4 (+ Continental), chain_speed 2, freehub 3 (SRAM, ENVE, White Industries), rotor_mount 2 (Park Tool, SRAM), bb_shell, bb_width, bb_spindle, seatpost_diameter, handlebar_clamp, stem_bar_clamp, stem_steerer 2 each (Park Tool + Sheldon Brown). Weak: stem_steerer's second domain is a table heading («Threadless Headsets/Steerers») and a quote from the THREADED headset table; bb_width's second quote is one table cell («O.S. 73 mm»). No Shimano, KMC or ISO text (Shimano pages refused automated reading). |
| URLs live + quote on page | PASS | 27 quotes found today on 16 pages (all HTTP 200): Park Tool tyre, chain, rotor, BB, threadless stem, dropper pages; Schwalbe tyre sizes and valve; SRAM XD/XDR; ENVE; White Industries; Sheldon Brown k10, headsets, BB, seatpost; Schwalbe tube item page. Two quotes stop before a condition: sram_xd_spacer before «with a 1.85mm spacer behind it» (the rule does warn about the spacer), park_flattop before «with other 12-speed components». |
| decisions.md | PASS | P1-P16 with standards, rule ids and quote ids; a table of the 7 v1 rules and the v1 make_engine rules (kept / changed / dropped, why); open lead questions N1-N6; round 2 table R2-1 to R2-15. |
| terms.md | PASS (weak) | 86 term rows, about 80 seen in 2+ shops. Rare rows: Flattop, T47, 650C, «centerlook» 1 shop; Hyperglide+ 0. My recount over title, spec and description: «pipă cu pană (quill)» is in 1 shop, not 12 (the variant «22,2» matches every 22,2 mm part); «dropper» 5, not 12. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 13 buyers with 2 sources each, known_gaps 15, open_questions 12; rounds 0, pair_slots 0 rows. |
| tolerances | PASS | No tolerance field. |

### Risks
- **False fits (141 verdicts).** I read all 431 fit verdicts: tyres 329 (622 road 145, 622 MTB 145, 584 MTB 39), tubes 10, rotors 11, chains 22, cassettes 2, cranksets 4, handlebars 18, stems 18, seatposts 17.
  1. **Tyre width is never checked (138 verdicts).** The buyers give `tyre_width_mm` (road 28 mm, MTB 57 mm), but the tyres carry no width port and no rule reads it: only the BSD decides. The 28 mm road buyer gets «Se potrivește» for 50 tyres of 45-65 mm (29x2.4 enduro tyres); the 29" MTB buyer (57 mm) gets it for 84 tyres of 23-35 mm (700x23C road tyres); the 27.5" buyer for 4. Another 74 fits are 6-15 mm off (doubtful). known_gaps lists «tyre width vs rim inner width», but a known gap must give «nu știm», not a fit.
  2. **A tyre + tube set is checked as a tyre only (1 false fit, 1 doubtful).** «Set Anvelopa + Camera SXT 29 x 2.10 (54-622) AV 33 mm» fits the Presta road buyer: the AV tube in the set does not pass a Presta hole (tube_valve would block). A Schwalbe set with a Presta tube fits the Schrader MTB buyer (tube_valve would warn).
  3. **Wrong role (1).** «Caseta Mavic Instant Drive 360 Shimano Micro Spline 12S» is a freehub body (shop category «Butuci > Componente și accesorii butuci», maker SKU of a body); it fits the Micro Spline cassette buyer.
  4. **Tube width on the page not read (1).** «25/35-622 AV» (description «25/35-622/630 / (700x25/38 C)») fits the 57 mm MTB buyer. tube_width is optional, so a missing range lets the tube fit; with the range read it warns.
- Doubtful fits (6 verdicts): 2 Hometrainer tyres (trainer-only tyres) fit 3 buyers; a Tannus airless solid tyre fits 2 buyers (R2-4 sends solid tyres out of scope; «Airless ... Solid rubber» is not caught); a 29x3.0 Plus tube (page: for 2.80-3.00" tyres) fits the 57 mm buyer (width in inches not read, optional rule).
- **tube_bsd warns on any BSD difference.** A 16" tube (305) on the 29" rim (622) gets «Atenție» (3 warns), a 622 tube on the 584 rim too (6 warns). The source (Park Tool) only says a 630 tube fits a 622 tyre. A large difference must block or give unknown, not a warning.
- «A check that can block is skipped when the value is missing»: the block rules are safe (tyre_bsd, tube_valve, chain_speed, freehub, rotor_mount, bb_shell, bb_width, bb_spindle have a missing case = unknown; seatpost and handlebar with no diameter get «Nu știm: nimic ... nu se leagă»; stem_values gives unknown). Skipped checks that let a product FIT: the tyre width (no rule, item 1), the set's tube valve (item 2), tube_width when the range is missing (item 4). Latent (0 cases today): cassette_speeds writes no part when the cassette has no speed count, and freehub fits Micro Spline, XD and XDR with no speed check, so a Micro Spline cassette with no speed count fits the 12-speed buyer; rotor_size writes no part when the rotor has no diameter.
- Values: spot check of 20 AI reads with a value (seed 20261211): 20 of 20 on the page; a code check finds all 123 AI quotes in the asked text. Two reads give a tube one width from an ETRTO size («(32-630)» → 32, «54-152» → 54): right but narrow. Sample of 20 checkable products (seed 1211): values right, roles right.
- Text: when the buyer and the page both lack the spindle, the message reads «Nu știm: piesa este pentru axul ; spune ...» (empty value in the first case of bb_spindle).
- Shop name or domain in git HEAD or public files: none (every domain, name and name stem of the shops/b* shop.json vs every HEAD file and public/bike). Note: some raw titles end in a shop domain; they are not in git or public files.
- Port row under 3 shops / median under 5 / min or max: none (all rows 12 shops). Pooled count over 85% from one shop: none (top shop at most 35.5% of a row's products; valve missing: 8 of 12 from b09, 66.7%). One shop over 50% of products: no.
- Robots: every crawl takes its sitemap from robots.txt; no POST in portmatch/; no paid API call.

### Fixes needed (most important first)
1. Check the tyre width: give tyres a `tyre_width_mm` port (first ETRTO number, «700x25C», the clean «Balon [mm]» key) and a rule against the buyer's `tyre_width_mm`: another width or a missing width = «nu știm» (rim inner width and frame clearance not known); a block or warn only with a source (ETRTO rim-width table, Schwalbe). Test: a 60-622 tyre and the 28 mm road buyer must not fit; a 25-622 tyre and the 57 mm MTB buyer must not fit.
2. Tyre + tube sets: give them their own role (or check the tube valve of the set); test: the SXT set with AV against the Presta buyer must not fit.
3. A freehub body titled «Caseta» (Instant Drive / corp / freehub body, hub-part category) is not a cassette; test with this title.
4. Read the tube range from «25/35-622» at the title start and from «700x25/38 C»; make a missing tube range unknown, or say why the optional rule may stay silent.
5. tube_bsd: block (or unknown) for a BSD far from the tyre's (for example 305 vs 622); warn only for the sourced near sizes (630 / 622).
6. cassette_speeds: a cassette with no speed count against a buyer with speeds = unknown (Micro Spline, XD, XDR); rotor_size: a rotor with no diameter = unknown for a buyer who gave one.
7. Roles: Hometrainer tyres and airless or solid tyres out of the tyre role (R2-4 misses «Airless», «Solid rubber»); scooter, wheelchair and motorcycle tubes and scooter pads out of scope.
8. Second sources: replace the heading and the threaded-table quote under stem_steerer with a threadless steerer quote (a second maker or standard); a sentence, not a cell, for bb_width.
9. terms.md: recount «pipă cu pană (quill)» and «dropper» without the broad variants; mark the 1-shop rows.
10. Minor: fill the bb_spindle message when both values are missing; make one bike held-out set so line 9 can pass.

### Lead resume notes (2026-12-11, usage limit)
- PASS (line 9 open): wheels, irrigation, carbulbs, powertools. FAIL/in work: craft (open AI questions; export stale-value fix), network (round 3 fixes committed b965834, needs review round 3), aquarium and 3dprint (twins committed b965834, need review round 2), coffee (review round 1 was running; 9 rules fail test_unknown_twins), bike (round 3 was running: tyre width).
- Agents cut by the usage limit (uncommitted work may be in the tree): powertools round 3 (+ unknown twins), bike round 3 (+ twins), AI export stale values + craft AI questions, wheels/irrigation twins, coffee review. On resume: `git status`, run the full fast suite, finish or redo each piece, then review.

## Review coffee (2026-12-11, round 1)
Review agent, measured at HEAD 3ede8ce (round 3 in 3ede8ce) in a `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit bike, network, aquarium, 3dprint, powertools, portmatch/ai and portmatch/build). Data folder: shops/c*, public/coffee/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (line 9 OPEN; 3 false fit verdicts, fixes below).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 32 shop.json with pack `coffee`; 23 with raw rows and a build (c03, c04, c06-c12, c15-c17, c19, c22-c28, c30-c32). c01, c02, c05, c13, c14, c18, c20, c21, c29 have no raw rows. |
| 2 | PASS | 10,910 built; 17 shops 200+ (lowest of those c10 224). Top shop c30: 12.4% of built, 15.0% of the products in scope. |
| 3 | PASS (weak) | Publishable; 4 ports: water_filter (16 shops, 186 should-have, median 76.9%), burr_mm (12, 224, 40.0%), pf_mm (15, 178, 57.1%), capsule_system (15, 1,326, 19.7%); 4 non-null medians. The published files equal a HEAD rebuild (content equal; only stamps differ). The two new host rows count wrong products: water_filter counts 47 machines of unknown kind as missing, and 38 of them are not bean-to-cup (illy X1 / X7.1 / Y3.3 iperEspresso, Lavazza EP Mini, Saeco Dually Espresso Point, Bialetti CF80, La Marzocco Linea Micra, Lelit Anna / Mara, Heinner pump machines, Carimali, Graef, Staresso, Philips Baristina, Spinel ESE); P12 says such machines are not judged. It also counts a fridge filter and two plumbed-in 3M cartridges. burr_mm counts 47 «Pachet Barista» bundles (machine + grinder, 44 in one shop; 38 missing) and 3 non-grinders (a grinder spare part of a Siemens EQ9, a Jura P.A.G. part, a Bartscher bean-to-cup machine). My honest recount: water_filter about 145 should-have, about 69% missing; burr_mm about 174, about 28% missing (top shop about 39%). Both rows still pass the floor. |
| 4 | PASS | market_gap, fit_funnel, value_sources and index pass their schemas (written by `write_public`). feed_readiness not publishable (crawls under 100 product pages). Funnel: 379 fits, 203 warn, 3,607 block over 14 buyers. |
| 5 | PASS | 12 rules: physical 6 (pf_tool_size, pf_class, capsule_system, burr_size, moka_induction, grinder_burr_size), identity 2 (water_filter_system, machine_water_filter), list 1 (pf_range), practice 3 (capsule_line_note, v60_filter_size, aeropress_filter_size: they only warn; 6 warn and 0 block over the buyers). No tolerance (the 58,35 mm band is the Decent quote). |
| 6 | PASS | 12/12 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/coffee.json (30 quotes). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,387 passed, 2 skipped (100 s). test_coffee_pack.py has 23 tests. Note: the uncommitted generic test tests/packs/test_unknown_twins.py marks coffee xfail: 9 block rules stay silent on a missing product value. |
| 8 | PASS | 23 built shops have category_map, key_map and ai_reads. 70 store job folders (ai_catmap, ai_keymap, ai_jobs, 1 value map) all have their answer; the HEAD build made no new job folder. |
| 9 | OPEN | `measure.check c03 --no-save`: build hit, no held-out set, products 572, role known 46.3%, port fill 69.5%, «OPEN», exit 3. No coffee shop has a golden folder. |
| 10 | PASS | Funnel scope 2,356 (381 no fit port + 1,975 checkable). Outside the market: about 46 (38 household products of one general shop: bathroom and WC descalers, window, floor and laundry cleaners, laundry pods and septic-tank «capsules»; 6 appliance parts of a parts shop: dishwasher tablets, a dishwasher salt funnel, a fridge water filter, a fridge door gasket; 2 dishwasher parts of a third shop). Real scope about 2,310. Unknown-role share 78.4% (8,554 of 10,910). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 30 quotes with id, url, quote, rules, read; 3-14 words. |
| block rule: 2 domains, 1 standard or maker | PASS | pf_tool_size and pf_class 3 (Breville, De'Longhi, Decent), capsule_system 6 (Nespresso x2, TASSIMO, NESCAFÉ, Lavazza, Which?), water_filter_system 2 (Philips, Bosch), machine_water_filter 3 (+ JURA), burr_size 2 (Baratza, Mahlkönig), grinder_burr_size 3 (+ Eureka), moka_induction 3 domains of 2 makers (two Bosch domains + Bialetti). pf_range is a list rule (1 domain, blocks with the page quote). No standard text (no ISO or EN norm for these fits); all maker pages. |
| URLs live + quote on page | PASS | 17 quotes found today on 11 pages: Decent baskets (4), Philips AquaClean, Bosch TCZ7003, Baratza ring burr, Eureka Mignon Specialità («Diameter 55 mm» under BURRS), JURA CLEARYL / CLARIS, TASSIMO (2), AeroPress filters (2), De'Longhi tamper, Which? (3). Mahlkönig and Bialetti answered HTTP 429 (not checked, not dead). |
| decisions.md | PASS | P1-P12 with sources, rule ids and quote ids; the 7 v1 engine rules and the v1 graph rules (kept / changed / refuted / dropped, why); open lead questions N1-N8; round 2 and round 3 notes. |
| terms.md | PASS | 66 term rows, 51 marked seen in 2+ of 23 shops. My recount over titles: 44 of 46 tested terms in 2+ shops; «compatibil Nespresso» is in 10 shops (file: 3), «cuțite conice» 1 (file: 1), «diametru cuțite» 0 in titles (a spec key). «râșniță» has two rows. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 14 buyers, known_gaps 12, open_questions 7; rounds 0, pair_slots 0 rows. |
| tolerances | PASS | No tolerance field. |

### Risks
- **False fits (3 verdicts).** I read all 379 fit verdicts: Dolce Gusto capsules 259, TASSIMO 28, Nespresso Original 2, pf tools 43 (58 mm 36, 51 mm 5, 54 mm 1, plus 1 funnel), V60 02 papers 7, AquaClean 23 (8 cartridges, 15 machines), BRITA Intenza (Bosch) 1, moka pots on induction 17.
  1. **Third-party cartridge read as the maker's (1).** «Filtru Eurofilter WF046 compatibil AquaClean CA6903/10» (page: compatible with the AquaClean slot «la modelele confirmate Philips și Saeco») fits the AquaClean buyer. The pack's own source says «use only Philips AquaClean water filter». Latent: «Filtru compatibil DeLonghi DLSC002 WF042 – Eurofilter» reads `delonghi`.
  2. **Wrong role (1).** «Suport Capsule Sara Compatibil Dolce Gusto», a rotating stand for 28 capsules, is a capsule and fits the Dolce Gusto buyer. Latent: «Suport Capsule ... Compatibil Nespresso», «Suport cub capsule», 5 «Recipient pentru capsule» machine parts and «Capace de schimb SEALPOD» lids are capsules too (today they give unknown or no system).
  3. **Two sizes read as one (1).** «Eureka Tamper cu prindere perfecta D53 mm -58.3 mm» (no other text) is read as 58,3 mm and fits the 58 mm buyer; decisions.md says a list of sizes is not read.
- Doubtful fits (4 verdicts): 2 Lavazza capsules «Capsule Nespresso» whose description says «compatibile Nespresso® Original» fit the Original buyer with no warning: P5 (third-party Original capsules fit most machines: warn) reads «compatib» in the title only. A distributor «Baza inox 58.5 mm» fits the 58 mm buyer through the AI-read range «potrivit pentru portafiltrele de 58 mm»; its pf_mm (58,5 on the page) is not set, so pf_tool_size (58,5 on 58 = unknown, N2) does not run. The Eureka ATOM automatic tamper page lists «53 / 54,3 / 57,3 / 58 / 58,3 mm» with 58 mm standard; read 58 (right for the standard set).
- «A check that can block is skipped when the value is missing»: today every decided verdict has a product value (0 fits, warns or blocks on a product with no fit value: they get «nimic nu se leagă»). The pattern acts where a product has a second port: pf_tool_size is skipped when pf_mm is missing and pf_range_mm gives a fit (the 58,5 mm distributor); capsule_line_note is skipped when the title lacks «compatib». The uncommitted generic twins test lists all 9 coffee block rules as silent on a missing value.
- Roles (beyond line 10): the espresso_portafilter role holds about 10 non-portafilters (tamping stands, cleaning brushes, an automatic portafilter cleaner, a boiler heater, a spring, a WDT tool, a Gemilai machine); a Flair portable espresso kit is a tamper (40 mm); two Caffitaly milk frothers are capsule machines; «Saeco Iperautomatica» (a bean-to-cup) reads machine_kind portafilter; «Compatibile Cafissimo / Caffitaly / Beanz» reads one system (caffitaly) although the page names more. 0 fits come from these.
- Values: spot check of 20 AI reads with a value (seed 20261212): 20 of 20 on the page and right; a code check finds 91 of 91 AI quotes in the page text (2 across a line break). All 134 burr_mm values are on the page with «mm». One bundle page names another grinder («Rasnita Eureka Single Dose PRO» in the title, «Mignon LIBRA ... 55 MM» in the text): 55 read. Sample of 20 checkable products (seed 1212): values right; 1 machine kind wrong (above).
- Shop name or domain in git HEAD or public files: none (every domain, name and domain stem of the shops/c* shop.json vs every HEAD file and public/coffee). The only hit is a domain stem that is a machine maker's brand, used as the brand. Some raw titles end in a shop name; they are not in git or public files.
- Port row under 3 shops / median under 5 / min or max: none (12-16 shops per row). Pooled count over 85% from one shop: none (top shop at most 50.0% of a row's should-have: burr_mm, from the bundles; 53.3% of its missing). One shop over 50% of products: no.
- No POST in portmatch/ (one docstring mentions an owner API); AI reads in session mode (backend agent); no paid API call.

### Fixes needed (most important first)
1. Water filter cartridges: a page that says «compatibil» with a maker system (Eurofilter, Wessper and other third-party cartridges) must not fit as the maker's cartridge: unknown or warn (Philips quote «use only Philips AquaClean»). Test: the WF046 «compatibil AquaClean ... la modelele confirmate» page against the AquaClean buyer must not fit.
2. Capsule role: capsule stands, holders, cubes, «Recipient pentru capsule» parts and lids are not capsules; laundry pods and septic-tank «capsule» are not coffee. Test: «Suport Capsule Sara Compatibil Dolce Gusto» must not fit the Dolce Gusto buyer.
3. pf_mm: two diameters in a title («D53 mm -58.3 mm») are a conflict = unknown. Test with this title.
4. Unknown twins for the 9 block rules (as the twins test asks); for pf_tool_size: read pf_mm next to pf_range_mm («Diametru baza 58.5 mm»), or give unknown when pf_mm is missing on a tool. Test: the 58,5 mm base distributor and the 58 mm buyer must not fit.
5. Host row counts: count water_filter only on machines of kind bean_to_cup (not on an unknown kind), or teach machine_kind the illy, EP, Dually, Linea Micra, Lelit, Heinner-type titles; «Pachet Barista» / «Pachet Home Barista» bundles and grinder spare parts are not grinders (no burr_mm should-have). Republish and give the new numbers.
6. P5: read «compatib» in the description too (or treat any non-Nespresso brand with nespresso_original as third-party): the 2 Lavazza capsules must warn.
7. Roles: household cleaners and descalers (bath, WC, window, floor, laundry, dishwasher), fridge and dishwasher parts out of the coffee roles; the non-portafilters out of espresso_portafilter; a Flair kit is not a tamper; milk frothers are not capsule machines. Say in the method text that one general shop adds non-coffee products.
8. Minor: a page that names two capsule systems (Cafissimo / Caffitaly / Beanz) = conflict, as decisions.md says; terms.md: recount «compatibil Nespresso», merge the two «râșniță» rows; make one coffee held-out set so line 9 can pass.

## Review craft (2026-12-12, round 2)
Review agent, measured at HEAD fab37a4 (craft fixes in e57e903, b965834, 126e0d6, 173a564; fab37a4 and 94617d9 touch only powertools and docs, so the craft build keys are the same) in a fresh `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit coffee, bike, powertools, wheels, irrigation and roles.json, uncommitted). No cache entry at the HEAD key existed in the repo store (the lead builds with the uncommitted roles.json), so the 36 shops were built at HEAD (118 s). Data folder: shops/<craft ids>, public/craft/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (26 false fits from one wrong role and value; line 8 not met at HEAD; line 9 PASS).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 43 shop.json with pack `craft`; 36 with raw rows and a build at HEAD. |
| 2 | PASS | 48,314 built; 33 shops with 200+ (3 under: 123, 157, 164). Top shop 26.2% of built; one shop gives 50.6% of all fit verdicts. |
| 3 | PASS | HEAD rebuild publishable; 6 ports, shops_counted 10-35, products_should_have 395-26,642 (all 6 have 5+ shops and 100+ products); 4 non-null medians (rec_hook, rec_needle null). |
| 4 | PASS (data stale) | market_gap, fit_funnel, value_sources, index pass their schemas (published and HEAD rebuild). feed_readiness not publishable (crawls under 100 product pages). **public/craft is NOT a HEAD rebuild:** the files are stamped ee99b8a and were written 2026-12-11 19:38-19:48, before 126e0d6 and 173a564. Content differs: pairs missing 16,894 vs 16,865 (55.3% vs 55.2%), fits 62,898 vs 63,011, warn 7,203 vs 7,239, block 6,345 vs 6,376, values 13,724 vs 13,759, products with an answer 13,677 vs 13,712. index.json equal. |
| 5 | PASS | 41 rules: physical 18, practice 22, list 1. Practice rules only warn (engine BASIS map); `not_strung` blocks only on the page quote. Every assumed margin only widens a warn band. |
| 6 | PASS | 41 of 41 rules have an `evidence_id`; every id (and every `evidence_ids` entry) is in evidence/craft.json (17 quotes, each with id, url, quote, rules[], read). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,422 passed, 1 skipped, 4 xfailed, 1 xpassed (94 s). test_craft_pack.py has 17 tests (oval hole on its smaller side, slot only under a hole key, two domains per block rule, synthetic rows). craft is not in the XFAIL list of test_unknown_twins.py. |
| 8 | **FAIL** | All 36 shops have category_map, key_map, ai_reads in shops/<id>/ai/. But a HEAD build leaves questions with no answer (store compared with the job plan; `ai ask` on build copies writes the same jobs): 202 page-read questions in 10 shops (183 in 43m: knitting yarn rec_hook / rec_needle, range jobs; 30m, 33m, 52m 4 each; 40m 2; 28m, 36m, 38m, 57m, 60m 1 each) and 11 key_map keys (36m 10, 23m 1). Category maps: 0 open. The commit message of 173a564 says «0 open»; at HEAD it is not. |
| 9 | PASS | `measure.check --no-save` (build hit at the HEAD key): 17m holdout 53/58, final 50/57; 19m 47/52, 50/56; 21m 55/56, 55/59; 22m 53/60, 56/60; 23m 40/40, 52/54; 24m 35/40, 49/53. 0 false allows in every set, exit 0. Lost cases include 2 false blocks (23m f41, 24m h24), as in round 1. |
| 10 | PASS | Scope 38,982 (8,805 no fit port + 30,177 checkable). Unknown-role share 19.3% (9,332 of 48,314). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 17 quotes with id, url, quote, rules[], read; 0 quotes of 15+ words (longest 13); 0 placeholder URLs. Domains: 2 makers (MIYUKI, Soft Flex Company), 1 standard body (Craft Yarn Council), 3 retailer guides. |
| URLs live + quote on page | PASS | All 17 checked today with a plain GET: 17 of 17 answer 200 and the quote is on the page verbatim (whitespace and entities folded). |
| block rule: 2 domains, 1 standard or maker | PASS (weak for 6 rules) | Every rule that can block cites 2-3 domains with a maker. The six clasp-eye and cord-end rules (cord_clasp, clasp_cord, wire_clasp, elastic_clasp, cord_end_cord, jump_ring_wire) meet the letter but not the spirit: the maker quotes are about bead holes, and `miyuki_macrame_cords` («easy to use with thicker cords, leather cords») does not state the pass / no-pass relation at all; the second domain is a jump-ring guide (gr8beads) or the cord cap chart (Fire Mountain Gems, which does back cord_end_cord). Judged acceptable as physical: «a solid thicker than an opening does not pass» is geometry, the block is at the edge (0 mm), the margin is assumed and only warns, and making them warn gave 3 false allows on held-out sets (decisions C3). Alex's question stays in open_questions.json. Replace the macrame quote with a quote that states the hole relation. |
| decisions.md | PASS | Principles M1-M6, S1, C1-C3, Y1 with rule ids, basis and quote ids; full v1 rule table (kept / changed / refuted / dropped, with why); M6 closed with jump_ring_wire. No standard number exists for this market (said so). |
| terms.md | PASS | 58 rows with port, unit, variants and «seen in». Own recount (titles, categories, spec, descriptions; folded, whole words): all 58 seen in 2+ shops. The «AxB mm» hole is written in 6 shops, but read as a slot only under the spec key of one shop (open_questions says so). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | rounds 3, hosts 9, pair_slots 5 rows, known_gaps 29, open_questions 4. hosts.json `host_sources` still cite invented retailer hosts (shop-b ... shop-u.example.test) for the buyer values. |
| tolerances | PASS | Assumed margins only widen warn bands; crimp_floor, crimp_passes, crimp_strands and cord_end_cord cite a quote id (0 mm, the physical edge). |

### Risks
- **False fits (26, most important).** Population: 63,011 fit verdicts (9 buyers, 16 roles). Read 209 fits stratified by buyer x role (3 per pair, seed 20261212), every hole_mm value of 4 mm or more on beads (461 products), every fit product of a thin role (cord, elastic, wire, head pin, jump ring) whose title names a finished item, and checked every fit value by code: each page and AI quote is in the product's current text (except 247 hole_range page quotes that join the title and a sibling title, conservative, and 13 inferred values), and the 2,742 slot-hole fits (457 products, one shop) all use the smaller side. Found:
  - **False (26):** 13 «Brățară elastică mărțișor» products (21m, category «Brățări gata de purtat», finished bracelets) have role elastic_cord and diameter_mm 1.9 from «dimensiune cristal: 1.9mm, lățime 2mm»: the crystal size read as the elastic diameter. Each fits the «Mărgele cu gaura de 2 mm» and the «Închizătoare cu inelul de 2 mm» buyers; the same wrong value gives 14 blocks on the Delica buyer.
  - **Doubtful, wrong role (13 fits):** sewing pins «Ace gămălie cu cap de sticlă» (57m, 60m: 5 products, 9 fits) as headpin, 0,6 mm through the 0,8 and 2 mm holes; loom bands «Set 1000 / 600 benzi elastice» (22m, 2 products, 4 fits) as elastic_cord («grosime 1 mm» is the band). A plywood crochet base «Bază placaj ... 24 orificii» (28m) as jewelry_blank. Earring backs («Dop cercei», 82 fits) and brooch backs («Suport broșă», 209 fits) fit cords through their holes: true, but of little use.
  - **Meaning:** 191 of 236 cord_end fits are for a cord at most a third of the end's inside (4 mm end, 0,45-1 mm cord); the message adds «se lipește sau se pune dublu», but the verdict is fits, not warn.
  - **Wording:** cord_clasp tells the clasp buyer «trece prin orificiul capătului tău de 2 mm» (a cord end, not the clasp eye).
- AI reads: 3,114 AI values; spot check of 20 (seed 20261212) in the page text: 20 right (hole after «gaură / orificiu / Ø», thickness after «grosime», a «gaură 8mm» heart bead as the page says). 15,916 fit verdicts (3,019 products) rest on an AI value; every quote is in the current text (173a564 holds).
- Oval holes (round 1 fix 2): done. 456 products with «Orificii: AxB mm» have hole_slot with lo = the smaller side; 0 hole_mm read as the larger side.
- Missing shown as «does not fit»: none. Every one of 21,676 block verdicts has a product value; most are `not_strung` (cabochons, rivoli, chatons with the page quote) or a cord thicker than the hole.
- Shop name or domain in git HEAD or public/craft: none (232 domains of all shops/*/shop.json vs every HEAD file and public/craft; stem hits are common words or brand names).
- Port row under 3 shops / median under 5 / min or max: none (min/max only as method thresholds). Pooled count over 85% from one shop: none (top shop 27-48% of a row's products). One shop over 50% of products: no (26.2%).
- A rule seen in 1 shop: the slot reading S1 (one shop writes «Orificii: AxB» as a spec key); it only lowers fits. Tests tied to single shops (test_craft_reads_17m, roles_23m, roles_24m) remain beside the new synthetic test_craft_pack.py.
- Robots recorded in all crawls (round 1); no POST; no paid API call.

### Round-1 fixes re-checked
1. Deep research in goal format: done (17 live quotes, 41 of 41 evidence ids, 2+ domains with a maker on every block rule).
2. Oval «AxB mm» holes on the smaller side: done (see risks); test in test_craft_pack.py.
3. terms.md 40+ with «seen in»: done (58).
4. decisions.md standard names, v1 table, M6 closed: done.
5. test_craft_pack.py: done (17 synthetic tests).

### Fixes needed (most important first)
1. Keep finished jewelry out of the thin roles: «brățară ... elastică», the category «Brățări gata de purtat» are not elastic_cord; never read «dimensiune cristal», «lățime» as a cord or elastic diameter. Test: the bracelet page (invented shop) gives no elastic_cord role and no diameter, so 0 fits for the 2 mm hole and clasp buyers. Also sewing pins «ace gămălie» out of headpin and loom bands «benzi elastice» out of elastic_cord.
2. Answer the open AI questions at HEAD: 202 page reads (43m 183 knitting-yarn range jobs; 30m, 33m, 52m, 40m, 28m, 36m, 38m, 57m, 60m) and 11 key_map keys (36m, 23m); copy the answers to shops/<id>/ai/.
3. Republish public/craft at HEAD after 1 and 2 (the published files predate 126e0d6 and 173a564).
4. Minor: cord_clasp / clasp_cord messages name the clasp eye, not «capătul»; a cord far thinner than a cord end (inside 3x the cord or more) should warn; replace `miyuki_macrame_cords` by a quote that states the hole relation; hosts.json host_sources with real pages or `assumed`.

## Review bike (2026-12-12, round 2)
Review agent, measured at HEAD cfc0609 (bike round 3 in 004ffdf; 72d3262 and cfc0609 touch only wheels and docs) in a fresh `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit coffee, craft, irrigation and test_unknown_twins.py, uncommitted). The 12 shops were built at HEAD (cold cache). Data folder: shops/b*, public/bike/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (0 false fits; line 8 not met at HEAD; 1 false block; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 17 shop.json with pack `bike`; 12 with raw rows and a build at HEAD (b01-b03, b05, b06, b08, b09, b12-b16). b04, b07, b10, b11, b17 have no raw rows. |
| 2 | PASS | 5,590 built; all 12 shops 200+ (lowest b13 262, b15 500 is a capped crawl). Top shop b09: 12.0% of built, 21.1% of the products in scope. |
| 3 | PASS | HEAD rebuild publishable; 5 ports (spindle 124, tube_width_mm 137, bsd 473, speeds 108, valve 141 products_should_have), shops_counted 12 each; 5 non-null medians (57.8, 43.8, 24.0, 17.1, 0.0). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index pass their schemas (`write_public`). public/bike equals the HEAD rebuild (content equal; only `generated_at` and `build_commit` differ; the files are stamped fab37a4, written before the commit with the same content). feed_readiness not publishable (crawls under 100 product pages). Funnel: 123 fits, 159 warn, 872 block over 13 buyers. |
| 5 | PASS | 28 rules: physical 9, standard 5, practice 14. Practice rules only warn or give unknown (rotor_size «block» shows as «Atenție»). Weak: `tube_bsd` blocks a tube 100 mm or more from the rim BSD; the 100 mm is not from a quote (no `source`); it only narrows what the sources allow (Schwalbe: only the labelled sizes are approved), so it is safe, but say it in decisions.md. |
| 6 | PASS | 28/28 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/bike.json (69 quotes; 9 new, 3 dropped). decisions.md P10 and P14 still name the dropped ids sheldon_bb_width and sheldon_stem_id. |
| 7 | PASS | `pytest -q tests` at HEAD: 1,425 passed, 2 skipped, 3 xfailed, 2 xpassed (109 s). test_bike_pack.py has 27 tests. bike is an XPASS in test_unknown_twins.py: the XFAIL_PACKS entry for bike is stale (remove it). |
| 8 | **FAIL** | All 12 shops have category_map, key_map, ai_reads in shops/<id>/ai/. Page reads: 0 open; key_map: 0 open (job keys compared with the stored answers). Category map: a HEAD build asks 27 categories that no stored answer covers (49 products: b05 11 moto tyre categories, b01 5, b13 3, b14 3, b16 2, b02, b06, b12 1 each). All are outside the market or vetoed by round 3 (moto tyres, tubeless kits, valve caps, tools, a crank arm, Hometrainer and airless tyres), so the answers would be null, but the questions are open. |
| 9 | OPEN | `measure.check b09 --no-save`: build hit, no held-out set, products 672, role known 32.0%, port fill 90.7%, «OPEN», exit 3. No bike shop has a golden folder. |
| 10 | PASS | Funnel scope 1,017 (148 no fit port + 869 checkable). I read all 1,017 titles: all bicycle parts (kids, BMX, fat bike, e-bike and Strida parts included); the round 1 outsiders (moto, scooter, wheelchair tubes, scooter pads) are gone. Real scope about 1,017 (margin 17 over 1,000). Unknown-role share 81.8% (4,573 of 5,590). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 69 quotes with id, url, quote, rules, read; 2-14 words. |
| URLs live + quote on page | PASS | 18 quotes checked today with a plain GET on 13 pages (all HTTP 200), quote found verbatim (tags and whitespace folded): the 9 new ones (schwalbe_width_1mm, schwalbe_width_rim, park_width_rule, sheldon_wide_narrow, park_tube_close, park_tube_630, schwalbe_tube_label, canecreek_steerer, wheels_bb_measure) and park_tube_match, schwalbe_match, park_valve_hole, enve_ms_only, park_rotor_cl, park_steerer, park_bb_spindle, sram_xd_10t, park_post_large. |
| block rule: 2 domains, 1 standard or maker | PASS | tyre_bsd 3 domains, tube_bsd 2 (Park Tool, Schwalbe), tube_valve 4, chain_speed 2, freehub 3, rotor_mount 2, bb_shell 2, bb_width 2 (Park Tool + Wheels Manufacturing, a BB maker: a sentence now), bb_spindle 2, seatpost_diameter 2, handlebar_clamp 2, stem_bar_clamp 2, stem_steerer 2 (Park Tool + Cane Creek, a headset maker: round 1 fix 8 done). stem_values has 1 domain but gives only unknown. |
| decisions.md | PASS | Round 3 table R3-1 to R3-11 with file and quote ids. Stale: P10, P14, R2-2 cite dropped quote ids. |
| terms.md | PASS | 98 table rows (13 are the port table); my recount (titles, categories, spec, descriptions, folded): about 74 term rows seen in 2+ shops. Rare rows now marked «(rare)». Overcount: «ax 24 mm» says 8 shops, I find 3 (it doubles the Hollowtech II row). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 13 buyers with sources; known_gaps 16 (tyre width row rewritten, inch-width row added); open_questions 12; rounds 0 and pair_slots 0 rows (as round 1). |
| tolerances | PASS (weak) | No tolerance field; the `tube_bsd` 100 mm threshold above is the only unsourced number and it only blocks far sizes. |

### Risks
- **False fits: none.** Population: 123 fit verdicts on 123 products, all read with their values and page text: tyres 31 (road 19 at 28 mm, 27.5" 8 at 56-58 mm, 29" 4 at 57-58 mm), tubes 5, rotors 11, chains 22, cassettes 1, handlebars 18, stems 18, seatposts 17. Every tyre fit has the buyer's BSD and a width within 1 mm; every tube fit has the BSD, a width range holding the buyer's width and a valve that passes.
- **Doubtful (1):** «Zoom Tija de sa SP-D215» (b12) fits the 27,2 mm buyer and warns the 31,6 mm buyer; the page sells two sizes («Diametru: 27.2 mm, 31.6 mm») and the build keeps the first. A two-value list should give «varies» (unknown), not 27,2.
- **False block (1):** «Butuc pedalier Shimano Deore XT BB-MT800-PA, Press Fit» (page: «Latime 89.5 mm») blocks the BB92 buyer through `bb_width` (89,5 ≠ 92). The pack's own quote park_pf41_names lists BB86, BB89.5 and BB92 as names of one PF41 standard, and Shimano sells this bottom bracket for 89.5 and 92 mm shells. 89,5 vs 92 should be one class (or unknown), not a block.
- Blocks from a missing value: none. Of 872 blocks, 12 have no final value in products.json: all `bb_width` blocks where the value is a one-item list (["68"], ["89.5"]) that the engine reads from the page («Monobloc 68/116», «L68/120», «Latime 89.5 mm»). The rest have the value the rule names.
- Wrong values (0 fits today, latent): 3 tyres of one shop take the width from the first row of a size table in the description, not the ETRTO size in the title (Ruban 29 «54-622» read 65; Cross King 26 «55-559» read 58; Contact Speed 26 «50-559» read 47); «Anvelopa Kenda Khan K935 - 622 - 35mm» has width 935 mm (the model number). A table whose first row is the buyer's width would give a false fit: prefer the title size and make a page with several sizes «varies».
- Round 1 fix 4 partly: «25/35-622 AV - Mitas» still has no width range (the page also writes «700x25/38 C»), so it is now «Nu știm» for the 57 mm buyer (safe), but the message says the page does not write the range.
- Text: an empty value in «Nu știm» messages when both sides miss the value (round 1 fix 10 covered only bb_spindle): «camera este pentru anvelope de ; spune» (900 verdicts), «caseta este pentru corpul ;» (250), «lanțul este pentru ;» (170), «discul are prinderea ;» (165), «camera are valvă ;» (10).
- AI reads: 90 AI values; a code check finds all 90 quotes in the product's text. Spot check of 20 (seed 20261212): 20 right (steerer «1.1/8"» → 28,6; ETRTO ranges; «Subcategorie: Octalink» on a BB-7710). Two give one-number ranges from an ETRTO size («/ 37-501» → 37-37), narrow but right.
- Sample of 20 checkable products (seed 1212): roles right (20); values right except the Ruban 29 width above; 4 tyres have no width although the title writes one (title and description disagree, e.g. «700x38C» and «40-622»): unknown, safe.
- Shop name or domain in git HEAD or public/bike: none (17 domains and names of shops/b*/shop.json and their stems vs every HEAD file and public/bike). No URL in public/bike.
- Port row under 3 shops / median under 5 / min or max: none (rows 12 shops; «min»/«max» only as method thresholds). Pooled count over 85% from one shop: none (top shop 19.4-37.6% of a row; valve missing 72.7% from one shop, under 85%). One shop over 50% of products: no (12.0%).
- Robots: crawl_notes record robots.txt; no POST in portmatch/; no paid API call.

### Round-1 fixes re-checked
1. Tyre width: done. 0 tyre fits off the buyer's width; other widths and missing widths give «Nu știm» (tyre_width, tyre_width_missing); tests in test_bike_pack.py.
2. Tyre + tube sets: done. Role `bike_tyre_tube_set` (4 products); the SXT 29x2.10 AV set blocks the Presta buyer.
3. Freehub body «Caseta Mavic Instant Drive 360 ... Micro Spline 12S»: done (uncertain, 0 verdicts).
4. Tube range «25/35-622»: partly (see risks); the twin `tube_width_missing` makes a missing range unknown: done.
5. tube_bsd: done. 79 blocks of tubes 100+ mm off (305 on 622), 630/622 warns, other differences unknown (622 tube on the 584 rim).
6. cassette_speeds and rotor_size twins: done (missing speeds / diameter give unknown).
7. Roles: done. Hometrainer, Tannus / airless, scooter, moto tubes and pads are uncertain.
8. Second sources: done (Cane Creek, Wheels Manufacturing; quotes live).
9. terms.md: done (quill 1 shop rare, dropper 5; my count 7 with «telescopic»).
10. bb_spindle message: done; the same empty-value text remains in 5 other rules (see risks). No held-out set yet.

### Fixes needed (most important first)
1. Line 8: answer the 27 open category questions at HEAD (b05, b01, b13, b14, b16, b02, b06, b12; most answers null) and copy them to shops/<id>/ai/category_map.json.
2. bb_width: treat 89,5 and 92 as one PF41 MTB width (or give unknown between them); test: a «Latime 89.5 mm» press-fit BB and the BB92 buyer must not block.
3. Tyre width: take the ETRTO size of the title over a size table in the description, and give «varies» when a page lists several widths; do not read a model number («K935») as a width (cap the width at a sane range, e.g. 18-130 mm). Test with the Ruban 29 «54-622» page shape (invented shop).
4. Seatpost (and bar) diameter: a page with two diameters («27.2 mm, 31.6 mm») gives «varies», not the first.
5. Messages: fill or reword the 5 «Nu știm» texts with an empty value (tube_width, freehub, chain_speed, rotor_mount, tube_valve), as done for bb_spindle; say «pagina scrie mărimi diferite» when the range conflicts.
6. Minor: remove the stale bike entry from XFAIL_PACKS; fix the dropped quote ids in decisions.md P10, P14, R2-2; write the 100 mm tube_bsd threshold and why it is safe in decisions.md; recount «ax 24 mm»; make one bike held-out set so line 9 can pass.

## Review coffee (2026-12-12, round 2)
Review agent, measured at HEAD d46c7cb (coffee round 4 in ed9b8eb; 1d7636d removes the coffee xfail from test_unknown_twins.py; d46c7cb touches only docs) in a fresh `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit craft, bike and roles.json, uncommitted). The 23 shops were built cold at HEAD (47 s). Data folder: shops/c*, public/coffee/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (0 false fits; line 8 not met at HEAD; a shop name in git HEAD; 1 false block; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 32 shop.json with pack `coffee`; 23 with raw rows and a build at HEAD (c03, c04, c06-c12, c15-c17, c19, c22-c28, c30-c32). c01, c02, c05, c13, c14, c18, c20, c21, c29 have no raw rows. |
| 2 | PASS | 10,910 built; 17 shops 200+ (lowest of those c10 224). Top shop c30: 12.4% of built; top shop in scope c16: 17.1%. |
| 3 | PASS (weak) | HEAD rebuild publishable; 4 ports: water_filter (14 shops, 154 should-have, median 76.3%), pf_mm (14, 164, 62.5%), burr_mm (11, 174, median null: under 5 shops with 5+ products), capsule_system (12, 1,288, 16.9%); 3 non-null medians. public/coffee equals the HEAD rebuild (content equal; only `generated_at` differs). Honest recount: burr_mm: all 174 are grinders or burr sets (round 1 bundles and spare parts are gone). water_filter: 21 machines of unknown kind are still counted; about 11 cannot take a cartridge (a dual-boiler portafilter machine, Barista Signature, La Specialista Arte, Meraki, 2 Baristina, Carimali Nimble, a 2-group ESE pod machine, Graef Salita, Andy Multix, illy X1): about 143 should-have, about 68% missing. capsule_system: of 243 missing, about 100 pages name a system the pack has no value for (iperEspresso 37, Bialetti 33, Senseo 19, Uno System 12, Lavazza Firma / illy MPS) and 50 name Cafissimo with Caffitaly (a conflict, honest unknown); honest about 1,190 should-have and about 12% missing. All 4 rows still pass the floor. |
| 4 | PASS | market_gap, fit_funnel, value_sources and index pass their schemas (written by `write_public`). feed_readiness not publishable (crawls under 100 product pages). Funnel: 374 fits, 203 warn, 3,330 block over 14 buyers. |
| 5 | PASS | 17 rules: physical 10 (pf_tool_size, pf_class, capsule_system, burr_size, moka_induction, grinder_burr_size and the twins pf_size_unread, capsule_unread, burr_unread, moka_induction_unread), identity 3 (water_filter_system, machine_water_filter, water_filter_unread), list 1 (pf_range), practice 3 (capsule_line_note, v60_filter_size, aeropress_filter_size: warn only). The 5 twins give only «Nu știm». No tolerance field. |
| 6 | PASS | 17/17 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/coffee.json (30 quotes). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,432 passed, 2 skipped (116 s). test_coffee_pack.py has 23 test functions over 175 case rows. test_unknown_twins.py has no coffee xfail and passes; `pf_range` is EXEMPT with a reason. |
| 8 | **FAIL** | All 23 shops have category_map, key_map and ai_reads in shops/<id>/ai/. Page reads: 0 open. A cold HEAD build, its jobs exported and compared by key with the stored answers: 36 category questions open (c26 23, c12 6, c06 3, c03 2, c25 1, c30 1) and 3 spec-key questions (c25 «Compatibilitate Brand», «Compatibilitate Model»; c26 «Compatibilitate»). Most categories are products that round 4 vetoed (household cleaners, fridge parts, grinder spare parts of bean-to-cup machines, «Pachete barista»), so most answers would be null, but the questions are open. `python -m portmatch.ai.ai pending` alone reports 0 because a build writes no job folder. |
| 9 | OPEN | `measure.check c03 --no-save`: build hit, no held-out set, products 572, role known 38.6%, port fill 82.4%, «OPEN», exit 3. No coffee shop has a golden folder. |
| 10 | PASS | Funnel scope 2,214 (373 no fit port + 1,841 checkable). I read the titles of the smaller roles (descalers, cleaners, milk jugs, capsule machines, drippers, gaskets, shower screens, burr sets, water filters, moka pots) and scanned the rest for household words: all coffee products (one citric acid spray and food-grade silicone grease as descalers are borderline). The 38 household products of one general shop, laundry and septic pods, fridge and dishwasher parts now have no role. Unknown-role share 79.7% (8,696 of 10,910). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 30 quotes with id, url, quote, rules, read; 3-14 words. |
| URLs live + quote on page | PASS | All 30 quotes checked today with a plain GET on 18 pages (all HTTP 200): 29 found verbatim (tags and whitespace folded); jura_cartridge_machines is on the page as «CLEARYL Smart + was designed ...» (one space more). Mahlkönig and Bialetti answered this time. |
| block rule: 2 domains, 1 standard or maker | PASS | pf_tool_size and pf_class 3 (Breville, De'Longhi, Decent), capsule_system 6, water_filter_system 2 (Philips, Bosch), machine_water_filter 3 (+ JURA), burr_size 2 (Baratza, Mahlkönig), grinder_burr_size 3 (+ Eureka), moka_induction 3 domains (Bosch x2, Bialetti). pf_range is a list rule (blocks with the page quote). All maker pages; no standard text exists for these fits. |
| decisions.md | PASS | P1-P12, the v1 rule table, N1-N8, rounds 2-4; round 4 lists every round 1 fix with its file. |
| terms.md | PASS | 70 term rows, 56 marked 2+ of 23 shops (recounted in round 4). My recount over titles with my own patterns: 52 of 55 term groups in 2+ shops; «compatibil Nespresso» 10 (file 10), one «râșniță» row now. Small differences (tamper 12 vs 9, pâlnie / inel de dozare 10 vs 3) undercount, never overcount. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 14 buyers with 14 sources; known_gaps 12; open_questions 7; rounds 0 and pair_slots 0 rows. |
| tolerances | PASS | No tolerance field (the 58,35 mm band is the Decent quote). |

### Risks
- **False fits: none.** I read all 374 fit verdicts (374 products): Dolce Gusto capsules 258 (208 third-party «compatibile», 50 NESCAFÉ and others; no stand, holder, lid or NEO), 58 mm tools 35 (21 tampers at 58-58,35 mm, 7 distributors, 6 funnels or rings with a 57-58 range, 1 puck screen at 58 mm), TASSIMO 28 (26 official T DISC brands, 2 reusable), AquaClean 22 (7 Philips cartridges, 15 bean-to-cup machines whose page or AI quote names AquaClean), moka pots on induction 17 (page or AI quote says induction), V60 02 papers 7, 51 mm tools 5, BRITA Intenza (Bosch) 1 original set, 54 mm funnel 1.
- **Doubtful fits (3 groups):** (1) 2 reusable third-party capsules «pentru Tassimo» fit the TASSIMO buyer; the pack's own quote tassimo_only says the machines take only official T DISCs: warn or unknown, as P6 now does for third-party water cartridges. (2) The 208 third-party Dolce Gusto capsules fit with no warning while third-party Original capsules warn (P5) and third-party cartridges give unknown (P6); the pack's own quote nescafe_designed says the machines and capsules are designed together. One rule for third-party products would be consistent. (3) «EUREKA – Tamper Automat sub rasnita pentru ATOM» (sizes 53 / 54,3 / 57,3 / 58 / 58,3 mm, «Configurația standard este 58 mm») is read as 58 (right for the standard set, as in round 1).
- **False block (1):** «Sita 58mm Bruno, Single, E61 | 7-8gr» (unlabelled spec rows «58,9 mm», «58,4 sau 58,5 mm») blocks the 58 mm buyer: pf_range reads «58,4 sau 58,5 mm» as the portafilter range and pf_mm becomes not applicable, so the title «58mm» is not used. The row is most likely the recommended tamper size. A bare spec row without a label is no page claim about the portafilter: unknown, and read pf_mm from the title.
- Doubtful blocks: a 57 mm and a 51 mm distributor block the 58 mm buyer through the page range («Potrivit pentru portafiltrele cu diametrul 57 mm»), while a 57 mm tamper on the same buyer warns (pf_tool_size: smaller warns). Basis list allows it; the two rules disagree on a smaller tool.
- Blocks from a missing value: none. All 3,330 blocks and 203 warns have the product value the rule names.
- **Shop name in git HEAD.** tests/packs/test_coffee_pack.py lines 444 and 458 hold product titles with the house brand of one coffee shop, which is also its domain stem (added in ed9b8eb). AGENTS.md: no shop name or domain in git. No hit in public/coffee. The other hit is a machine maker's brand that is also a domain stem, used as the brand (as in round 1).
- Roles (0 verdicts from them): «Espressor Profesional Automat Saeco Iperautomatica» still reads machine_kind portafilter; in the pf rows a keychain («Breloc Tamper»), a rubber tamping mat, a puck screen magnet and an AeroPress tamper count as missing a diameter. The public method text does not say that one general shop adds non-coffee products (round 1 fix 7; they now have no role, so this matters less).
- Values: a code check finds 95 of 98 AI quotes in the raw page text; the other 3 join two spec cells («de | 51 mm», «Tip: Plate | Diametru: 65mm») or have «Ø». Spot check of 20 AI reads (seed 20261212): 20 right. Sample of 20 checkable products (seed 1212): roles and values right (20); bare «compatibil Nespresso» stays unknown; a «Senseo» pod page has no value (no such system in the pack).
- Port row under 3 shops / median under 5 / min or max: none (11-14 shops per row; the method notes say min and max are not published). Pooled count over 85% from one shop: none (top shop 29.3-47.0% of a row's should-have, 26.5-38.5% of its missing). One shop over 50% of products: no (12.4%).
- No POST in portmatch/; AI reads in session mode; no paid API call. crawl notes record robots.txt.

### Round-1 fixes re-checked
1. Third-party cartridges: done. «Filtru Eurofilter WF046 compatibil AquaClean» has filter_compat yes: «Nu știm» on the AquaClean buyer, block on the Bosch buyer. 0 third-party cartridges fit.
2. Capsule role: done. The 4 «Suport Capsule» products, 4 «Recipient pentru capsule» parts, «Capace de schimb SEALPOD», laundry and septic pods have no role.
3. «Eureka Tamper ... D53 mm -58.3 mm»: done (no pf_mm; pf_size_unread gives «Nu știm»).
4. Unknown twins: done (5 twins; the twins test passes for coffee). The 58,5 mm base distributor gives «Nu știm» on the 58 mm buyer.
5. Host row counts: burr_mm done; water_filter partly (about 11 non-bean-to-cup machines of unknown kind still counted, see line 3).
6. P5: done. The 2 Lavazza «Capsule Nespresso» pages warn; Original buyer: 0 fits, 14 warns.
7. Roles: done for household products, fridge and dishwasher parts, non-portafilters, the Flair kits and the frothers; not done: Saeco Iperautomatica, the method text.
8. Cafissimo / Caffitaly / Beanz conflict: done. terms.md: done. Held-out set: not made.

### Fixes needed (most important first)
1. Privacy: replace the shop's house brand in tests/packs/test_coffee_pack.py (lines 444, 458) with an invented brand; the name is also in the history of ed9b8eb (a history rewrite is Alex's call).
2. Line 8: answer the 36 open category questions (c26, c12, c06, c03, c25, c30) and the 3 key questions (c25, c26) at HEAD, and copy them to shops/<id>/ai/.
3. pf_range: do not read a range from an unlabelled spec row or a bare «A sau B mm» (tamper sizes of a basket); keep pf_mm from the title. Test: «Sita 58mm Bruno, Single, E61» with rows «58,9 mm», «58,4 sau 58,5 mm» must not block the 58 mm buyer.
4. Third-party capsules: treat a reusable or third-party TASSIMO capsule (and decide for third-party Dolce Gusto) like P5 / P6: warn or unknown, with the quotes tassimo_only and nescafe_designed. Test: «Capsulă reîncărcabilă pentru Tassimo» must not fit.
5. Row counts: capsule_system should not count as missing a page that names a system the pack has no value for (iperEspresso, Bialetti, Senseo, Uno System, Firma): add the values or count them apart; water_filter: count only bean_to_cup machines (or teach machine_kind the 11 titles above). Republish.
6. Minor: Saeco Iperautomatica is bean-to-cup; tamping mat, keychain, puck screen magnet and AeroPress tamper out of the pf roles; one rule for a smaller tool (pf_range blocks, pf_tool_size warns); the general-shop note in the method text; make one coffee held-out set so line 9 can pass.

## Review network (2026-12-12, round 3)
Review agent, measured at HEAD d48f7b7 (network fixes in b965834 and 173a564; later commits touch other markets and docs) in a fresh `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit coffee, craft, bike and roles.json, uncommitted). The 9 shops were built cold at HEAD (28 s). Data folder: shops/n*, public/network/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (0 false fits; line 8 not met at HEAD; line 9 PASS).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 15 shop.json with pack `network`; 9 with raw rows and a build at HEAD (n02, n04-n07, n11, n13, n16, n17). |
| 2 | PASS | 5,909 built (= raw rows); all 9 shops 200+ (lowest n04 366). Top shop n07 18.3% of built. |
| 3 | PASS | HEAD rebuild publishable; 15 ports, shops_counted 5-9, products_should_have 165-810 (all 15 have 5+ shops and 100+ products); 12 non-null medians. public/network equals the HEAD rebuild (content equal; only `build_commit` 3ede8ce and `generated_at` differ). |
| 4 | PASS | market_gap, fit_funnel, value_sources pass their schemas, index.json passes public_index; feed_readiness not publishable (crawls under 100 product pages). Funnel: 1,115 fits, 240 warn, 929 block over 15 buyers. |
| 5 | PASS | 42 rules: physical 20, standard 9, practice 4, safety 3, list 3, identity 1. Practice rules only warn (engine BASIS map); cat_system and shield only warn; the 100 mm depth margin is `assumed` and only warns. |
| 6 | PASS | 42/42 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/network.json (38 quotes, 4-14 words). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,432 passed, 2 skipped (85 s). test_network_pack.py has 28 test functions, with the round 2 cases (Cat6A/Cat 6 page, power-pair conductor, roles outside the rack). test_unknown_twins.py has no network xfail and passes. |
| 8 | **FAIL** | All 9 shops have category_map, key_map, ai_reads in shops/<id>/ai/ (ai_reads pass schema/ai_reads.schema.json); the job folders there hold answers. A cold HEAD build, its jobs planned and compared by key with the stored answers: page reads 0 open (980 jobs, after carry), key_map 0 open, value_map 0 open, category 2 open in n13: «mobilier bucatarie» (2 kitchen cabinets) and «aparate de imprastiat si semanatori» (1 fertiliser spreader). Both are out of market and became role-less through the round 2 vetoes (kitchen cabinet is no rack), so the answers would be null, but the questions are open. |
| 9 | PASS | `measure.check --no-save`: n02 holdout 57/60, holdout_final 48/50; n05 holdout 51/60, holdout_final 42/43 (was 41/43; the round 2 false block g028 is gone); 0 false allows in each. Lost: n02 g007 false block (a 12U «530×400» wall rack blocks a 480 mm device; the golden case wants unknown), the rest «wrong». |
| 10 | PASS | Funnel scope 4,748 (3,618 no fit port + 1,130 checkable). Checkable roles: rack 344, switch 246, patch_cord 151, rack_accessory 69, network_cable 55, rj45_plug 45, rack_shelf 42, pdu 36, patch_panel 35, faceplate 23, keystone 21, cable_manager 20, rack_device 18, coupler 11, power_cord 9, plug_boot 5. Out of market inside checkable: about 25 (see roles below); real checkable about 1,105, plus network tools, fibre parts and cable fixing in «no fit port». Unknown-role share 19.6% (1,161 of 5,909). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 38 quotes with id, url, quote, rules, read; 4-14 words; 0 placeholder URLs. |
| block rule: 2 domains, 1 standard or maker | PASS | Every rule that can block has 2-4 domains with a maker sheet or a standard page (IEC webstore, ASTM); the 4 new twins reuse the sources of their main rule. cat_system and shield (1 domain) only warn. |
| URLs live + quote on page | PASS | Plain GET of all 38 quotes today: 37 pages answer 200, ASTM answers 403 (bot block; its rules keep 2 other domains). 29 quotes found verbatim in the HTML; the 9 in 3 maker PDFs read with a raw text pass: 6 verbatim, 3 Leviton quotes with all or all but one word (kerning splits words; round 2 found them verbatim). |
| decisions.md | PASS | P1-P13, round 1 rule table, a «Review round 2 fixes» part (4 twins, conductor, role vetoes, the open AWG-range sentence). |
| terms.md | PASS | Unchanged since round 2 (55 terms with «seen in», 2+ shops each). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 15 buyers with 15 sources, pair_slots 7 rows, known_gaps 9 (now with the «no fit port» note and the AWG-range sentence), open_questions 5; rounds 0. |
| tolerances | PASS | The 100 mm depth margin is `assumed` and only warns; a device as deep as the rack blocks (physical). |

### Risks
- **False fits: none.** I read all 1,115 fit verdicts (546 products), grouped by buyer and role. Device buyers (187 and 59): every rack has units, 19″, load and an outside depth 100+ mm over the device on the page (code check, 0 exceptions), the floor buyer only floor racks; 16 shelves fit the 2U device buyer by load. Rack buyers (30 and 13): every device, shelf, fan or PDU has a depth or a page list of rack depths. «Cerută Cat6A» buyer (44): every product says Cat6A, Cat7 or Cat8. LSZH buyer (106): every cable and cord says LSZH; plugs, keystones and panels fit by category only (no jacket). Plug buyer (7 cables): each has AWG 23 or 24 and a diameter of 5.6-6.9 mm. C14 cord buyer (3): C13-C14 on the page. PDU buyers (87 and 84): outlets and count on the page for the 4 and 12 PDUs.
- **Doubtful fits (missing value on a warn rule), 6 products, 16 verdicts:** no category: «Patchcord UTP, material CCA» (page has no category) fits the Cat6 UTP and the Cat5e stranded buyers with only «neecranat (UTP), ca instalația ta»; the Cat6A/Cat 6 conflict patch cord fits 4 cable buyers; «Cablu UTP de Exterior, CAT 6E» fits 2. No shield: a Cat7 outdoor cable, a 10 cm Cat6 cord and an IP68 coupler («UTP/FTP») fit 3-4 buyers. cat_system and shield warn, so the worst true verdict is a warning, but the buyer gave the value and the message never says the category is unknown.
- Doubtful (meaning, as in round 2): the PDU buyers get 87 and 84 fits, only 4 and 12 of them PDUs (shelves, blank panels, switches, KVM consoles, a fibre patch panel fit by width and units). The 2U device buyer («caut un rack») gets 16 shelves judged only by load; a shelf «pentru rack 19″ cu adâncime de gabarit de 450 mm» fits the 450 mm device. CCA cables fit the Cat6 buyers (a known gap: no CCA rule).
- Blocks from a missing value: none. All 929 blocks and 240 warnings name the product value (depth, page rack-depth list, width, units, load, category, PVC jacket, outlet type and count, cord ends).
- Values: 187 AI values in the HEAD export; a code check finds all 187 quotes in the product's page text. Spot check of 20 (seed 20261212): 20 right (tray depths «Tava Rack 1U 350 mm», «stranded conductor», «cupru masiv 0.48 mm», «Adancime: 450 mm», «diametru exterior 6.8 ± 0.30 mm», «1U»). Extra look at risky reads: a blank keystone panel read Cat6A from its page, a patch cord with «Conductor: 0.14 mm cupru solid» (the page's own figure).
- Missed read (no false verdict): the keystone page «compatibil cu fire de 23 până la 26 AWG» still gives no AWG range: the description scope gives the clause away, and with `awg` missing the export marks `awg_range` not applicable, so the page-read job asks only `awg`. The keystone now gives «Nu știm» to the AWG buyers, but the message says «pagina nu scrie» while the page does.
- Roles (0 fits from them, but counted in scope and rows): n13 has 6 wooden or steel home shelves of a furniture brand as rack_shelf, a trailer socket as rj45_plug, a car navigation frame as faceplate and a milking-machine rubber sleeve as plug_boot; n11 has 3 building wires (MYF 1,5 / MYF 4 / FY 4 mm) as network_cable, 2 household extension leads as pdu and a twin coax + power cable as power_cord; n07 has a Wi-Fi smart plug as pdu, 3 light-switch frames as faceplate and 2 alarm-panel cabinets «Cabinet metalic 288 x 298 x 78 mm» as rack (round 2 fix 4 not complete); n16 a 120 mm PC fan and a lighting rail as rack_accessory; short Cat6A patch cables (0,3-3 m) as network_cable; 3 combined «Cat5e+2×0.75» cables as power_cord.
- Shop name or domain in git or public files: none. All domains, domain stems and shop names of every shops/*/shop.json (479 terms) against every file in git HEAD: 8 hits, all common words or a machine maker already accepted (round 2 coffee); the 9 network shop names (each equal to its domain stem) are in no HEAD file and in no public/network file.
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85% from one shop: none (top shop at most 61% of a row's should-have and 63% of its missing). One shop over 50% of products: no (18.3%).
- No POST in portmatch/; AI reads in session mode; no paid API call. Robots recorded in the crawls (round 1).

### Round-2 fixes re-checked
1. Unknown twins: done. cat_unknown, awg_unknown, cable_awg_unknown, pdu_count_unknown exist with tests. The Cat6A/Cat 6 patch cord gives «Nu știm» to the «cerută Cat6A» buyer; the two camera RJ45 plugs give «Nu știm» to the 26 AWG buyer; the keystone gives «Nu știm» to the 4 AWG buyers; the 10 cm cord gives «Nu știm» to the plug buyer.
2. Reads: half done. The power-pair line no longer sets the conductor (the combined Cat5e cable is solid); the «23 până la 26 AWG» sentence is still not read (in known_gaps as open, generic code).
3. Method text: not done in fit_funnel; known_gaps.json now says it.
4. Roles: partly done. Hubcaps, smart thermostats and kitchen cabinets left the rack roles; the alarm-panel cabinets, home shelves and the items above did not. The PDU-buyer question is not decided.

### Fixes needed (most important first)
1. Line 8: answer the 2 open n13 category questions («mobilier bucatarie», «aparate de imprastiat si semanatori») and copy the answer to shops/n13/ai/.
2. A missing category or shield on a product, when the buyer gave his system category or shield, should give a «nu știm» part (as the twins do for block rules), so «Patchcord UTP, material CCA» does not show «Se potrivește» to a Cat6 installation. Test: that title with no category against the Cat6 UTP buyer gives no fit.
3. Roles: n13 home shelves out of rack_shelf, building wire (MYF, FY) out of network_cable, household extension leads and smart plugs out of pdu, light-switch frames, car frames, trailer sockets and milking sleeves out of the network roles, «Cabinet metalic 288 x 298 x 78 mm» out of rack, short patch cables to patch_cord, combined data+power cables out of power_cord.
4. Read the AWG range of «compatibil cu fire de 23 până la 26 AWG» (or ask awg_range in the page-read job when awg is missing too), and fix the «pagina nu scrie» message for that case.
5. Say in the fit_funnel method text that most «no fit port» products are outside the market; decide whether the PDU buyers and the «caut un rack» device buyer should see non-PDU parts and shelves.
6. Minor: rounds.json has 0 rounds.

## Review bike (2026-12-12, round 3)
Review agent, measured at HEAD 359839d (bike round 4 in b5a52ce; 359839d touches only docs) in a fresh `git archive` copy of HEAD with its own store, cache, build, rows and publish folders in scratch (other agents edit coffee, craft, network, portmatch/ai and roles.json, uncommitted). The 12 shops were built cold at HEAD (22 s). Data folder: shops/b*, public/bike/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **PASS with line 9 OPEN** (0 false fits; 0 false blocks; line 8 met at HEAD).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 17 shop.json with pack `bike`; 12 with raw rows and a cold build at HEAD (b01-b03, b05, b06, b08, b09, b12-b16). b04, b07, b10, b11, b17 have no raw rows. |
| 2 | PASS | 5,590 built; all 12 shops 200+ (lowest b13 262). Top shop b09: 12.0% of built, 21.1% of the products in scope. |
| 3 | PASS | HEAD rebuild publishable; 5 ports (spindle 124, tube_width_mm 137, bsd 473, speeds 108, valve 141 products_should_have), shops_counted 12 each; 5 non-null medians (57.8, 43.8, 24.0, 17.1, 0.0; spindle median from 6 shops with 5+ products, the others 8-11). Headline 25.5% of 983 pairs missing (round 2: 25.3%). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index written and schema-checked by `market.publish`. public/bike equals the HEAD rebuild: all 4 files equal after `generated_at` and `build_commit` are left out. feed_readiness not publishable (crawls under 100 product pages). Funnel: 121 fits, 157 warn, 867 block over 13 buyers. |
| 5 | PASS | 28 rules: physical 9, standard 5, practice 14. Practice rules only warn or give unknown. New in round 4: `aliases` {92: 89.5} on `bb_width` (engine-generic key, engine.js reads `r.aliases`); 5 «both missing» first cases (unknown). The 100 mm `tube_bsd` threshold is now explained in decisions.md (R4-6): it only turns near BSD differences into unknown; the block itself has the Park Tool and Schwalbe match quotes. |
| 6 | PASS | 28/28 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/bike.json (69 quotes, 4-14 words, all fields set). decisions.md P10, P14, R2-2 now name the live ids (round 2 fix 6 done). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,434 passed, 2 skipped, 0 xfail, 0 xpass (133 s). test_bike_pack.py has 29 test functions (round 4 rows 301-314: size table, «K935 - 622», «47-622,», three French sizes, two diameters, BB-MT800-PA «Latime 89.5 mm» vs BB92, both-missing messages). XFAIL_PACKS in test_unknown_twins.py is empty (stale bike entry gone). test_no_shop_data and the generic-engine test pass. |
| 8 | PASS | All 12 shops have category_map, key_map, ai_reads in shops/<id>/ai/ (all answers backend `agent`: 12 + 12 + 448 reads). On copies of the cold builds I ran `ai.ai ask` (session mode) and compared the job keys with the stored answers: category 1,596 categories asked, 0 not covered; key_map 60 keys, 0 not covered; value_map 0 jobs; page read 319 jobs planned, all answered by key, 0 to ask after carry. Every job folder in store/shops/b*/data/ai_* has its answer file. Round 2 fix 1 done. |
| 9 | OPEN | `measure.check b09 --no-save`: build hit, no held-out set, products 672, role known 32.0%, port fill 90.0%, «OPEN», exit 3. No bike shop has a golden folder. |
| 10 | PASS | Funnel scope 1,017 (148 no fit port + 869 checkable). I read all 1,017 titles: all bicycle parts (tyres 332, tubes 137, brake pads 128, chains 71, bottom brackets 64, cranksets 60, rotors 46, handlebars 43, stems 41, cassettes 37, seatposts 34, freewheels 17, tyre + tube sets 4, tubulars 3). Real scope about 1,016 (one pad «Miles MI-MET-26V» is unclear); margin about 16 over 1,000. About 12 «Angrenaj ... 44T» items look like single chainrings in bike_crankset (spindle port only, 0 fits). Unknown-role share 81.8% (4,573 of 5,590). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 69 quotes with id, url, quote, rules, read; 4-14 words. |
| URLs live + quote on page | PASS | Plain GET today of the 2 pages behind the round 4 change: Park Tool BB standards (200; park_pf41_names and park_bb_width found, tags and whitespace folded) and Schwalbe road technology (200; schwalbe_width_1mm found). The other quotes were checked live in round 2 and are unchanged. |
| block rule: 2 domains, 1 standard or maker | PASS | Unchanged since round 2: tyre_bsd 3 domains, tube_bsd 2, tube_valve 4, chain_speed 2, freehub 3, rotor_mount 2, bb_shell 2, bb_width 2, bb_spindle 2, seatpost_diameter 2, handlebar_clamp 2, stem_bar_clamp 2, stem_steerer 2. |
| decisions.md | PASS | Round 4 table R4-1 to R4-6 with files and quote ids, and the 100 mm paragraph. Weak: R4-2 says «Shimano sells one press-fit bottom bracket for 89,5 and 92 mm shells» with no quote; park_pf41_names lists BB89.5 and BB92 (and BB86, BB107 ...) as names of the PF41 bore standard, not as one width. |
| terms.md | PASS | Unchanged except the «ax 24 mm» row, recounted to 3 shops (round 2 fix 6 done). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 13 buyers with sources; known_gaps not empty; open_questions 12; rounds 0 and pair_slots 0 rows (as rounds 1 and 2). |
| tolerances | PASS (weak) | No tolerance field; the `tube_bsd` 100 mm threshold is explained (see line 5). |

### Risks
- **False fits: none.** Population: 121 fit verdicts on 121 products, all read with their values, value sources and page text: tyres 31 (road 28 mm 19, 27.5" 57 mm 8, 29" 57 mm 4), tubes 5, rotors 11, chains 21, cassette 1, handlebars 18, stems 18, seatposts 16. Every tyre fit has the buyer's BSD and a width within 1 mm; every tube fit has the BSD, a width range that holds the buyer's width and a valve that passes; every stem fit has 31,8 mm and 1 1/8" on its page (8 steerers from AI reads, quote «Pentru gat furca: 1.1/8"» on the page); rotors name 6 bolts or Center Lock and the size on the page.
- **False blocks: none.** I read every block of bottom brackets (87), cranksets (4), seatposts (14), stems (12) and the bar (1), and grouped the other 749 (tyres and sets 497, tubes 138, chains 94, cassettes 12, rotors 8) by text: every block names a product value from the page (BSA vs press fit, 68 vs 73 mm «Pentru cadre de 68 mm», 24 mm Hollowtech II vs DUB, a 30,9 mm post in a 27,2 mm tube, a 25,4 mm stem for a 31,8 mm bar). BSD values of all 358 tyres and tubes with a BSD agree with the ETRTO or inch size in the title.
- Blocks from a missing value: none (code check of the 867 blocks: the value the text names is set on the product in 920 of 920 rule parts).
- Round 2 false block gone: «Butuc pedalier Shimano Deore XT BB-MT800-PA, Press Fit» («Latime 89.5 mm») gives «Nu știm» to the BB92 buyer (shell and spindle not on the page) and still blocks the BSA 73 mm buyer (right).
- **Lost reads (safe, unknown, not a gate):** 30 of 209 tyres with an ETRTO size in the title now have no width. The size-table veto is right for «Ruban 29, 54-622» (a 65/58/54 table) but also catches pages with one size: «Contact Speed 28, 28-622, 700x28C», «700x23C (23-622)», «28x1.75 (47-622)», and the French-size veto catches «700x35C (37-622)» and «700x40C (42-622)», where the ETRTO and the French size are the same tyre. With the width, «Contact Speed 28, 28-622» would fit the 28 mm road buyer. Fits went from 123 to 121 (seatposts 17 to 16: the two-diameter post, round 2 doubtful; chains 22 to 21). The «Nu știm» text then says «pagina nu scrie lățimea anvelopei» though the page writes it; the same for «Zoom Tija de sa SP-D215» («pagina nu scrie diametrul» while it writes 27.2 and 31.6). The 49 verdicts that use «pagina scrie valori diferite pentru aceeași măsură» show the right text exists.
- Weak source (0 fits today): `bb_width` aliases 92 to 89,5, so a «92 mm» and an «89,5 mm» bottom bracket match. True for PF41 MTB shells in practice, but no quote says one bottom bracket fits both widths (see decisions.md above).
- Doubtful (as round 2): «25/35-622 AV - Mitas» still has no width range (the page also writes «700x25/38 C»); unknown with «pagina nu scrie».
- Text: no empty value, `{`, `null` or `None` in any of the 11,297 verdict texts (round 2 fix 5 done; `tube_width` missing_host now prints the page range).
- AI reads: 68 AI values (90 in round 2; part of the values now come from the page). A code check finds all 68 quotes in the product's text (46 «quoted», 22 «checked»). Spot check of 20 (seed 20261212): 20 right (ETRTO ranges «cu lățimi între 40-622 și 47-622» → 40-47, «50-62/406», «44/62-194/222» → 44-62 with the BSD left unknown, «(ETRTO 254 mm)», «Pentru gat furca 1.1/8"» → 28,6, «Prindere pe butuc: casetă HG», «Tip Ax Pedalier: Hollowtech (24mm)», «Subcategorie: Octalink», «Tip instalare - BSA»). Narrow but right: «(32-630)» → 32-32.
- Shop name or domain in git HEAD or public/bike: none. The 17 domains, names and domain stems of shops/b*/shop.json (34 terms) against every file in git HEAD and public/bike: 0 hits; likely house brands checked with whole-word search: 0 hits (one «Freeride» in test_bike_pack.py is a Schwalbe tube model name). No URL in public/bike.
- Port row under 3 shops / median under 5 / min or max: none (rows 12 shops; medians from 6-11 shops; «min»/«max» only as method thresholds). Pooled count over 85% from one shop: none (top shop 19.4-37.6% of a row's should-have, at most 72.7% of a row's missing: valve). One shop over 50% of products: no (12.0%).
- No POST in portmatch/; all AI answers from the session backend; no paid API call. Robots recorded in the crawls (round 1).

### Round-2 fixes re-checked
1. Line 8: done (0 open questions at HEAD, see line 8).
2. bb_width: done. BB-MT800-PA does not block the BB92 buyer; test row 308. Source weak (see risks).
3. Tyre width: done for the wrong values (Ruban 29 54-622 no longer 65, «K935 - 622 - 35mm» no longer 935, Cross King 26 and Contact Speed 26 no longer from a table; width range 10-139 mm). The title size is not preferred, so 30 tyres lose a width (see risks).
4. Two diameters: done («27.2 mm, 31.6 mm» gives unknown to both seatpost buyers); message text wrong (see risks).
5. Empty «Nu știm» values: done (0 in 11,297 texts).
6. Minor: done (XFAIL_PACKS empty, decisions.md ids, 100 mm paragraph, «ax 24 mm» 3 shops), except the held-out set.

### Fixes needed (most important first; none blocks PASS)
1. Line 9: make one bike held-out set (golden folder) so the gate can run.
2. Tyre width: when the title has one ETRTO size, keep it unless the page text writes a different width for this product; treat «700xNNC (WW-622)» as one size, not two (French width and ETRTO width differ by design). Test: «Contact Speed 28, 28-622, 700x28C» and «700x35C (37-622)» keep 28 and 37.
3. Messages: when a size-table or two-value veto drops a value, say «pagina scrie mai multe mărimi» (as the conflict text does), not «pagina nu scrie».
4. bb_width alias: add a maker quote that one PF41 MTB bottom bracket fits 89,5 and 92 mm shells (Shimano or SRAM sheet), or make 89,5 vs 92 «nu știm» instead of a fit.
5. Minor: single chainrings («Angrenaj ... 44T») out of bike_crankset; rounds.json and pair_slots.json have 0 rows.

## Review aquarium (2026-12-12, round 2)
Review agent, measured at HEAD a703f68 in a fresh `git archive` copy of HEAD with its own store, cache, build, rows and publish folders in scratch (other agents edit coffee, craft, network, uncommitted). The 13 shops were built cold at HEAD. Data folder: shops/q*, public/aquarium/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (6 false fits on 3 products; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 20 shop.json with pack `aquarium`; 13 with raw rows and a cold build at HEAD (q01-q05, q07, q09, q12, q14, q15, q17, q19, q20). |
| 2 | PASS | 5,008 built from 6,270 raw rows (round 2 vetoes take the rest out); 9 shops with 200+ (q01 960, q07 687, q03 525, q09 490, q02 489, q20 466, q15 398, q14 311, q04 211). Top shop 19.2% of built. |
| 3 | PASS | HEAD rebuild publishable; 5 ports (rated_tank_l 613, rated_tank_max_l 613, water_type 1,401, light_tank_cm 198, hose_mm 157 products_should_have), shops_counted 10-13; 5 non-null medians (94.5, 81.9, 71.5, 60.0, 74.5). Headline 70.0% of 2,982 pairs missing (round 1: 76.6% of 3,311). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index written and schema-checked by `market.publish`. public/aquarium (stamped a6849c9) equals the HEAD rebuild: all 4 files equal after `generated_at` and `build_commit` are left out. Funnel: 5 buyers, 1,066 fits, 711 warn, 669 block. |
| 5 | PASS | 14 rules: standard 1, physical 1, list 7, practice 5. Practice rules only warn or give unknown; list rules block only with the page quote. New since round 1: rated_volume_missing, heater_volume_missing, water_type_missing, light_tank_missing (unknown twins), rated_volume_min. |
| 6 | PASS | 14/14 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/aquarium.json (16 quotes, 4-14 words, all fields set). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,438 passed, 1 skipped (155 s). test_aquarium_pack.py exists; test_no_shop_data and the generic-engine test pass. |
| 8 | PASS | `ai.ai uncovered --market aquarium --fresh` on the cold HEAD builds: 0 questions no stored answer covers (13 built shops; 7 shops have no raw rows). All 13 shops have category_map, key_map, ai_reads in shops/<id>/ai/; every store ai_* folder has its answers file. |
| 9 | OPEN | `measure.check q01 --no-save`: build hit, no held-out set, products 960, role known 65.7%, port fill 43.9%, «OPEN». No aquarium shop has a golden folder. |
| 10 | PASS | Funnel scope 2,436 (681 no fit port + 1,755 checkable). Real scope about 2,250: pond_pump (106) and pond_filter (72) are pond gear, not aquarium gear (0 checks now), and a few garden items are in aquarium roles. Unknown-role share 51.4% (2,572 of 5,008). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 16 quotes with id, url, quote, rules, read; 4-14 words. |
| URLs live + quote on page | PASS | Plain GET today of all 16 quotes (JBL 4 pages, EHEIM 2, AQUAEL 2, Seachem FAQ, de.wikipedia Gasflasche): 16 of 16 pages answer 200 and hold the quote (tags, case, diacritics and whitespace folded). |
| block rule: 2 domains, 1 standard or maker | PASS | co2_thread (JBL + de.wikipedia DIN 477), hose_size (EHEIM + JBL), rated_volume_max (EHEIM + JBL), rated_volume_upto (EHEIM + JBL; round 1 fix 4 done), water_type (Seachem + EHEIM). The twins and filter_part_model give only unknown. |
| decisions.md | PASS | Principles, v1 rules, round 2 table, «Review round 1 fixes» and «Twins round» sections with rule ids. |
| terms.md | PASS | 55 rows with «seen in». Own count over the raw rows of the 13 shops (title, categories, spec, facts; diacritics folded): 52 rows in 2+ shops. Wrong counts: «M10x1,25» says 13 shops (own count 1), «adaptor CO2» says 0 (the bare word matches in all shops; the full adaptor form in none). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 5 buyers; known_gaps 11; open_questions 7; rounds.json has thresholds but no round; pair_slots 0 rows. |
| tolerances | PASS | 1 tolerance (heater_power, practice, warn only, quote id). |

### Risks
- **False fits (most important): 6 verdicts on 3 products, in 1,066 (all read, grouped by product: 445 products).**
  - A canister filter page (the smaller of two models) holds a sentence about the larger model: «Pentru acvarii mai mari, de până la 120 l, alege ...». The AI read takes 120 l as its rated_tank_max_l. Its own spec row «Volum acvariu recomandat: până la 80 l» and the text «până la cam 80 l» are not read. It fits the 112 l buyer. The same spec key is mapped, but in that shop its «până la N l» values do not parse (5 products have the spec row and no page value).
  - An LED lamp page writes «pentru acvarii intre 35-450cm» (a typo: the lamp is 35 cm and extends to 45 cm, both on the page). light_tank_cm = 35-450 fits the 60, 80, 120 and 150 cm buyers (4).
  - A cascade filter with «80 - 140l» in the title and «pentru acvariu max 45L» on the page: the range wins and the conflict is not seen. It fits the 112 l buyer.
- Doubtful (not counted):
  - An internal filter with the spec «60–120 l» gets only the max 120 (AI read), so the 25 l marine buyer gets «fits» where a below-min warn is due.
  - Large gear fits small tanks on an «up to» value only: chillers and heater-chillers for 500-2,000 l and 1,000 l canister filters «fit» the 25 l marine tank. rated_volume_min is practice and needs a minimum on the page.
  - A thermo filter «250» is read as 100 l (safe side).
  - Wrong roles with harmless fits: a CO2 drop checker and a filter conditioner as plant_fertilizer; a precision scale as water_test.
- Every other fit is right: water_type quotes, hose 12/16 mm, light lengths, CO2 threads, rated volumes. Every gear fit (468) has a rated volume; a gear product with no rated volume gives unknown (round 1 fix 1 holds).
- Blocks: 669, all read by kind: 438 over the page maximum (quote shown), 189 water type (quote shown), 36 hose pair, 6 CO2 thread. Each names a product value or a page quote: 0 blocks from a missing value.
- AI reads: 528 ai_read values; each carries a check mark (checked or quoted) and its quote is in the crawled row (81 differ only in the spec «key: value» and line joins; 2 checked by hand). 20 random reads checked against the row text: 20 right.
- Roles: sample of 20 (seed 20261212): 19 right; 1 wrong (an agricultural foliar fertilizer as plant_fertilizer); 1 pond aerator as air_pump. Garden items in aquarium roles: a drill as aquarium_cleaning, an irrigation timer, a hose reel and a garden hose tee as aquarium_hose (0 fits). The round 1 role errors (pet food, cat litter, dishwasher, terrarium lamp, pet bowl) are gone.
- Privacy: 5 rows, each from 10-13 shops; top shop 28.8-32.3% of products_should_have; every median from 5+ shops; no min or max key. No shop domain stem of q01-q20 in git HEAD or in public/aquarium (only a common Romanian word for an aquarium keeper, as in round 1). One shop over 50% of products: no (19.2%).
- Data unchanged since round 1 (6,270 raw rows); robots recorded; no POST; no paid API call (AI reads `claude-desktop-agent`).

### Round 1 fixes re-checked
1. Gear with no rated volume gives unknown: done (0 of 468 gear fits lack a rated volume; «până la maximum 250 L» read, a 250 l filter blocks the 400 l buyer). Not done: a page with two different maxima (the cascade filter above).
2. Role vetoes: done for pet, household and terrarium items; pond gear moved to pond roles (no checks), but still counted in scope.
3. «seen in» in terms.md: done (2 rows with wrong counts).
4. rated_volume_upto: done (EHEIM + JBL).
5. Held-out set: not done.

### Fixes needed (most important first)
1. Value conflicts: when the title or spec and the page text give different rated volumes for the same product («80 - 140l» vs «max 45L»), give unknown. Do not take an «up to» value from a sentence that names another model («alege ...»). Read the spec row «Volum acvariu recomandat: până la 80 l» (and «60–120 l» as min and max). Tests first.
2. light_tank_cm: a lamp range whose top is over about 3 times the lamp length or over 300 cm (a typo like «35-450cm») gives unknown; or prefer the lamp's own length and «extindere maxima» value.
3. Scope: count pond_pump and pond_filter as outside the market (or say so in the method text), and keep garden tools, irrigation timers and garden hoses out of aquarium roles.
4. terms.md: fix the «M10x1,25» and «adaptor CO2» counts.
5. Make one aquarium held-out set so line 9 can pass.

## Review 3dprint (2026-12-12, round 2)
Review agent, measured at HEAD a703f68 (same HEAD copy, store and cache as the aquarium review). The 11 shops were built cold at HEAD. Data folder: shops/p*, public/3dprint/. Verdict: **FAIL** (49 false fits; line 9 OPEN).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 14 shop.json with pack `3dprint`; 11 with raw rows and a cold build at HEAD (p01-p03, p07-p14; p13 is new). p04-p06 have no raw rows. |
| 2 | PASS | 6,623 built (6,642 raw rows); all 11 shops 200+ (lowest p02 401). Top shop p08: 18.8% of built. |
| 3 | PASS | HEAD rebuild publishable; 6 ports (abrasive, bed_temp_c, print_temp_c, material 2,055 each, filament_dia_mm 2,295, resin_nm 129 products_should_have); 5 ports with shops_counted 8, resin_nm 4; 5 non-null medians (89.7, 87.3, 70.6, 13.9, 3.4; resin_nm null). Headline 50.5% of 10,644 pairs missing (round 1: 47.5% of 9,909). |
| 4 | PASS | All 4 files written and schema-checked. public/3dprint equals the HEAD rebuild after `generated_at` and `build_commit` are left out. Its stamps are older than b965834: market_gap and value_sources 023b681 (2026-12-11 13:13Z), fit_funnel 3ede8ce (18:18Z). So public/3dprint was not republished after b965834 (or the stable write kept the stamps); its content is still the HEAD content. Funnel: 6 buyers, 2,327 fits, 453 warn, 4,570 block. |
| 5 | PASS | 12 rules: standard 1, physical 1, list 4, practice 6. bed_temperature and min_nozzle_diameter are now practice (warn); round 1 fix 4 done. |
| 6 | PASS | 12/12 rules have an evidence_id; every id is in evidence/3dprint.json (19 quotes, 3-13 words, all fields set). |
| 7 | PASS | Same run: 1,438 passed, 1 skipped. test_3dprint_pack.py exists; generic-engine and no-shop-data tests pass. |
| 8 | PASS | `ai.ai uncovered --market 3dprint --fresh`: 0 uncovered questions (11 built shops). All 11 shops have the 3 AI files; every store ai_* folder has its answers file. |
| 9 | OPEN | `measure.check p08 --no-save`: build hit, no held-out set, products 1,244, role known 86.3%, port fill 40.8%, «OPEN». No 3dprint shop has a golden folder. |
| 10 | PASS | Funnel scope 3,874 (1,450 no fit port + 2,424 checkable). Real scope about 3,300: scanner_3d (100) and pen_3d (7) are out of the market by decision, and about 470 printer_part titles are general electronics (sensors, buttons, DC jacks, Dupont wires, potentiometers) from 3 electronics shops. Unknown-role share 41.5% (2,749 of 6,623). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 19 quotes with id, url, quote, rules, read; 3-13 words. |
| URLs live + quote on page | PASS | Plain GET today of all 19 quotes (Prusa help 7 pages, UltiMaker S5, Wikipedia FFF and stereolithography, Creality K2 nozzle kit): 19 of 19 pages answer 200 and hold the quote (folded). |
| block rule: 2 domains, 1 standard or maker | PASS | filament_diameter (Prusa + UltiMaker), print_technology (Wikipedia + Prusa), nozzle_temperature (Prusa + UltiMaker), hardened_required (Prusa + Wikipedia). bed_temperature and min_nozzle_diameter now warn only. |
| decisions.md | PASS | Principles, v1 rules, round 2 table, «Review round 1 fixes» and «Twins round» sections. |
| terms.md | PASS | 61 rows with «seen in». Own count (same method): 61 of 61 in 2+ shops («MK10, MK7» 5 shops, «print core» 2). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 6 buyers; known_gaps 13; open_questions 9 (one asks which round 2 materials need an enclosure: PEI, PPSU, PPS, PPA); rounds.json has thresholds but no round; pair_slots 0 rows. |
| tolerances | PASS | No tolerance field. |

### Risks
- **False fits (most important): 49 verdicts.** I read all 20 nozzle fits, all 105 resin fits, a sample of 301 fit verdicts stratified by buyer and role (seed 20261212), and all 203 fit lines whose value comes from an AI read.
  - 43 verdicts on 29 products: high-temperature filaments (PEI 22, PEEK/PEKK 8, PPSU 6, PPA 4, PPS 3) fit the V6 brass buyer and the Nextruder buyer. Neither buyer gives a hotend maximum, and these pages give no print temperature, so only diameter and technology are checked. A V6 brass hotend or a stock Nextruder cannot print PEEK or PEI (350-450 °C on the pages that write it). The enclosure set also leaves out PEI and PPSU (open question).
  - 2 verdicts: one shop's pages drop the spec labels; a bare «210–230 °C» line on a PPSU page is read as the print temperature, so it fits the 240 °C and 300 °C buyers.
  - 2 verdicts: two wood filaments with «Recomandam folosirea unei duze de 0.5 mm minim» on the page have no min_nozzle_mm and fit the 0,25 mm buyer.
  - 2 verdicts: two carbon-fibre PLA pages («armat cu fibră de carbon», «insertie de fibra de carbon») have no abrasive value and fit the 0,25 mm buyer. The same 2 products fit the 300 °C buyer (doubtful: the abrasive twin should give unknown).
- Doubtful (lost reads on warn rules): ABS, ASA and PETG pages with «Temperatura suportului: 70 – 90 ° C» not read fit the 60 °C bed buyer; wood filaments with no minimum nozzle fit the 0,25 mm buyer.
- Right: no 2,85 mm filament sold as 1,75 mm (one «3,0 mm» noise line only); every CF and GF filament with abrasive = yes fits only the hardened buyer; a sparkle PLA gets warn on 0,25 mm; every nozzle fit has a family that matches; every print_resin fit is a 405 nm or «both» resin.
- Blocks: 4,570 (4,815 block reasons), all read by kind: technology 2,940, diameter 1,800, nozzle temperature 59 (quote shown, for example ABS «250 – 265°C» on the 240 °C buyer), brass nozzle 15 (quote shown). Each names a product value or a quote: 0 blocks from a missing value. 25 blocks on products with an inferred value come from the role or the diameter, not from the inferred value.
- AI reads: 452 ai_read values; each quote is in the crawled row (3 differ only in line joins). 20 random reads checked: 20 right (one quote has a broken character «190a??210», value 190-210 right).
- Roles: sample of 20 (seed 20261212): 17 right; 3 wrong (a DC jack module and a touch sensor as printer_part; an MK8 0,5 mm nozzle as printer_3d). About 20 printer_3d titles are filaments, nozzles or parts (lost checks, safe). 129 of 129 print_resin titles are resins (round 1 fix 2 holds).
- Inferred values (rule `family`, 51): the «Nu știm» text still says «pagina scrie temperatura de printare («...»)» with a quote from a sibling product page (round 1 fix 6 not done; 0 blocks from it).
- Privacy: 6 rows, 4-8 shops each (resin_nm 4 shops, median null); top shop 31.5% (resin_nm 47.3%) of products_should_have; medians from 5+ shops; no min or max key. No shop domain stem of p01-p14 in git HEAD or in public/3dprint; no house brand in git HEAD. One shop over 50%: no (18.8%).
- Robots recorded (p13 crawl.json too); no POST; no paid API call.

### Round 1 fixes re-checked
1. Nozzle family and diameter: done. 0 nozzle fits without a family; the 2,85 mm buyer gets 60 block and 34 unknown on 94 nozzles, 0 fits.
2. print_resin roles: done (129 of 129 are resins; rosin, silicone, cleaners, filters and category pages gone).
3. min_nozzle_mm and bed_temp_c patterns: done (0 values of 1,75 or 2,85; min_nozzle values 0.1-0.8; 0 bed_temp_c over 130 °C).
4. bed_temperature and min_nozzle_diameter: done (practice, warn).
5. «seen in» in terms.md: done.
6. Inferred quote text and held-out set: not done.

### Fixes needed (most important first)
1. High-temperature filaments: when the buyer gives no hotend maximum and the filament is PEI, PEEK, PEKK, PPSU, PPS or PPA (or its page gives a print temperature over about 300 °C), give unknown, not fit. Or give the V6 brass and Nextruder buyers their hotend maximum from a maker page. Test first.
2. Do not read a bare, label-less «NNN–NNN °C» line as the print temperature in the shop whose pages drop the spec labels.
3. Read «duze de 0.5 mm minim» (and «duză de minim 0,5 mm») as min_nozzle_mm.
4. Read «armat cu fibră de carbon», «insertie de fibra de carbon» (and the glass-fibre forms) as abrasive = yes.
5. Read «Temperatura suportului: 70 – 90 ° C» as bed_temp_c.
6. Keep general electronics (sensors, buttons, jacks, wires, potentiometers) out of printer_part; filaments and nozzles out of printer_3d.
7. Show an inferred value's quote as from a sibling product; republish public/3dprint so its stamps match HEAD; make one 3dprint held-out set so line 9 can pass.

## Review network (2026-12-12, round 4)
Review agent, measured at HEAD 4a3e50c (network round 4) in a fresh `git archive` copy of HEAD with its own store, cache, build, rows and publish folders in scratch (other agents edit craft and bike, uncommitted). The 9 shops were built cold at HEAD (61 s). Data folder: shops/n*, public/network/. Tests and checks with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (1 false fit; all 10 lines pass; line 9 PASS).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 15 shop.json with pack `network`; 9 with raw rows and a cold build at HEAD (n02, n04-n07, n11, n13, n16, n17). |
| 2 | PASS | 5,909 built (n02 482, n04 366, n05 1,048, n06 1,000, n07 1,082, n11 497, n13 478, n16 479, n17 477); all 9 shops 200+. Top shop n07 18.3%. |
| 3 | PASS | HEAD rebuild publishable; 15 ports, shops_counted 5-9, products_should_have 163-798 (all 15 have 5+ shops and 100+ products); 12 non-null medians. Headline 46.7% of 5,373 pairs (round 3: 47.5% of 5,445). public/network equals the HEAD rebuild: all 4 files equal after `generated_at` and `build_commit` are left out. |
| 4 | PASS | market_gap, fit_funnel, value_sources, index written and schema-checked by `market.publish`; feed_readiness not publishable (crawls under 100 product pages). Funnel: 956 fits, 243 warn, 1,307 block over 15 buyers (round 3: 1,115 / 240 / 929; the change is pdu_wanted, see risks). |
| 5 | PASS | 43 rule files (40 + 3 new): physical 21, standard 11, practice 4, safety 3, list 3, identity 1. Practice rules only warn (engine BASIS map: practice and premise -> warn). New: `cat_sys_unknown` and `shield_unknown` give only «Nu știm»; `pdu_wanted` blocks (basis physical: a part with no outlets powers no device). |
| 6 | PASS | 43/43 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/network.json (38 quotes, 4-14 words, all fields set). pdu_wanted cites 2 maker sheets on 2 domains. |
| 7 | PASS | `pytest -q tests` at HEAD: 1,475 passed, 2 skipped. (One failure in my first run, test_no_shop_data, came from my own scratch `x/public` folder inside the copy; the test passes with it moved out.) test_network_pack.py has 32 test functions, with the round 3 cases. |
| 8 | PASS | `ai.ai uncovered --market network --fresh` in the copy: 0 questions in 9 shops (6 shops with no raw rows not checked). Not vacuous: the same check on my cold builds plans 251 categories, 5,172 keys and 966 page-read jobs, all covered. n13 now stores the 2 round 3 categories («mobilier bucatarie», «aparate de imprastiat si semanatori», role null). Every ai_* folder in shops/n*/ai has answer.json; `ai pending` 0. |
| 9 | PASS | `measure.check --no-save`: n02 holdout 57/60, holdout_final 48/50 (g007 false block, g019 wrong; as round 3); n05 holdout 51/60, holdout_final 42/43; 0 false allows in each; no number moved over 1 pp. |
| 10 | PASS | Funnel scope 4,747 (3,641 no fit port + 1,106 checkable). Checkable roles: rack 342, switch 246, patch_cord 156, rack_accessory 69, network_cable 50, rj45_plug 44, rack_shelf 36, patch_panel 35, pdu 32, keystone 21, cable_manager 20, faceplate 18, rack_device 18, coupler 11, power_cord 4, plug_boot 4. Out of market inside checkable: about 8 (2 coax F connectors as rj45_plug, a coax crimp sleeve as plug_boot, a lighting rail, a PC fan and a 2 m DIN rail as rack_accessory, a rack blank frame as faceplate, a «splitter 1 to 3» cord); real checkable about 1,098. Unknown-role share 19.7% (1,162 of 5,909). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 38 quotes with id, url, quote, rules, read; 4-14 words. Round 4 adds only rule ids to 4 quotes. |
| block rule: 2 domains, 1 standard or maker | PASS | Unchanged rules as round 3; pdu_wanted: 2 maker sheets (2 domains). cat_sys_unknown and shield_unknown (1 domain) never block. |
| URLs live + quote on page | PASS (partial today) | Plain GET of the pages behind the new rules: the socket-strip maker page answers 200 with the quote verbatim; both cable-maker blog pages answer 403 to a plain GET today (bot block; round 3 found them live). Not retried another way. |
| decisions.md | PASS | N6 (who sees what: PDU buyer, device buyer) as an open principle with options; a «Review round 3 fixes» part (2 companions, pdu_wanted, the AWG regex, roles). |
| terms.md | PASS | Unchanged (55 terms, 2+ shops each). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 15 buyers with 15 sources, pair_slots 7 rows, known_gaps 10 (the AWG sentence now read; a new missing-shield note), open_questions 5; rounds 0. |
| tolerances | PASS | The 100 mm depth margin is `assumed` and only warns. |

### Risks
- **False fit (1 product, 1 verdict).** n17 «Manson sertizabil ... pentru conectori - CAP SYSTEM» has role plug_boot. Its page says it is for coax cables up to 7 mm («pentru toate cablurile coaxiale de pana la un diametru de 7 mm»). It «se potrivește» to «Instalare Cat6 UTP ... Ø 6 mm» with «cablul tău de 6 mm intră (maxim 7 mm)» (AI read of the 7 mm, quote correct). A coax crimp sleeve is no RJ45 boot. The role rule `manson\w*` -> plug_boot takes it; the same sleeves in n06 (title says «coaxiali») are access_point.
- **All other 955 fit verdicts are right.** I read all 956 (509 products), grouped by buyer and role, with code checks. Device buyers: 171 and 59 racks; every rack has 19″, units, load and an outside depth 100+ mm over the device on the page (0 exceptions); the floor buyer only floor racks. Rack buyers (13 + 30 fits): every shelf, device, fan, thermostat, blank panel or PDU has 19″, units within the free units, and a depth or a page rack-depth list that fits. Cat6A buyer (44): all Cat6A, Cat7 or Cat8 and shielded. FTP Cat5e buyer (106): all Cat5e+ and shielded. Cat6 UTP (159) and Cat5e patch-cord (227) buyers: all Cat6+ or Cat5e+ (the Cat6 UTP buyer also gets 1 plug boot, the false fit above). LSZH buyer (105): every cable and cord says LSZH; plugs, keystones, panels and couplers fit by category. Plug buyer (7 cables): AWG 23 or 24 and Ø up to 7 mm on the page. PDU buyers: 4 and 12 fits, all PDUs with 19″, 1U, the right outlet type and 8-9 outlets. C14 cord buyer: 3 C13-C14 cords.
- **pdu_wanted (decision N6, open for Alex).** 848 blocks on 424 products for the 2 PDU buyers: switches 245, rack accessories 67, shelves 36, patch panels 35, cable managers 20, rack devices 17. I read all 424 titles: none is a PDU or a socket strip (the 4 PoE switches power devices over the network, not from mains), so no wrong block. The block names no product value; it rests on the role. Two problems: (a) for the same buyer, racks, cables, plugs and cords get «Nu știm: nimic ... nu se leagă», so the answer depends on the role list of the rule; (b) these meaning blocks are 408 of the 1,307 blocks in the public fit_funnel (31%) and make the market look less compatible. Option (b) of N6 (no verdict) would remove both.
- **Doubtful (N6, as round 3): the 2U device buyer «(caut un rack)» gets 16 shelves as fits by load only** («Se potrivește: duce 60 kg»). The shelf's own depth is missing on all 16; a shelf «pentru rack 19″ cu adâncime de gabarit de 450 mm» fits the 450 mm device. A missing shelf depth gives no «Nu știm» part, the same gap round 3 fix 2 closed for category and shield.
- **cat_sys_unknown and shield_unknown (new).** 155 and 70 «Nu știm» verdicts on 31 and 41 products. Read all: blank or unloaded panels and boxes, conflicting pages («CAT6A» and «Categorie: CAT 6»; «UTP/FTP Ecranata»), «CAT 6E», «Cat 6A / 7». The round 3 doubtful fits are gone (the CCA patch cord with no category is now «Nu știm» for 5 buyers). Missed reads, no wrong verdict: 3 n11 «Patchcord retea CAT5» cords (no `cat5` value in the enum, so «Nu știm» instead of the lower-category warning); 3 Cat7 cables with no shield word get «Nu știm» from the shielded buyers (Cat7 is shielded by definition).
- **Blocks from a missing value: none.** All 1,747 blocks and 243 warnings in the matches: 899 name the product value (units, depth, page rack-depth list, width, category, load, PVC jacket, outlet type and count, cord ends, Ø); 848 are pdu_wanted (role, see above).
- **AI reads:** 186 AI values; a code check finds all 186 quotes in the page text (15 as spec «key: value»). Spot check of 20 (seed 20261212): 20 right (tray depth «Tava Rack 1U 350 mm», «stranded conductor», «OD3.0mm», «Rack deschis 19 42U», 1U switch, «diametru exterior 6.8 ± 0.30 mm», «Adancime: 450 mm», «CUPRU MASIV 0.52mm», «sârma solidă de cupru de 23AWG», «cupru masiv 0.48 mm»). Weak read: a sliding tray sold in 600, 800 and 1000 mm got depth 600 (the first variant); its verdicts are right today (blocks for 450 and 300 mm racks), but a variant list should give a list or «Nu știm».
- **AWG range (round 3 fix 4):** the keystone now reads 23-26 from «compatibil cu fire de 23 până la 26 AWG» (desc, page source) and fits the 23, 24 and 26 AWG buyers; the new regex reads no other product.
- **Roles:** round 3 vetoes hold (6 home shelves -> furniture, trailer socket and navigation frame -> car_part, milking sleeve -> uncertain, 4 building wires -> electric_wire, 2 extension leads -> extension_lead, smart strips and switch frames out of pdu and faceplate, the 2 alarm cabinets -> enclosure, short Cat6A cables -> patch_cord, twin coax + power -> coax_cable). Left (0 fits except the sleeve): see line 10.
- Shop name or domain in git or public files: none. The domain stem and shop name of all 15 n* shops and 5 brand names seen on their products, grepped (word, case-insensitive) in every file of git HEAD and public/network: 0 hits («ral» only as the RAL colour code in a test).
- Port row under 3 shops / median under 5 / min or max: none. Pooled count over 85% from one shop: none (highest 81%: one shop gives 81% of the `rack_usable_depth_mm` row, which counts 7 shops at 100% missing because the only shop that writes it is left out by the «another shop writes it» rule). Fit funnel: highest 82% (products_all_values). One shop over 50% of products: no (18.3%).
- No POST in portmatch/; AI reads in session mode; no paid API call.

### Round-3 fixes re-checked
1. Line 8: done. 0 uncovered questions on a fresh build; the 2 n13 categories are stored.
2. Missing category or shield: done. `cat_sys_unknown` and `shield_unknown`; tests in test_network_pack.py; the CCA patch cord is «Nu știm» for the Cat6 UTP buyer.
3. Roles: done for the listed items; a few new strays found (see line 10).
4. AWG range: done (pack regex, no generic change); the wrong «pagina nu scrie» message is gone for the keystone.
5. Method text: not done (fit_funnel notes still do not say most «no fit port» products are outside the market). PDU-buyer question: decided by the lead (pdu_wanted), recorded as N6 open for Alex.
6. rounds.json: still 0 rounds.

### Fixes needed (most important first)
1. False fit: take coax crimp sleeves out of plug_boot (a veto on «CAP SYSTEM» or «coaxial» in the title or category, to a coax/CCTV role). Test: the n17-style title «Manson sertizabil ROSU pentru conectori - CAP SYSTEM CAP-R» is not plug_boot, and gives no fit to the Cat6 UTP Ø 6 mm buyer.
2. pdu_wanted: choose N6 option (b) (no verdict for non-PDU parts), or keep the block but leave these verdicts out of the public fit_funnel block count; the same buyer should get the same kind of answer for a switch and for a rack.
3. Device buyer and shelves: a shelf with no own depth should give «Nu știm» for a device buyer (a companion like cat_sys_unknown), or the device buyer sees only racks (N6 option c).
4. Minor: roles (2 coax F connectors out of rj45_plug, the lighting rail, PC fan and 2 m DIN rail out of rack_accessory, the rack blank frame out of faceplate); a `cat5` category value; the fit_funnel method text on «no fit port»; rounds.json.

Lead decision (2026-12-12): N6 option (b). A PDU buyer gets no verdict for a part that is not a PDU (the block rested on the role, not on a page value). A shelf with no depth on the page gives «nu știm» for the device buyer.

## Review coffee (2026-12-12, round 3)
Review agent, measured at HEAD 4a3e50c (coffee round 5 in 16e0fb4, privacy fix in d48f7b7; 4a3e50c touches only network) in a fresh `git archive` copy of HEAD with its own store, cache, build, rows and publish folders in scratch (other agents edit craft and bike, uncommitted; no coffee file is changed in the tree). The 23 shops were built cold at HEAD (37 s). Data folder: shops/c*, public/coffee/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **PASS with line 9 OPEN** (0 false fits; 0 false blocks; line 8 met at HEAD; no shop name in HEAD).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 32 shop.json with pack `coffee`; 23 with raw rows and a cold build at HEAD (c03, c04, c06-c12, c15-c17, c19, c22-c28, c30-c32). c01, c02, c05, c13, c14, c18, c20, c21, c29 have no raw rows (`ai uncovered --fresh` reports them as «no raw rows»). |
| 2 | PASS | 10,910 built; 17 shops 200+ (lowest of those c10 224). Top shop c30: 12.4% of built; top shop in scope c16: 17.1% (378 of 2,212). |
| 3 | PASS | HEAD rebuild publishable; 4 ports: water_filter (14 shops, 149 should-have, 104 missing, median 75.4%), pf_mm (14, 159, 54, 57.1%), burr_mm (11, 174, 49, median null: 4 shops with 5+), capsule_system (12, 1,288, 126, 7.2%); 3 non-null medians. Headline 18.8% of 1,770 pairs (round 2: 25.8% of 1,780). public/coffee equals the HEAD rebuild: all 4 files equal after `generated_at` and `build_commit` are left out. Honest recount: water_filter: Saeco Iperautomatica is now bean-to-cup; 4 machines of unknown kind that take no cartridge are still counted (Mahlkönig XENIA, Meraki Gen2, Carimali Nimble E2, a 2-group ESE pod machine), and about 10 plumbed or vending machines (Rhea, Azkoyen Vitro, Schaerer) are doubtful: about 135-145 should-have, about 68% missing. capsule_system: iperEspresso, Bialetti, Senseo and Uno System are no longer «missing». Of the 126 missing, about 95 name a system the pack does not compare or a conflict (Cafissimo / Caffitaly / Beanz together, one house brand, Superba, Fior Fiore / Martello / Mitaca MPS, illy MPS, Lavazza Firma, Cremesso); 5 are not capsules (3 Lavazza LB capsule machines, a used-capsule drawer, a group gasket kit); a few are lost reads («Lavazza Blue Tales of Venezia», «Capsulă reîncărcabilă pentru Lavazza® Blue», «Tchibo Capsule Cafissimo», illy ESE pads). All 4 rows still pass the floor. |
| 4 | PASS | market_gap, fit_funnel, value_sources and index written and schema-checked by `market.publish`. feed_readiness not publishable (crawls under 100 product pages). Funnel: 147 fits, 428 warn, 3,324 block over 14 buyers; 1,831 checkable, 356 with no value (19.4%). |
| 5 | PASS | 17 rules: physical 10, identity 3, list 1 (pf_range), practice 3 (capsule_line_note, v60_filter_size, aeropress_filter_size: warn only; the V60 rule's «block» text key emits a warn). The 5 twins give only «Nu știm». No tolerance field (the 58,35 mm band is the Decent quote). |
| 6 | PASS | 17/17 rules have an evidence_id; every id in evidence_id and evidence_ids is in evidence/coffee.json (30 quotes, 3-14 words, all fields set). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,475 passed, 2 skipped, 0 xfail (201 s). test_coffee_pack.py has 23 test functions; round 5 rows 175-177 (bare cells «58,9 mm», «58,4 sau 58,5 mm» → pf_mm 58 and a warn; a reusable TASSIMO capsule → unknown). test_unknown_twins.py passes; `pf_range` EXEMPT with a reason. |
| 8 | PASS | All 23 shops have category_map, key_map and ai_reads in shops/<id>/ai/ (all answers backend `agent`). `ai.ai uncovered --market coffee --fresh` in the HEAD copy: 0 questions in 23 shops (category_map 0, key_map 0, value_map 0, page_read 0). Independent check: `ai.ai ask` (session mode) on copies of the cold builds of c26, c12, c25 (the worst shops of round 2): category jobs 562, 86, 92 categories, all in the stored answers; key jobs 12, 13, 4 keys, all stored. `ai.ai pending`: 0 open jobs; every store/shops/c*/data/ai_* folder has its answer file. Round 2 fix 2 done. |
| 9 | OPEN | `measure.check c03 --no-save`: build hit, no held-out set, products 572, role known 39.0%, port fill 81.9%, «no number moved over 1 pp», «OPEN: no held-out set». No coffee shop has a golden folder. |
| 10 | PASS | Funnel scope 2,212 (381 no fit port + 1,831 checkable). Roles: capsules 1,283, machines 222, grinders 156, milk jugs 74, descalers 64, tampers 53, moka pots 48, cleaners 39, portafilters 39, drippers 38, water filters 33, paper filters 32, baskets 28, capsule machines 22, burr sets 18, funnels 17, distributors 16, gaskets 11, shower screens 8, puck screens 5, reusable capsules 5, blind basket 1. A scan for household words finds only coffee products (backflush detergent, milk-system tabs, food-grade silicone grease as descaler: borderline, as round 2). Real scope far over 1,000. Unknown-role share 79.7% (8,698 of 10,910). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 30 quotes with id, url, quote, rules, read; 3-14 words. |
| URLs live + quote on page | PASS | 20 quotes checked today with a plain GET on 17 pages (all HTTP 200; tags and whitespace folded): 19 found verbatim (Nespresso x2, Which? third-party, TASSIMO, NESCAFÉ, Lavazza x2, Breville, De'Longhi, Decent, Philips, Bosch filter, Baratza, Mahlkönig, Hario, AeroPress XL, Bosch hob, Bialetti, Eureka); jura_cartridge_machines is on the page as «CLEARYL Smart + was designed ...» (one space more, as in round 2). |
| block rule: 2 domains, 1 standard or maker | PASS | pf_tool_size and pf_class 3 (Breville, De'Longhi, Decent), pf_range list rule (Decent, De'Longhi; blocks only with the page quote), capsule_system 6, water_filter_system 2 (Philips, Bosch), machine_water_filter 3 (+ JURA), burr_size 2 (Baratza, Mahlkönig), grinder_burr_size 3 (+ Eureka), moka_induction 3 (Bosch x2, Bialetti). All maker pages. |
| decisions.md | PASS | P1-P12, the v1 rule table, N1-N8, rounds 2-5; round 5 lists each round 2 fix with its file. |
| terms.md | PASS | 79 counted term rows, 62 marked 2+ of 23 shops. My recount over the HEAD build titles with my own patterns (21 rows, including the 7 round 5 rows): equal or higher than the file (iperEspresso 5, compatibil Bialetti 4, Senseo 5, Uno System 3, Lavazza Firma 5, compatibil Dolce Gusto 7, Cafissimo 7; tamper 12 vs 9, T DISC 9 vs 7, pâlnie 10 vs 3: undercount, never overcount). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 14 buyers with 2 sources each; known_gaps 14; open_questions 7; rounds 0 and pair_slots 0 rows (as rounds 1 and 2). |
| tolerances | PASS | No tolerance field. |

### Risks
- **False fits: none.** I read all 147 fit verdicts (147 products) with their values, sources and page text: NESCAFÉ Dolce Gusto 37 (all titled Nescafé; no third-party «compatibile» left), 58 mm tools 35 (tampers 58-58,35 mm incl. PuqPress 58,3; distributors; funnels and rings 57-58 or 57-58,3; a Flair 58 puck screen), TASSIMO 22 (Jacobs, L'OR, Milka, Café HAG T DISCs; 0 reusable, 0 third-party), AquaClean 22 (7 Philips cartridges whose page names Philips; 15 Philips / Saeco bean-to-cup machines whose page or AI quote says «AquaClean»: EP1223, EP4449, LatteGo 2200 / 3200 / 5400 / 5500, Xelsis, GranAroma, Incanto), moka on induction 17 (page or AI quote says induction; Venus 4 cups, Forever Prestige), V60 02 papers 7, 51 mm 5, Bosch BRITA Intenza 1 original set, 54 mm funnel 1.
- **Doubtful fit (1 group):** «Capsule Cafea Nescafe 16Caps Dolce Gusto Dallmayr Crema D`Oro Intensa» fits the Dolce Gusto buyer with no warning: Dallmayr makes third-party Dolce Gusto capsules, so P5 (round 5) should warn; the shop's title template adds «Nescafe». «... Dolce Gusto Snickers Chocolate» from the same shop may be the same case. Physically they fit, so no false fit. «EUREKA – Tamper Automat sub rasnita pentru ATOM» (several bases, «58 mm (standard)») fits as 58 (as rounds 1-2).
- **False blocks: none.** I read every pf block (58 mm buyer 18, 54 mm 93, 51 mm 94) and every pf warn: each names a page value (51/53/54/57 mm portafilters, baskets and funnels on a 58 mm buyer; 57-58 mm rings and 58 mm tools on 51/54). Capsule blocks (2,913 + 12 reusable) grouped by product value and buyer: every block is another system on the page (dolce_gusto, lavazza_amm, lavazza_blue, lavazza_ep, ese, caffitaly, tassimo, nespresso_original, nespresso_pro); a keyword check finds 0 blocked titles that name the buyer's own system. Water filter blocks (64), moka blocks (8: Moka Express, Brikka, «Venus 2 cesti» whose page says it does not work on induction, a Forever pot «cu excepția celor cu inducție») and burr set blocks (12) are right.
- **Doubtful blocks:** (1) 110 grinders block the «Râșniță cu freze de 54 mm» buyer («râșnița are freze de 64 mm, iar frezele tale au 54 mm; freze de alt diametru nu intră în ea»): physically true, but a grinder does not have to take the burrs of the buyer's grinder; the answer for a whole grinder should be «not applicable» or unknown, not «Nu se potrivește». They are 110 of the 3,324 public blocks. (2) «Sita 53mm – IMS Competition B62 52T H24 E (compatibil Breville / Sage)» blocks the 54 mm buyer; the page says «Perfect pentru aparatele cu grup de 53 mm (Breville, Sage etc)», so the shop calls the Breville group 53 mm while the host says 54 (Breville quote). Basis is the page value; one product.
- Round 2 false block gone: «Sita 58mm ..., Single, E61 | 7-8gr» (bare cells «58,9 mm», «58,4 sau 58,5 mm») now has pf_mm 58 and warns the 58 mm buyer like every 58 mm basket. Round 2 doubtful smaller-tool split also gone: a 57 mm distributor through the page range now warns (as a 57 mm tamper).
- Blocks and warns from a missing value: none. Code check: all 3,899 decided verdicts (147 fits, 428 warns, 3,324 blocks) have the product value the buyer's slot reads.
- Lost reads (safe, unknown or warn, not a gate): 4 official Jacobs TASSIMO pages (c15, c23) carry capsule_compat yes and give «Nu știm» to the TASSIMO buyer; 9 official NESCAFÉ Dolce Gusto pages warn as compatible (one has a spec row «Compatibilitate: Dolce Gusto», others write «compatibile cu sistemul Dolce Gusto»); «Inel Dozare, 57 / 58 mm, Magnetic, Gri» has no range while its sibling pages are read; «Brita Intenza Plus Filtru dedurizator» has no water_filter.
- Values: 98 AI values in 97 page reads; a code check finds all 98 quotes in the page text (76 «quoted», 22 «checked»; round 2 had 3 not found). Spot check of 20 AI reads (seed 20261213): 20 right (burr 64 / 65 / 47 / 38 / 55 mm from «cuțite plate de 64 mm» and similar, ESE from «Compatibile ESE44», induction yes and «cu excepția celor cu inducție» → no, funnel and distributor ranges 51 / 53 / 58 mm).
- Shop name or domain in git HEAD or public/coffee: none. 303 terms (every domain, name, origin and domain stem of the 32 shops/c* shop.json, plus every brand that only one coffee shop sells on 5+ products, as house-brand candidates) against every file of the HEAD copy and public/coffee, whole-word: 26 hits, all third-party maker or product brands (Breville, Mahlkönig, PuqPress, Dalla Corte, Cafetto, Kärcher and similar) or common words, plus the machine maker that is also the domain stem of one shop with no raw rows (accepted in rounds 1-2). The house brand removed in d48f7b7 is in no HEAD file and in no public file (it stays in the history of ed9b8eb: Alex's call). One shop's brand field in the raw rows is the shop's own name; it is in no git or public file.
- Port row under 3 shops / median under 5 / min or max: none (11-14 shops per row; medians from 6-11 shops; no URL, «min» or «max» value in public/coffee). Pooled count over 85% from one shop: none (top shop 29.3-47.8% of a row's should-have, 26.5-37.5% of its missing). One shop over 50% of products: no (12.4%). The method text still has no note that one general shop adds non-coffee products (they have no role, so this matters little).
- No POST in portmatch/; all AI answers from the session backend (`agent`); no paid API call. Robots recorded in the crawls (round 1).

### Round-2 fixes re-checked
1. Privacy: done (invented brand in test rows 136 and 148; 0 hits in HEAD; history unchanged).
2. Line 8: done (0 uncovered questions at HEAD; independent ask check on 3 shops).
3. pf_range bare cells: done (test row 175; the E61 basket warns, not blocks).
4. Third-party capsules: done for TASSIMO (2 reusable → «Nu știm»; test row 176-177) and Dolce Gusto (third-party warn, 221 warns); side effects above (4 official TASSIMO unknown, 9 official Dolce Gusto warn, 1 Dallmayr still fits).
5. Row counts: capsule_system done for iperEspresso, Bialetti, Senseo, Uno System and Firma as values (Firma and MPS pages still count as missing where the page names no value the pack reads); water_filter partly (Saeco Iperautomatica fixed; 4 non-bean-to-cup machines of unknown kind still counted).
6. Minor: Saeco Iperautomatica done; keychain, tamping mat, puck screen magnet and AeroPress tamper are out of the pf roles (a «Breloc Latiera» keychain is still in milk_jug, no port); one rule for a smaller tool done; general-shop note not done; held-out set not made.

### Fixes (most important first; none blocks PASS)
1. Line 9: make one coffee held-out set (golden folder) so the gate can run.
2. grinder_burr_size: do not block a whole grinder on the «râșniță cu freze de 54 mm» buyer (unknown or not applicable); keep the block for burr sets. Test: a 64 mm grinder gives no «Nu se potrivește» to that buyer.
3. Third-party Dolce Gusto: read a third-party coffee brand next to «Dolce Gusto» (Dallmayr; check Snickers) as capsule_compat yes even when the title template adds «Nescafe»; and do not read «compatibil(e) cu (sistemul) Dolce Gusto / Tassimo» on an official NESCAFÉ or Jacobs / L'OR page as third-party (9 + 4 lost verdicts). Tests: «Capsule Cafea Nescafe 16Caps Dolce Gusto Dallmayr Crema D`Oro Intensa» warns; «Jacobs Kronung XL Capsule Tassimo» fits.
4. water_filter row: give machine_kind to XENIA, Meraki, Carimali Nimble and the 2-group ESE machine (portafilter / pod), or count only bean_to_cup machines; consider plumbed and vending machines; read «Brita Intenza Plus» as philips_intenza.
5. Minor: 5 non-capsules out of coffee_capsule (3 Lavazza LB capsule machines, the used-capsule drawer, the group gasket kit); the general-shop note in the method text; rounds.json and pair_slots.json have 0 rows.

## Review craft (2026-12-12, round 3)
Review agent, measured at HEAD dfb279e (craft round 3) in a fresh `git archive` copy of HEAD with its own store, cache, build and publish folders in scratch (other agents edit aquarium and 3dprint, uncommitted). The 36 shops were built cold at HEAD (`market.publish craft`, 7 min 50 s). Data folder: shops/<craft ids>, public/craft/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **FAIL** (10 false fit verdicts; every Done line passes).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 43 shop.json with pack `craft`; 36 with raw rows and a build at HEAD (27m, 34m, 35m, 50m, 51m, 54m, 56m have no raw rows). |
| 2 | PASS | 48,314 built; 33 shops with 200+ (53m 123, 55m 157, 61m 164 under). Top shop 26.2% of built; one shop gives 50.6% of all fit verdicts (31,741 of 62,769). |
| 3 | PASS | HEAD rebuild publishable; 6 ports, shops_counted 10-35, products_should_have 395-26,640; 4 non-null medians (rec_hook, rec_needle null). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index written and schema-valid. **public/craft equals the HEAD rebuild** in every field except `generated_at` and `method.build_commit` (published 4a3e50c: written from the tree before the commit; content equal). feed_readiness not publishable (crawls under 100 product pages). Pairs missing 16,728 of 30,442 (55.0%); fits 62,769, warn 7,429, block 6,200 (funnel counts). |
| 5 | PASS | 42 rules: physical 18, practice 23, list 1. New `cord_end_thin` is practice, warn only, tolerance `assumed`. `not_strung` blocks only on the page quote. |
| 6 | PASS | 42 of 42 rules have an `evidence_id`; every id and `evidence_ids` entry is in evidence/craft.json (17 quotes, max 13 words). All 13 URLs answer 200 today and 17 of 17 quotes are on the page verbatim. |
| 7 | PASS | `pytest -q tests` in the HEAD copy: 1,481 passed, 2 skipped (151 s), test_no_shop_data and the generic-engine tests included. test_craft_pack.py has 20 tests (new: finished jewelry / pins / loom bands not thin roles; a cord with a width is flat; a crystal size or width is never a diameter). |
| 8 | PASS | `ai.ai uncovered --market craft --fresh` in the HEAD copy: 0 questions in 36 shops (category_map 0, key_map 0, value_map 0, page_read 0; the 7 shops without raw rows are not built). All 36 shops have category_map, key_map, ai_reads in shops/<id>/ai/; the old ai_catmap / ai_keymap folders of 17m-24m all hold an answer.json (no open job). |
| 9 | PASS | `measure.check --no-save` (HEAD build): 17m holdout 53/58, final 50/57; 19m 47/52, 50/56; 21m 55/56, 54/59; 22m 53/60, 55/60; 23m 40/40, 52/54; 24m 33/40, 47/53. 0 false allows in every set, no number moved over 1 pp. Lost cases include 1 false block (23m f41, as in rounds 1 and 2); 21m final -1 and 24m holdout -2 against round 2. |
| 10 | PASS | Scope 39,003 (8,956 no fit port + 30,047 checkable). Unknown-role share 19.3% (9,311 of 48,314). Out-of-market goods in the no-fit-port part are small (incense 19, garlands 27, Christmas decor 85, greeting cards 65, stickers 145); the checkable part alone is 30,047. |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 17 quotes with id, url, quote, rules[], read; 0 quotes of 15+ words. Domains: 2 makers (MIYUKI, Soft Flex Company), 1 standard body (Craft Yarn Council), 3 retailer guides. |
| URLs live + quote on page | PASS | 13 URLs, plain GET today: 13 of 13 answer 200; 17 of 17 quotes on the page verbatim (tags and whitespace folded). |
| block rule: 2 domains, 1 standard or maker | PASS (weak, unchanged) | Every rule that can block cites 2-3 domains with a maker. For cord_clasp, clasp_cord, elastic_clasp, cord_end_cord the maker quote `miyuki_macrame_cords` does not state the pass relation; the commit now says so honestly (`states_relation: false`, decisions C3 note: MIYUKI, Beadalon, Griffin, Preciosa searched, none found). The relation is geometry and the second domain backs it. |
| decisions.md | PASS | C4 (cord_end_thin, assumed factor 3, warn) and R2 (finished jewelry, pins, loom bands, flat cords, crystal sizes) added with rule ids and basis. |
| terms.md | PASS | 58 term rows (unchanged since round 2, when all 58 were recounted in 2+ shops). |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS | rounds 3, hosts 9, pair_slots 5, known_gaps 29, open_questions 4. hosts.json `host_sources` now cite real retailer pages or say `assumed` (round 2 fix 4 done). |
| tolerances | PASS | Assumed margins only widen warn bands; `cord_end_thin` assumed, warn only. |

### Risks
- **False fits (10, most important).** Population: 62,769 fit verdicts, 70 groups (9 buyers x 16 roles). Read: every group; 409 fits stratified by buyer x role (6 per group, seed 20261212); every fit of cord_end (45), elastic_cord (218), headpin (152), jump_ring (50), crimp_end (14), jewelry_clasp (398); every cord and beading-wire fit product (987 products, 2,287 fits: titles and values); every fit whose page quote lists 3+ sizes; every AI quote pattern (3,195 AI values grouped by wording). Found:
  - **Size list read as one value (2 false, 4 with a wrong value), 36m:** «Guta elastica 100M» (elastic_cord, desc «Dimensiune: 0,12mm ; 0,15mm ; 0,50 mm; ... 0,80 mm; 1 mm») gets diameter 0,12 mm and «Guta fixa» (cord, «0,2 mm; 0,3 mm; ... 0,90 mm; 1 cm») gets 0,2 mm: the first size of a variant list. Both **fit the Miyuki Delica 0,8 mm hole buyer** although the 0,9 / 1 mm sizes do not pass (2 false). The 2 mm hole and 2 mm clasp fits (4) are true for the listed sizes but the message names an invented 0,12 / 0,2 mm cord. A list of sizes is a variant choice: unknown, never the first item.
  - **Closed jump rings through a closed clasp eye (8 false):** jump_ring_wire tells the «Închizătoare cu inelul de 2 mm» buyer «sârma inelului ... trece prin ochiul închizătorii tale» for soldered or closed rings: 17m «Zale sudate aplatizate», «Zale din sudate inox de 4 / 5 / 6 mm», «Zale sudate (intregi) 6 mm»; 22m «Zale sudate grup de 3buc AG925»; 26m «Zale închise, argint 925 ... grosime 1 mm» (2). A closed ring cannot be threaded through a closed eye.
  - **Doubtful, finished cords with a clasp (19 products, 38 fits):** «Ata cerata ..., 1.5mm, cu inchizatoare, 45cm» (24m, 10), «Snur lucios cu inchizatoare ... cu lantisor», «Fir siliconat ... pentru coliere cu inchizatoare, 48 cm» (17m) are role cord / beading_wire and fit the 2 mm bead-hole and 2 mm clasp buyers; the cord already carries end caps and a clasp that will not pass a 2 mm hole.
  - **Doubtful, wrong role but physically true:** bag hardware as jewelry_clasp (33m: «Carabină metalică stea 12 mm», «Cataramă metalică 25 mm interior», «Inel carabină 50 mm», decorative bag closures: 7 products, 28 fits); crimp beads, bead tips and earring hooks as jewelry_clasp (53m, 23m: 7 products, 19 fits); a chain tab «Terminatie lant ... 10x3x0.5mm» as cord_end with «Orificii: 1.5 mm» as inside diameter (24m, 3 fits); a purse frame «Ramă portofel» as jewelry_blank (33m, 6 fits); key rings «Inele breloc chei 20mm» as pendant (22m); earring and brooch backs (as round 2).
  - **Doubtful, meaning:** leather-cord clasps with a tube («Inchizatoare magnetica pt piele, interior 4 mm», «... pt bratari din piele, inter. 5 mm», 17m: 8 fits) tell a 0,45 mm thread it passes the 4-5 mm eye; the new `cord_end_thin` warn does not cover jewelry_clasp. Wrong value, verdict true by luck: 22m «Pandantiv cutiuță gravată» has hole_mm 10 from the locket's «diametru interior 10 mm» (its hanging ring is 3 mm), 6 fits say «gaura de 10 mm». 46 jump-ring fits rest on the ring wire alone with the inside diameter missing (accepted in round 2, M6).
- Round 2 false fits gone: 146 «Brățară ... elastică» products are finished_jewelry (0 fits), 27 «ace cu gămălie / bolduri» are sewing_pin, 4 «benzi elastice» sets are loom_band, the plywood crochet base is knitting_accessory; 0 of them fit. 191 cord-end verdicts with a cord at most a third of the inside now warn (`cord_end_thin`), 45 cord-end fits remain (cord over a third), all with a page or AI inside diameter.
- AI reads: 3,195 AI values; every quote is in the product's current text (title, description, «key: value» spec); 15,764 fit verdicts (2,987 products) rest on an AI value. Spot check of 20 (14 random, 6 of 43m, seed 20261212): 20 right (hole after «gaură / hole / orificiu», «Grosime –1 mm» on a head pin, 43m knitting ranges «Ace recomandate: nr. 4-5», «Croșete recomandate: nr. 7-8», «Crosete Recomandate : 1 - 1,5»).
- Missing shown as «does not fit»: none. All 21,500 block verdicts have a product value (15,660 `not_strung` page quotes, the rest a hole, thickness or diameter).
- Shop name or domain in git HEAD or public/craft: none (479 domains, stems and names of the 232 shops; the 17 house or dominant brands of the craft shops' raw rows): hits are common words («mărgele», «cusut» and the category slug «ace-de-cusut-manual», «fluturaș» the earring back, «altul») or other markets.
- Port row under 3 shops / median under 5 / min or max: none (min/max only as method thresholds). Largest one-shop share of a row: 48.1% (knitting yarn rows), under 85%. One shop over 50% of products: no (26.2%).
- A rule seen in 1 shop: the slot reading S1 (one shop's «Orificii: AxB» key; only lowers fits), unchanged. Tests tied to single shops (test_craft_reads_17m, roles_23m, roles_24m) remain beside test_craft_pack.py.
- Robots recorded in all crawls (round 1); no POST; no paid API call.

### Round-2 fixes re-checked
1. Finished bracelets, sewing pins, loom bands, crochet base out of the thin roles; crystal size and width never a diameter: done (counts above; 3 synthetic tests in test_craft_pack.py).
2. Open AI questions at HEAD: done (0 uncovered, `--fresh`).
3. public/craft republished at HEAD: done (content equal to a HEAD rebuild).
4. Minor: clasp messages name «ochiul închizătorii»: done; cord far thinner than a cord end warns: done (191 warns); macrame quote: not replaced, now marked honestly as not stating the relation (acceptable, weak); hosts.json sources: done.

### Fixes needed (most important first)
1. A size list is no value: when a page lists several sizes («Dimensiune: 0,12mm ; 0,15mm ; ... 1 mm»), the cord, elastic or wire diameter is unknown (a variant choice), not the first size. Test: an invented page with that list gives no diameter, so 0 fits for the Delica buyer.
2. Closed rings: «zale sudate / închise / întregi» (soldered, closed) give unknown (or warn) for jump_ring_wire, never «trece prin ochiul închizătorii»; or a role closed_ring outside jump_ring. Test on an invented page.
3. Finished cords with a clasp («... cu închizătoare, 45cm», «pentru coliere cu închizătoare») out of cord / beading_wire (a finished-cord role), like the bracelets.
4. Minor roles: bag hardware («carabine / catarame pentru poșete, genți», «Inel carabină»), crimp beads, bead tips and earring hooks out of jewelry_clasp; a chain tab «Terminație lanț» out of cord_end; a purse frame out of jewelry_blank; key rings out of pendant. A clasp with a tube for leather («pt piele, interior 4 mm») should get the thin-cord warn of cord ends. «diametru interior» of a locket is no hole.

## Review aquarium (2026-12-12, round 3)
Review agent, measured at HEAD 5781c0d in a fresh `git archive` copy of HEAD with its own store, cache, build, rows, crawl and publish folders in scratch (other agents edit network, coffee and 3dprint, uncommitted). The 13 shops with raw rows were built cold at HEAD (21 s). Data folder: shops/q*, public/aquarium/. Tests and check with PORTMATCH2_BUILD in a temp folder. Verdict: **PASS** (0 false fits; line 9 OPEN: no held-out set).

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 20 shop.json with pack `aquarium`; 13 with raw rows and a cold build at HEAD (q01-q05, q07, q09, q12, q14, q15, q17, q19, q20). |
| 2 | PASS | 4,616 built from 6,270 raw rows (round 2: 5,008; the pond and garden drop takes the rest out, for example q03 525 -> 277, q09 490 -> 411). 9 shops with 200+: q01 956, q07 687, q02 464, q20 461, q09 411, q15 372, q14 311, q03 277, q04 207. Top shop 20.7% of built. |
| 3 | PASS | HEAD rebuild publishable; 5 ports (water_type 1,388, rated_tank_l 583, rated_tank_max_l 583, light_tank_cm 198, hose_mm 147 products_should_have), shops_counted 10-13; 5 non-null medians (94.4, 80.1, 74.5, 71.8, 60.0). Headline 69.3% of 2,899 pairs missing (round 2: 70.0% of 2,982). |
| 4 | PASS | market_gap, fit_funnel, value_sources, index written and schema-checked by `market.publish`. public/aquarium equals the HEAD rebuild: all 4 files equal after `generated_at` and `build_commit` are left out (stamps 12b4a0e / 705abf9, 17:04-17:07Z: the stable write keeps old stamps; content is HEAD content). Funnel: 5 buyers, 1,059 fits, 708 warn, 667 block. |
| 5 | PASS | 15 rules: standard 1 (co2_thread), physical 1 (hose_size), list 8, practice 5. New: rated_volume_conflict (list, table, unknown only). Practice rules (rated_volume_min, heater_power, light_tank_length, light_tank_missing, water_type_gear) only warn or give unknown: 0 blocks come from them (blocks by kind below). |
| 6 | PASS | 15/15 rules have evidence ids; every id is in evidence/aquarium.json (16 quotes, 4-14 words, all fields set). |
| 7 | PASS | `pytest -q tests` at HEAD: 1,485 passed, 2 skipped (245 s). test_aquarium_pack.py exists; test_no_shop_data and the generic-engine test pass. |
| 8 | PASS | `ai.ai uncovered --market aquarium --fresh` on the cold HEAD builds: 0 questions in 13 built shops (7 shops have no raw rows). All 13 shops have category_map, key_map, ai_reads in shops/<id>/ai/; every store ai_* folder has its answer file. |
| 9 | OPEN | `measure.check q01 --no-save`: build hit, no held-out set, products 956, role known 65.6%, port fill 43.8%, «OPEN». No aquarium shop has a golden folder. |
| 10 | PASS | Funnel scope 2,169 (467 no fit port + 1,702 checkable); pond_pump and pond_filter are gone. Real in-market scope about 2,090: about 48 of the 50 in-role products of q20 (a general DIY shop) are not aquarium gear (central-heating and borehole pumps, crop fertilizers, garden soil, sanitary taps and pipe fittings, a drill, a saber saw, an irrigation programmer, a baby-bottle warmer, a respirator filter, a car A/C filter, ceiling LED panels), about 14 pet grooming brushes are aquarium_cleaning, a cat food is aquarium_light, and 3 fountain pumps are circulation_pump. Random sample of 40 in-scope products (seed 20261212): 37 right, 3 doubtful (a 1 1/2" spiral hose, a 40 mm PVC pipe, a fountain pump). Unknown-role share 53.0% (2,447 of 4,616). |

### Deep research
| item | result | measured |
|---|---|---|
| evidence fields | PASS | 16 quotes with id, url, quote, rules, read; 4-14 words. |
| URLs live + quote on page | PASS | Plain GET today of all 16 quotes (JBL 5, EHEIM 5, AQUAEL 3, Seachem FAQ, de.wikipedia DIN 477): 16 of 16 answer 200 and hold the quote (tags, case, diacritics folded). |
| block rule: 2 domains, 1 standard or maker | PASS | co2_thread (JBL + de.wikipedia), hose_size (EHEIM + JBL), rated_volume_max and rated_volume_upto (EHEIM + JBL), water_type (Seachem + EHEIM). rated_volume_conflict and the twins give only unknown. |
| decisions.md | PASS | New section «Review round 2 fixes» (V1-V4) with what, decision and file. |
| terms.md | PASS | 55 rows; 51 in 2+ shops by its own counts. Own recount of 7 rows over the raw rows (variants, diacritics folded) matches (magnet 13, filtru cu burete 4, pompă de curent 5, sol fertil 3, numărător de bule 3, M10x1 2, test de apă 2). «M10x1,25» now 1 shop and «adaptor CO2» 0 shops: honest (round 2 fix 4 done). 4 one-shop or unseen rows are marked as such. |
| rounds, hosts, pair_slots, known_gaps, open_questions | PASS (weak) | hosts 5 buyers; known_gaps 11; open_questions 7; rounds.json 9 thresholds, 0 rounds; pair_slots 0 rows. |
| tolerances | PASS | 1 tolerance (heater_power, practice, warn only, quote id). |

### Risks
- **False fits: 0 of 1,059 verdicts** (all read, grouped by product: 442 products). Every gear fit has a rated volume or a light range from the page or a checked AI read; water_type fits quote «dulce», «sărată» or both; hose fits are 12/16 mm; CO2 fits are W21,8 on the W21,8 buyer.
- Doubtful fits (not counted):
  - «Volum acvariu recomandat: 60–120 l» on an internal filter is still read as max 120 only (AI read; rated_tank_l empty), so the 25 l marine buyer gets «fits» where a below-min warn is due (the same shop's «120–250 l» filter reads both ends).
  - Large gear fits small tanks on an «up to» value only: chillers and heater-chillers «până la 500-3000L», canister filters up to 600-1,000 l and a pump «up to 710 l» fit the 25 l marine tank (rated_volume_min is practice and needs a page minimum).
  - A canister filter page gives two maxima («Recomandare: max. 150 L» and «maxim 300L»); only the 25 l buyer fits, so no wrong verdict now, but `rated_volume_conflict` covers only a range against a «până la» value.
  - A nano lamp «Dimensiune acvariu: 20-36 cm lățime» (width) and a marine lamp clamp «reglabile între 20-30cm» are read as tank length (fit the 30 cm buyer, plausible).
  - Wrong roles with harmless fits: a CO2 drop-checker liquid as plant_fertilizer (4 freshwater fits); a precision scale as water_test (1 marine fit).
- Blocks: 667, all read by kind: 437 over the page maximum (quote shown), 189 water type (quote shown), 36 hose pair, 5 CO2 thread (W21,8 vs M10x1, and a regulator with «M10 x 1,25» on the page). 0 blocks from a missing value (each blocked product has the port value). One doubtful block: a lily-pipe set titled «NEO Flow M - 13mm» has the facts «Furtun adecvat - 16/22 mm» and «Diametrul exterior 17 mm» (the L size on the same page), so it blocks the two 12/16 mm buyers; a title/page conflict on hose_mm is not seen.
- AI reads: 524 ai_read values (379 checked, 145 quoted); every quote is in its crawled row (4-word windows, folded; 0 misses). 20 random reads (seed 20261212) checked against the quote: 20 right.
- Roles: see line 10. Round 2 fix 3 is half done: pond gear is out, but the drill and the irrigation programmer of the DIY shop are still in aquarium roles (with about 46 other non-aquarium items of that shop); 0 fits, 0 blocks from them.
- Privacy: 5 rows, each from 10-13 shops; top shop 28.8-32.6% of products_should_have and 20.8-30.8% of missing per port (all 7 fit ports under 37%); every median from 5+ shops; no min or max value key. No domain stem or shop-name word of q01-q20 in git HEAD or public/aquarium (one stem and two name words are common Romanian words for an aquarium keeper, aquaria and ponds, as in rounds 1-2). One shop over 50% of products: no (20.7%).
- Data unchanged since round 1 (6,270 raw rows); robots recorded; no POST; no paid API call (AI reads `claude-desktop-agent`).

### Round 2 fixes re-checked
1. Value conflicts: done. The cascade filter («80 - 140l» title, «max 45L» page) gives unknown for all 5 buyers; the smaller canister filter now reads its own «până la 80 l» (fits 60 l and 25 l, blocks 112 l); «mai mari, de până la N l» is not read. Not done: «60–120 l» as min and max (doubtful fit above).
2. light_tank_cm: done. The «35-450cm» lamp has no light value (unknown); 0 light values over 200 cm.
3. Scope: pond pumps and pond filters done (role `drop`, scope 2,436 -> 2,169). Garden and DIY items in aquarium roles: not done (drill, irrigation programmer, about 46 more in one general shop).
4. terms.md counts: done.
5. Held-out set: not done (line 9 OPEN).

### Fixes needed (none blocks the PASS; most important first)
1. Make one aquarium held-out set so line 9 can pass.
2. Keep the general DIY shop's non-aquarium items out of aquarium roles (heating and borehole pumps, crop fertilizers, garden soil, sanitary taps and fittings, power tools, irrigation programmer, kitchen and baby devices, respirator and car filters, ceiling LED panels), and pet brushes out of aquarium_cleaning. Tests first.
3. Read «Volum acvariu recomandat: 60–120 l» (AI read or spec) as min and max, so a 25 l tank gets the below-min warn.
4. hose_mm: a title size («M - 13mm», for 12/16) against a page «Furtun adecvat - 16/22 mm» should give unknown, not a block; and extend `rated_volume_conflict` to two different maxima on one page («max. 150 L» and «maxim 300L»).

## Review network (2026-12-31, round 5)

HEAD 4bcc3aa, 9 shops, builds taken from the build cache, verdicts from `views.matches`. 16,500 matches: fits 939, block 902, warn 249, unknown 14,410. Read only: nothing changed in the repo or data folder.

**Verdict: PASS on the false-fit gate. 0 false fits found. 1 false block (found by a code check, not by the random sample).**

How read: all 939 fits (498 products) as one compact line each (title, extracted values and quotes, conflict flags), plus code checks and page snippets for selected ones; full page text was NOT read for every product. Blocks: seeded sample of 60 of 902, plus a code check of the category over 230 category-blocked products. Unknown: seeded sample of 40 of 14,410, with page snippets.

| Check | Result |
|---|---|
| Block from a missing value | 0 of 902: PASS |
| public/network (fit_funnel, market_gap, value_sources) = fresh build | equal, except time and commit (public says b6ef535): PASS |
| Shop names or domains in public/network | 26 terms, 0 hits: PASS |
| `measure.check --no-save` n02 | holdout 57/60, final 48/50, 0 false allows: PASS |
| `measure.check --no-save` n05 | holdout 51/60, final 42/43, 0 false allows: PASS |

No aggregate moved over 1 point. pytest and the other «Done for one market» lines were not run.

### Round 4 «Fixes needed», re-checked
- Coax sleeve in RJ45 roles: gone (n17 «Manson sertizabil ... CAP-R» is connector_adapter, no verdicts). Some coax/RCA parts sit in role access_point (n06, n17), no verdicts.
- PDU buyers: non-PDU parts 2,136 unknown, 0 fit or block. Gone. Blocks 1,307 -> 902.
- Device buyers and shelves: the 2U «caut un rack» buyer has 0 shelf fits (33 unknown, 3 block). Gone. Fits 956 -> 939.
- Minor: F connectors, PC fan, DIN and lighting rails, blank frame fixed; cat5 value exists (3 n11 cords). Not changed: fit_funnel text on «no fit port» (in known_gaps); rounds.json still has 0 rounds.

### Fixes needed (most important first)
1. **False block, category conflict.** n06 «Mufa ecranata RJ-45 UTP Cat.6 tool-less ... TC-K06C6A»: the page says «mufa Keystone Cat6A ecranata»; the title gives cat6 and blocks the Cat6A buyer. Want «Nu știm». Fix: `knowledge/network/pack/attr_synonyms.json` `category`: title vs description mismatch (cat6 / cat6a) gives the «scrie două diferite» conflict; test in `tests/packs/test_network_pack.py`.
2. **n04 shelves, 16 products:** message says the page has no shelf depth, but it states «Adâncime utilă: N» (280-960 mm). Fix: `attr_synonyms.json` `device_depth_mm`: read «Adâncime utilă: N mm» for role rack_shelf only (on a rack it is usable depth).
3. **Rack depth unread:** 26 rack products carry «adâncimea rackului» unknown; seen: n02 «530x400» (8), n04 «520x450» (8), n05 «600x450x910mm / Adâncime: 450mm» (4), n17 «542X400». Fix: `rack_depth_mm` title pattern: widths 520/530/542 and three-part WxDxH.
4. **n05 switches, 11 products:** «L × H × D: 440 × 44 × 220,8 mm» unread. Fix: `device_depth_mm` pattern for a labelled L×H×D order.
5. **Outer diameter:** 9 n02 patch cords with «OD4.0mm» in the title say no diameter. Fix: `outer_diameter_mm.re`: add `\bOD\s?(\d+(?:[.,]\d+)?)\s*mm`.
6. **Small:** «19 inch/inchi» not read (3 n05 MikroTik switches); plug AWG unread (3 n02 plugs, «23AWG, 24AWG», «23 AWG până la 22 AWG»); one n02 boot «diametru maxim de 6.50mm»; n04 cable organizer «70 mm (adâncime x lățime x înălțime)».

In the unknown sample: 4 clear misses of 40, 3 more with unlabelled dimension strings. All stay «Nu știm»; no wrong verdict.

### Doubtful (not counted, lead to decide)
- CCA cable: 13 fits on 6 products for installation buyers, no warning (n02 «Cablu FTP cu sufa Cat6 exterior CCA»). Known gap, no rule. Suggested: a warn rule in `knowledge/network/pack/engine/rules/`.
- Buyer 4 (30U, 300 kg floor rack): 19 shelf blocks compare the whole 300 kg load with one shelf («duce 60 kg»). N6 says shelves are judged by load; suggested: «Nu știm» when the buyer seeks a rack.
- n05 «Prelungitor Rackabil UPS/IEC/C14, 8 Prize Schuko» fits the Schuko buyer, but its input is C14.
- Outdoor insulated 600x600 cabinets fit the device buyer on outer depth only.
- Solid-core rolls fit the stranded patch-cord buyer (accepted before).

## Review craft (round 4)
Measured at HEAD 4bcc3aa on the 36 cached builds (36 of 36 cache-key hits), matches view: 62,625 fits, 7,415 warn, 21,467 block, 177,557 unknown; 48,306 products. Read only, no network. Verdict: **FAIL** (59 false fit verdicts, plus 120 false blocks; round-3 fixes 3 and 4 are only partly done).

### Round-3 fixes in today's verdicts
| # | item | result | counts |
|---|---|---|---|
| 1 | size list is no value | GONE | the two 36m products have no diameter, 0 fits; no size list left in a fit cord, elastic or wire |
| 2 | closed rings | GONE | 18 products in `closed_ring`, 0 fits; no soldered or closed wording in a jump_ring fit |
| 3 | finished cords with a clasp | **PARTLY** | 55 in `finished_cord`; 19 products of 21m «Snur pret-a-porter ... - x3» are still `cord`, 36 fits (page: «accesorii de inchidere si prelungire») |
| 4 | bag hardware, crimp beads, bead tips, hooks, chain tab, purse frame, key rings | **PARTLY** | all moved, except 3 carabiners still `jewelry_clasp`, 12 fits (33m «Carabină metalică stea 12 mm», «Carabină trifoi»; 23m «Carabine ... gaura 8.5mm», category «Articole breloc») |
| 4 | leather clasps warn on thin cord; locket inner diameter is no hole | GONE | 17m «pt piele» clasps warn; the 22m locket reads 2 mm |

### What was read
All fits by title and value: cord_end (20 products), jump_ring (41), crimp_end (12), headpin (88), jewelry_clasp (102), elastic_cord (89). Sample of up to 6 per buyer x role (seed 20261231) for cord, beading_wire, seed_bead, bead_cap, finding, connector, pendant, bead, jewelry_blank, earring_hook (18 to 36 products per role). All 149 titles of closed_ring, finished_cord, bag_hardware. The rest was only grouped by pattern (hole >= 6 mm, title wording, no-hole blocks). Blocks: a sample of about 60 lines.

### False fits (59), most important first
1. **Hole set to a cabochon seat: 4 products, 24 fits.** 17m «Link pt cabochon ..., interior d:10 mm», «Charm pt cabochon, interior d:8 mm», «Linkuri pt cabochon ... d:8 mm»; 33m «Bază pandantiv rotund 25 mm» («diametru interior de 25 mm», 1.8 mm deep). Buyer reads «trece prin gaura de 25 mm».
2. **Headpin head smaller than the bead hole: 15 fits** (2 mm bead buyer). The head is 1 to 1.9 mm, so the bead slides off (24m «... 30x0.6mm, bumb 1.8mm», 21m «bila: 1.6mm», 26m «diametrul bilă 1 mm»). 6 more have a head of exactly 2 mm (doubtful, not counted). Rounds 1-3 did not test the head.
3. **Disc diameter read as hole: 2 products, 12 fits.** 52m «Link banut ... 2 gauri 16.50mm grosime 0.3mm», «... doua gauri 21mm». The page gives no hole size.
4. **Bead size read as hole, 1 mm cord buyer: 8 fits.** 23m: 4x «Mărgele de sticlă 3mm gaură 1mm», 2x «gaură de 4 mm, 0,8 mm», «gaură de 3mm, 1mm», «Shamballa 6mm» (text «gaură 6mm ciclam 1mm»). A 1 mm cord does not pass a 0.8 or 1 mm hole with clearance.

### Wrong value, verdict true by luck (not counted)
- The same 23m reading hits 61 products and 366 fits, for example «silicon cu gaură de 20 mm, 2 mm» says «gaura de 20 mm».
- 24m «Mix perle sticla 4-12 mm»: spec «Orificii: 80» gives an 80 mm hole (6 fits).

### False blocks (120)
- 17m «Distantiere Rhinestone cu cristale ... 6 mm, 10 buc»: 11 spacer beads, 66 blocks. The page says nothing about a hole; only the word «rhinestone» blocks.
- 21m «Baza pandantiv ... pentru perla ... cu un orificiu»: 5 pendant bases, 30 blocks. The one hole belongs to the pearl, not to the base.
- 39m shank buttons «fata decorativa nu are gauri de coasere» (sewn through the shank hole): 2 products, 12 blocks.
- 22m «Mărgele cabochon rășină trandafir 23mm», page «gaura 2 mm»: 6 blocks. 24m «Distantier ... SLIDE ... cu rhinestone»: 6 blocks.

### Doubtful
- Magnetic tube clasps with no leather wording (mostly 23m «gaură 5mm / 8mm»): 10 products, 40 fits tell a thread of at most a third of the tube that it passes the «ochi». The thin warn does not reach jewelry_clasp.
- 21m «Perle Ideal cu un orificiu» is blocked as half-drilled. Plausible; the page does not say «half».
- 28m «Inchizatoare toggle decorativa» moved to bag_hardware with no category or text to confirm it. No other good product was found in the three new roles.

### Other checks
- No block on a product with no port value (0 of 21,467). The 66 spacer blocks do rest on a title word, not on a statement.
- public/craft: market_gap, fit_funnel, value_sources equal a recompute from the cached builds (build_commit and generated_at left out). Pairs 30,291, missing 16,628 (54.9%), 36 shops. index.json not recomputed.
- Shop names: 619 domain and name strings against the 4 public files; 1 hit, the common word «shop».
- `measure.check --no-save` (run together): 17m 53/58 and 50/57; 19m 47/52 and 50/56; 22m 53/60 and 55/60; 24m 33/40 and 47/53. **0 false allows**, no move over 1 pp. pytest and the evidence URLs were not re-run.

### Fixes needed (most important first; a test first for each)
1. `pack/attr_synonyms.json` (the «diametru interior / interior N mm» hole pattern, line 30 and the `re` lists near line 289): veto when the title has `cabochon` or `baz[aă] pandantiv`, or the text gives «adâncime».
2. Same file, `hole_mm`: «gaur(ă) (de) A mm, B mm» with B < A, or a title «gaură B mm» against a text A: take unknown (or the title), never A. «N/doua gauri X mm» on a «link / banut»: unknown. A number with no unit above 30 («Orificii: 80»): unknown.
3. Headpin: read the head size («bumb / bilă / bobiță N mm»); in `pack/engine/rules` block or warn when head <= bead hole.
4. `attr_synonyms.json` not_strung (line 179): exclude «distan[tț]ier», «m[aă]rgele», any text with «gaur(a) N mm»; «pentru perla ... cu un orificiu» describes another item; shank buttons («cu picior») are strung through the shank.
5. `pack/role_rules.json` finished_cord: add «pr[eê]t.a.porter», «accesorii de închidere».
6. `role_rules.json` bag_hardware: «carabin» in a «poșete, genți» or «breloc» category. Apply the thin-cord warn to magnetic tube clasps («închiz* magnetic* ... gaură N mm»).

## Review 3dprint (2026-12-31, round 3)
Review agent, HEAD 4bcc3aa, tonight's cached builds (11 shops, 6,623 products) and public/3dprint. Read only, no network. Verdict: **PASS: 0 false fits found** (round 2: 49). 14,610 verdicts: fits 2,280, warn 436, block 4,822, unknown 7,072.

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 11 built shops (p01-p03, p07-p14). |
| 2 | PASS | 6,623 built; all 11 shops have 400+. |
| 3 | PASS | publishable; ports shops_counted 8, 8, 8, 9, 4, 8; medians 86.5, 87.7, 82.1, 19.7, none, 4.7. |
| 4 | PASS | market.publish into scratch equals public/3dprint in all 4 files (stamps left out). |
| 5, 6 | PASS | 13 rules (practice 7, list 4, standard 1, physical 1); every evidence_id exists. |
| 7, 8, 9 | OPEN | not run in this review (pytest, ai uncovered, measure.check). |
| 10 | PASS | scope 3,486. |

### Round 2 fixes re-checked
- High-temperature filament with no print temperature: 42 PEI/PEEK/PEKK/PPSU/PPS/PPA products, 0 fit/warn for buyers 0, 2, 3, 4. Gone. PPSU as a bare line: 0 fits.
- Ordinary PLA/PETG/ABS got no «nu știm» from that rule; their unknowns come from missing temperature, diameter or bed.
- «0.5 mm minim»: 32 products, no fit for the 0,25 buyer (10 warns). CF/GF with no abrasive value: 0 fit/warn. «Temperatura suportului»: read, warns.
- Inferred values: 81, none says «pagina scrie». 
- General electronics: partly gone. p13 keeps some (soil humidity sensor, steam engine kit, TRS audio cable, dust sensor, LEGO motor) in printer_part. No verdicts; scope count only.

### New false-fit search (what was read)
- All 106 resin fits (title, value, quote): all resin, 405 nm or both. 23 rest on one shop's boilerplate «de regulă 405 nm» (AI read): doubtful, accepted.
- All nozzle fits and warns: family matches (V6 / Nextruder); MK8 and Volcano only warn.
- All 90 AI-based fits of the 0,25 mm/240 °C and 300 °C buyers (45 products, 28 quote groups). Seeded sample (20261231) of 241 other filament verdicts, 233 products.
- 4,829 block reasons grouped by rule (not each read): technology 2,959, diameter 1,812, temperature 41, hardened 17; none from a missing value. The 2.85 buyer's diameter blocks: title says 1.75.

### Risks (doubtful, not counted as false fits)
- PA, PC, PAHT with no print temperature still fit V6/Nextruder. One PC CF10 page shows 270-310 °C, not read.
- Wood/marble/glitter with no page minimum fit the 0,25 buyer (13). A wood sample fits although the full spool says min 0.6.
- Cleaning filament and «Filament Buffer» items are in role filament.

### Fixes needed (most important first)
1. Lost warning, bed: 39 products (26 p08, 13 p01; 35 PETG, 4 PLA) fit the bed ≤60 °C buyer while the page states one bed temperature above 60 («Temperatura patului 80 °C», «Temperatura pat: 90°C»). `bed_temp_c` is empty. Fix: `pack/attr_synonyms.json` bed_temp_c reads a single number.
2. False «abraziv» warn: about 23 p01 ASA/ABS products, from «Post procesare ușoară cu hârtie abrazivă». The brass buyer gets a warning, the 0,25 buyer «nu știm». Fix: the abrasive «yes» pattern in `attr_synonyms.json` excludes «hârtie abrazivă» and sanding text.
3. Role: drop sensors, kits, audio cables and LEGO motors from printer_part (`pack/role_rules.json`).
4. Run line 9: `measure.check p08 --no-save`.

## Review aquarium (2026-12-31, round 4)
Review agent, HEAD 4bcc3aa, tonight's cached builds (13 shops, 4,139 products) and public/aquarium. Read only, no network. Verdict: **FAIL: 6 false fit verdicts (4 products)**, plus 14 clear false blocks. fits 1,055, warn 703, block 659, unknown 5,873.
The 6 are a judgement: the page gives two maxima, and rule W3 says two maxima must give «nu știm».

### Done for one market
| # | result | measured (how) |
|---|---|---|
| 1 | PASS | 13 built shops. |
| 2 | PASS | 4,139 built (was 4,616); 8 shops with 200+. |
| 3, 4 | PASS | publishable; 5 ports, shops_counted 9-13; medians 91.4, 72.0, 69.2, 75.7, 55.0; republish into scratch equals public, 4 files. |
| 5, 6 | PASS | 17 rules (list 8, practice 6, physical 2, standard 1); every evidence_id exists. |
| 7, 8, 9 | OPEN | not run here (pytest, ai uncovered, measure.check); no held-out set. |
| 10 | PASS | scope 2,102. |

### What was read
- All 439 products with a fit (title, role, buyers, values; page text only for suspects). Warns were not all read.
- 60 seeded blocks of 659 with quote; all hose (34) and thread (5) blocks; the quotes of all 72 water-type block products. No block without a quote or a product value.

### Fixes needed (most important first)
1. **False fits, two maxima.** q07 Oase BioMaster2 250/350/600/850 Thermo: «până la maximum 850 L» and «Recomandare: până la 240 de litri» (100, 120, 180, 240). The maximum wins. Fits above the recommendation: 850 → 400 l; 600 → 240, 400 l; 350 → 240 l; 250 → 240, 112 l. Fix: `pack/attr_synonyms.json`: read «Recomandare: până la N de litri» as a second maximum, so `rated_volume_conflict` gives «nu știm».
2. **False block, same cause.** q15 Oase BioMaster Thermo 2 250: «conceput pentru acvariile de până la 250 de litri» and «Recomandat … până la 100 litri»; 100 wins and blocks 240 and 112 l (2 verdicts). Fix: the «conceput pentru acvariile de până la N» form counts as a maximum.
3. **False blocks, brand read as water type.** «Marin» in the title wins over the page: q12 Tropic Marin Carbon 400 g, q14 Tropic Marin Nitrite/Nitrate PRO Test, q12 Sera Marin Silicate Clear; each page says marine AND fresh; 4 fresh buyers blocked each (12 verdicts). Fix: `attr_synonyms.json` water_type masks «Tropic Marin» and «Sera Marin» in title and brand.
4. **Weak blocks (doubtful, 12+).** q14 Tropic Marin KH, PO4 and Nitrite/Nitrate Test: the only quote is the product name; the basis is the shop category at most. Same mask; they then give «nu știm».
5. **Good product lost.** q14 «Filtru extern Aquael VersaMax 2 cascada» is dropped by the DIY/garden veto `cascad\w*` (title lacks «acvari»). Fix: `pack/role_rules.json` veto exempts «filtru … cascadă».

### Risks (doubtful, not counted)
- Large gear fits the 25 l marine tank on an «up to» value only (canisters 400-1,500 l, a ≤3,000 l unit, two 500/710 l filters).
- Chihiros CO2 diffusers: the family line says 50-200 L, the own row says up to 50 / 100 / 100-200 / over 200 L. The own row is used (correct); Large gets no value at all.
- A CO2 drop-checker liquid, a conditioner refill and a filter medium have role plant_fertilizer; a scale and a calibration liquid are water_test. A precision scale is blocked for fresh water on a «marine reef» sentence.
- Scope: 2,131 raw rows dropped; sampled titles are pet, pond, reptile, fountain goods. co2_regulator has only 2 products; several regulators stay uncertain. One reptile-brand drop may hit a T8 lamp reflector (q02).
- Public files: 304 shop-name stems scanned; the only hit is a common Romanian word. No shop name in public files (both markets).

## Held-out sets for the last eight markets (lead, 2026-12-31)

Written by independent subagents from the raw pages only (no rules read), 50 cases each, `golden/holdout_final.json`. First result, before any fix:

| set | market | correct | false allows |
|---|---|---|---|
| w02 | wheels | 48 | 0 |
| l03 | carbulbs | 43 | 0 |
| i06 | irrigation | 38 | 0 |
| t13 | powertools | 36 | 1 |
| c12 | coffee | 35 | 1 |
| b09 | bike | 31 | 2 |

The 4 false allows are warnings where the set wants a block. The lead read the lost cases as error classes and gave the classes (not the cases) to the fix agents, so a later result on these sets is a weaker proof; a new independent set is needed for a clean one. p07 (3dprint) and q01 (aquarium) run after the fixes of those packs.

## Reviews of the new markets (independent agents, 2026-12-31)
Each review read real products and the verdicts of the engine. The first table of this file holds the current numbers.

| market | round | result | what it found | what was done |
|---|---|---|---|---|
| electronics | 1 | FAIL | false fits | fixed, test first |
| electronics | 2 | FAIL | one false fit (a case with two GPU limits read as one); the markup count in `feed_readiness` was false | fixed; the false file was removed later |
| electronics | 3 (last) | the 10 lines pass | the missing count of `m2` held drives that are not M.2; a stale `feed_readiness` file | fixed in f1df170 and 5e7295e; no review after the fix |
| pets | 1 | FAIL | 2 false fits, about 17 products with false or unsafe blocks | fixed, test first |
| pets | 2 | FAIL | no false fit; `species` counted our own misses as shop gaps; two kinds of false block | fixed; `species` missing fell from 27.7 to 5.4 % |
| pets | 3 (last) | FAIL on line 9 | held-out d04: 4 false allows, d06: 3 (all are warnings where the set wants a block) | open: a block there has no sourced limit |
| chainsaw | 1 | the 10 lines pass | 18 wrong roles, two ports with wrong missing counts | fixed in 3a0ba2f |
| chainsaw | 2 | PASS | 0 false fits in about 170 read; two single products with a false block; one wrong buyer text | fixed in 7f00faa |

`electronics` and `pets` come from the reserve list of the goal file. `chainsaw` is the choice of the lead: Alex has not confirmed it.
Only 11.6 % of the pet girth ranges on the pages say if the number is neck or chest. The port `circ_cm` counts that as missing.
