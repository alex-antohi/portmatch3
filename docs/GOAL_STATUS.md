# Goal status (see GOAL_10_MARKETS.md)

| market | step | review | open |
|---|---|---|---|
| craft | published (36 shops) | not reviewed | deep-research files to check |
| network | published (9 shops) | not reviewed | deep-research files to check |
| wheels | 18 shops built, AI answered, published: 11 ports, 22.9% missing, 2,756 products in scope (current builds) | FAIL (round 1, 2026-12-11): lines 1-7 and 10 pass, line 8 fails (7 AI files missing), line 9 open | terms in 2+ shops 37 of 40; public files stale (built at f9f867b, before round 2); valve_hole rests on 2 shops; no held-out set (see review below) |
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
