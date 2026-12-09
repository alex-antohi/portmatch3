# More public market data for the site (design, 2026-12-02)

> Wave 1 (2026-12-03): `value_sources` and `related_fit` are dropped. Text about them was cut;

Advisor report (read-only, `model: fable`) on the owner's request "more data for the presentation site", saved before acting on it. Lead decisions are at the end.
All numbers come from the builds in `store/shops/{17m,19m,21m}` (2026-12-02, 8,866 products), before P2c.

## Key facts found in the build data
- `data/products.json` keeps a finer source. Each `page` value has `where`: `title`, `desc`, `spec`, `spec: <key> (key map ...)`, `spec: ... (learned key ...)` or `variants: ...`.
- The matches view (`build/views.py`; it was the file `data/matches.json`, key `cars`) is product x 9 reference buyers (key `buyers`). It has `verdict` and Romanian `reason` text only. No structured reason code. `unknown` mixes "value missing" and "buyer case not related".
- `review_queue.json`: every owner item has `impact` 1 (one item per product). Only same-title items go to 2-7.
- `data/pairs.json` is empty in all 3 shops.
- v2 has no crawler. The crawlers are per-shop glue scripts in v1 (`../portmatch/sites/<id>/glue/*_crawl.py`). Raw HTML is not kept. 21m is a capped sample (30 per category: 4,599 of 16,102 products).

## A. New public files (1 file + 1 index)

Common rules for both: pooled counts only. No min/median/max and no per-shop rows while a market has fewer than 5 shops. A market needs 3 shops or more. A count is published only when 2 or more shops add to it and no shop gives more than 85% of it; else the field is `null`. Same top fields as `market_gap.json`: `schema_version`, `market`, `market_name_ro`, `publishable`, `reason`, `method`.

### A1. `store/public/<market>/fit_funnel.json`
Source: `data/products.json` (`role`, `ports[*].source`, `ports[*].value`), the matches view (`matches[].product`, `verdict`, count of `buyers`), the pack ports through `gap.fit_ports`.

| Field | Meaning | Before P2c |
|---|---|---|
| `funnel.products_total` | all products | 8,866 |
| `funnel.products_role_unknown` | `role == 'uncertain'` | 407 |
| `funnel.products_no_fit_port` | role known, role carries no listed fit port | 3,487 |
| `funnel.products_checkable` | role carries 1 or more fit ports (not `not_applicable`) | 4,972 |
| `funnel.products_no_value` | checkable, no value for any fit port | 2,736 |
| `funnel.products_all_values` | checkable, a value for every fit port | 2,236 |
| `funnel.products_with_answer` | has a value AND 1 or more verdicts in fits/warn/block | about 2,226 |
| `funnel.no_value_pct` | `no_value / checkable` | 55.0 |
| `checks.reference_buyers` | reference buyer cases (equal in all shops, else error) | 9 |
| `checks.fits`, `warn`, `block`, `decided` | verdict counts over products with a value | about 9,400 / 1,150 / 1,700 |

`unknown` check counts are not published: they mix "not related" with "missing".
Site wording: "For N products a buyer cannot get a fit answer, because we found no value." Never "does not fit" for those. `block` may show as "the engine found a no-fit, each with a rule basis", never as a shop fault. `products_no_fit_port` means "our rule pack has no fit check for this type", not "needs none". `products_total` is never the base of a headline percent.

### Index: `store/public/<market>/index.json`
`{schema_version, market, files: [{name, file, schema_version, publishable, generated_at}]}`, written by the lead's `portmatch/market/index.py`.

## B. Dropped ideas
- **Pareto of owner answers**: `impact` is 1 for all 3,369 owner items. No curve exists. It needs the queue to group products by family first (upstream work).
- **Spelling chaos**: the matched span is not kept (`value.q` holds the whole title or sentence). It needs a parser change in `portmatch/text`.
- **Thin descriptions**: description length is a crawler effect (17m reads the JSON-LD description), not a page fact.
- **Raw fields**: `stock` real in one shop only; `brand` empty everywhere; `variants`/`options` empty; `price_old` is a price (forbidden); duplicate titles 98% from one shop.

## C. Implementation cut
1. Lead: `portmatch/market/common.py` + `tests/market/test_common.py` (load_market, method_base, pooled, write_public, read_matches). Imports from `gap`, never changes it.
2. Agent 1: `portmatch/market/funnel.py`, `schema/fit_funnel.schema.json`, `tests/market/test_funnel.py`. CLI `python -m portmatch.market.funnel <market> [--out PATH]`.
4. Lead after: `portmatch/market/index.py`, `schema/public_index.schema.json`, `tests/market/test_index.py`; the spec doc; one README line.

## D. Site impact (the site session owns `site/`)
- The site server keeps a hard-coded allowlist: file name -> schema file (`market_gap`, `fit_funnel`). It reads `index.json` only to learn which files exist, and never opens a name outside its allowlist.
- Schema check and leak-string check on every file. New route: `api/markets/<id>/<name>.json`.
- `publishable: false` or a `null` field shows no number.

## E. New-crawl data, ranked (each needs the owner's yes before any crawl)

| # | Idea | Sales value | Effort | Crawler change | Risk |
|---|---|---|---|---|---|
| 1 | Keep the page snapshot + JSON-LD Product completeness (gtin, brand, availability, additionalProperty) | High ("ready for Google and AI shopping?") | Low | Save the `ld+json` blocks (better: gzip HTML) per product row; no extra request | Low; some platforms inject JSON-LD by script |
| 2 | Related-products blocks judged by the engine | High (most vivid) | Medium | Parse the block per platform; the product-product path must work (`pairs.json` is empty now) | Only "no proof it fits"; XHR blocks skipped; "related" is often not meant as "fits" |
| 3 | More shops in the market (5 or more) | High (unlocks spread, per-port rows, removes nulls) | High per shop | New glue per shop | Paid AI cost |
| 4 | Facet filters on category pages | Medium | Low-medium | GET category pages, store filter group names, map to ports | Script-drawn facets; publish only as a share with 5 shops |
| 5 | Full crawl of 21m (remove the 30-per-category cap) | Medium (honest base) | Low | Remove the cap; slow rate | 16k requests on one shop |
| 6 | Monthly re-crawl for trends | Medium, later | Low per run | Stable product ids, dated outputs | A change can be our reader, not the shop |
| 7 | New markets (bike, fishing) | Very high reach | Very high (new pack) | New glue + pack | Long |
| 8 | Images with a size scale | Low | High | Image fetch + paid vision | Paid |

Do 1 with any next crawl: with stored HTML, later ideas need no new crawl.

## F. Risks and questions for the owner
1. `market_gap.json` holds `missing_pct_min/median/max` with 3 shops: those are the 3 exact shop values. Null them under 5 shops (schema version 2)? (Owned by the market_gap owner.)
2. 21m is a capped sample. The method text must say it. Pooled numbers weigh shops by crawled count.
3. The funnel headline (55.0% of products) nearly equals the gap headline (54.8% of pairs). The site uses one headline, and the funnel for the buyer story.
4. "Under 1% in a spec field" depends on the crawlers. Check a few pages of 17m and 21m by hand before the claim goes public.
5. Is the 85% dominance rule fine? It hides the conflict count today.

## Lead decisions (2026-12-02)
- Build A1 and the index as designed. Agents start now on fake builds; the real files are made only after P2c lands and the shops are rebuilt.
- F1 goes to the market_gap owner (the P2c lead session).
- The 85% rule and the 5-shop spread rule stay until the owner says otherwise.
- New crawls (E) wait for the owner's yes.
