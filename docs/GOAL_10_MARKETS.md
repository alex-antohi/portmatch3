# Goal: 10 markets with deep research (Alex, 2026-12-11)

Run by the lead session in a self-paced loop, without asking Alex. A review agent checks this file after each market step.
Numbers from a Fable advisor review (2026-12-11). Never name a shop here or in any file in git.

## Markets (10)
Existing: `craft`, `network`, `wheels`.
New, in order: `carbulbs`, `3dprint`, `aquarium`, `irrigation`, `powertools`, `coffee`, `bike`.
Reserves, in order: `electronics`, `pets`. Excluded: adult, tobacco, supplements, hunting, knives, phones, printer ink.

## Done for one market (the review agent tests each line)
1. Shops: at least 6 built shops with `pack == <market>` and raw rows (5 is the hard floor).
2. Products: at least 2,000 built in total; at least 4 shops with 200 or more each.
3. `public/<market>/market_gap.json`: publishable; at least 4 ports with `shops_counted >= 5` and `products_should_have >= 100`; at least 2 ports with a non-null `missing_pct_median`.
4. `fit_funnel.json` publishable; `value_sources.json` and `index.json` exist and pass their schemas. `feed_readiness` may be not publishable.
5. Engine rules: at least 8. A block rule has basis physical, standard, safety or identity (or a list with a page quote). No block rule with basis practice or premise: those warn or go.
6. Every rule has an `evidence_id` found in `knowledge/<market>/evidence/<market>.json`.
7. `pytest -q tests` passes; `tests/packs/test_<market>_pack.py` exists; the generic-engine and no-shop-data tests pass.
8. AI jobs: no open `ai_*` job folder; `shops/<id>/ai/` holds `category_map.json`, `key_map.json`, `ai_reads.json` for each shop.
9. `python -m portmatch.measure.check <shop>` on 1 shop: 0 false allows with a held-out set; "no held-out set" is reported as open, not passed.
10. Role quality: at least 1,000 products in scope (funnel `products_no_fit_port + products_checkable`). The unknown-role share is reported, not a gate:
    a general shop sells much outside the market (craft 19%, network 20%, wheels 70% on 2026-12-11). Changed by the lead 2026-12-11: the 15% gate failed every market.

## Deep research (files under `knowledge/<market>/`)
- `evidence/<market>.json`: per rule: `id`, `url`, verbatim `quote` (under 15 words), `rules[]`, `read` date. A block rule has 2 independent domains, 1 of them a standard body or a maker sheet; a warn rule has 1.
- `decisions.md`: principles (id, standard name and number, rule ids, basis); every v1 rule with kept / changed / refuted / dropped and why.
- `terms.md`: at least 40 Romanian terms as shops write them (term, port, unit, variants); each seen in the built data of 2 or more shops.
- `rounds.json`, `hosts.json`, `pair_slots.json` as in craft and network; `pack/known_gaps.json` and `open_questions.json` not empty.
- A tolerance has `source` = a quote id or `assumed`; an assumed tolerance never blocks.

## Loop rules
- Order per market: scan 25 candidates, port the pack with tests, research, dry runs then crawls, build and AI jobs, publish, review.
- Caps: 3 scan rounds (75 candidates); 4 work agents and 1 review agent at once; 3 review rounds; about 1 working day per market.
- Swap: under 5 shops that pass the dry run after 75 candidates, park the market and take the next reserve. Under 4 publishable ports after 2 pack rounds, park and report.
- A shop that stops or fails the dry run stays out. No retry another way.
- Finish wheels first; it calibrates the numbers.
- Commit and push portmatch each tested step. The public site (antohi-sevastre) is not deployed by the loop.

## Risks the review agent flags
A shop name or domain in git or a public file; a port row under 3 shops, a median under 5 shops, any min or max, a pooled count over 85% from one shop;
one shop over 50% of a market's products (say it in the method text); a rule, term or tolerance seen in only 1 shop, or tuned to one shop;
a value with no source; missing shown as "does not fit"; an AI read not checked by code; a block rule on practice, premise or an assumed tolerance;
a quote over 15 words, a dead URL, or 2 sources from one domain; robots.txt, bot check or age gate ignored; any POST; any paid API call;
domain words outside `knowledge/<market>/pack/`.

## Status
Kept in `docs/GOAL_STATUS.md` by the loop (one line per market: step, review result, open items).
