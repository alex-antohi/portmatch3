> Wave 1 (2026-12-03): `related_fit` is dropped; the related-products parts below are history.

# Plan: snapshot crawl of the craft shops (feed readiness + related products)

State: PLAN ONLY (2026-12-02). Nothing is crawled. Every network step needs the owner's yes (see "Owner's yes").
Source: a read-only advisor report (`model: fable`, no network), saved here before acting on it, plus the lead's decisions at the end.
Background: `docs/MARKET_DATA_DESIGN.md` section E (ideas 1 and 2).

## Goal
A new read-only crawl of the 3 craft shops (17m, 19m, 21m) that keeps:
1. **A page snapshot** (gzip HTML) of each product page, so we can measure feed readiness (schema.org Product in the server HTML) and so later ideas need no new crawl.
2. **The related-products blocks** on product pages, judged by the engine product to product. Wording: «fits», «no proof it fits», «a rule found a no-fit, each with a basis». Never «does not fit» without a rule basis.
Optional in the same pass: facet filter group names on category pages; the 21m cap (30 products per category).

## A. What v1 has

| Shop | v1 crawler | Platform | Finds product URLs by | JSON-LD | Related block | Real rate | Resume |
|---|---|---|---|---|---|---|---|
| 17m | `sites/17m/glue/crawl.py` | custom PHP, `jsonld` | all 2809 locs of `/sitemap-clean.xml`; product = page with a JSON-LD Product (2100 yes, 709 no) | yes, parsed then thrown away | no | 1.48 s/request | no |
| 19m | `sites/19m/glue/prestashop_crawl.py` | PrestaShop 1.7 | `/1_index_sitemap.xml` -> `/1_ro_0_sitemap.xml`, URL regex (3082 URLs, 2167 rows) | none; microdata never checked | no | 1.69 s | no |
| 21m | `sites/21m/glue/crawl.py` | custom PHP, plain HTML | home menu (224 categories) -> first listing page -> first 30 | none (no microdata, no OG) | no; v1 cuts the page at `div_middle_bottom` | 1.55 s | yes |

- No saved HTML of these shops exists. v1 has no knowledge of related blocks, facets or the 21m page-2 URL.
- v1 sends a browser user agent, and `robots_stop` checks only a whole-site disallow (not paths, not Crawl-delay).
- Reuse (port once): `safe_url`, `ld_blocks`, the `BOT` regex, the AI-agent and content-signal reading of `robots_stop`, the three URL-discovery recipes, the 21m resume idea.
- Rewrite: the three v1 fetch loops become one fetcher. Do not port the row parsers now: rows can be made offline from snapshots later.

## B. v2 crawler design

Modules under `portmatch/extract/`:
- `fetch.py`: the one fetcher. GET only. `urllib.robotparser` per URL plus the v1 AI-agent / content-signal rules. Honours Crawl-delay when larger than the delay. One request at a time per host. Retry 2 times with backoff on 5xx or timeout only. A network error (connection reset, a chunked body cut short: `http.client.IncompleteRead`) is a fetch error of that URL: counted in `errors`, the crawl goes on (5 in a row stop it). **Hard STOP** on 403, 429, a bot-check or CAPTCHA page, a redirect to a login, an age gate. Never follows a search, cart, account or form URL.
- `snapshot.py`: writes gzip pages and an index line; resume = "URL already in the index".
- `discover.py`: three strategies: `sitemap_all`, `sitemap_regex`, `menu_listing` (`cap`, `follow_pages`).
- `page_facts.py`: offline. Snapshot -> JSON-LD blocks, microdata and OG flags, related links, facet group names.
- `crawl.py`: `crawl(shop, limit=0, dry_run=False)` + thin CLI `python -m portmatch.extract.crawl <shop> [--limit N]` (at most 10 lines).
- Per-shop adapter is data in `shops/<id>/crawl.json` (strategy, sitemap path, URL regex, listing and related selectors, delay), with a schema. Selectors and shop words stay out of the engine.

Outputs (`store/crawl/<shop>/<YYYY-MM-DD>/`, via a new `paths.crawl_dir(shop, crawl_id)`):
- `pages/<aa>/<sha1(url)>.html.gz`
- `pages.jsonl`: `{url, final_url, key, kind: product|listing|other, status, fetched_at, bytes, gz_bytes, sha256, file}`
- `page_facts.jsonl`: `{key, url, kind, jsonld: [raw blocks], jsonld_types, has_microdata_product, og_type, related: [{block, href, key}], facets: [group names]}`
- `crawl_notes.json` (format 2): counts, STOP reason, robots.txt text and hash, delay, user agent, seconds.
- Size estimate (measure in the dry run): 10-35 KB gzip per page; about 200-400 MB in total.
- Schemas: `schema/crawl_pages.schema.json`, `crawl_page_facts.schema.json`, `crawl_notes2.schema.json`, `shop_crawl.schema.json`.
- `shops/<id>/raw/` gets nothing new (`normalize` reads every `*.jsonl` there). `raw/products.jsonl` stays untouched, so no `expected_v2.json` hash changes. New data joins products by `portmatch.ids.key(url)`.
- `store/` is "rebuilt any time", but snapshots cannot be rebuilt: the README must name `store/crawl/` as the exception.
- New product rows from snapshots (for example a full 21m) would be a new raw version: offline row parsers, a new baseline, new AI answers. That is its own task, not part of this plan.

## C. Related products
- **Finding the block**: unknown for all 3 shops. The dry run gives the sample: 5 product pages per shop from 5 categories (15 pages), read by hand. Hypotheses only: 19m PrestaShop blocks (`product-accessories`, `product-miniature`); 21m the zone after `div_middle_bottom`; 17m unknown. A block drawn by script or XHR is skipped and counted (`blocks_script_only`), with no extra request.
- **Link -> product**: drop query and fragment, `portmatch.ids.key(href)`, look up in `data/products.json`; no match -> `target_not_in_build` (large on 21m, a sample).
- **Engine**: today it judges product x buyer case only (`evalFit(p, host)`); the craft pack has no `port_pairs`, so `pairs.json` is empty. Smallest change, no `engine.js` change:
  1. `knowledge/craft/pair_slots.json` (beside `hosts.json`, not in the pack, so no `pack_used.json` hash change): maps (role, product port) -> buyer slot, each row with a basis. Example: a cord's `diameter_mm` -> slot `cord_mm`.
  2. `portmatch/build/pair_fit.py`: `judge_pairs(build_dir, pairs)` builds host(B) from B's final values, evaluates A vs host(B) and B vs host(A), returns `fits`, `warn`, `block`, `no_proof` or `no_check` (no rule joins the two roles).
- **Public file** `store/public/<market>/related_fit.json` (pooled, `market.common` rules): `pages_with_block`, `links_total`, `links_target_in_build`, `pairs_with_check`, `pairs_fits`, `pairs_warn`, `pairs_no_proof`, `pairs_block`, `no_proof_pct`. Note: «a shop's suggestion is not a fit claim».

## D. `feed_readiness.json`
Per product page, yes/no only: `has_product_jsonld`, `has_product_microdata`; from either: `name`, `image`, `description`, `sku`, `gtin`, `mpn`, `brand`, `offers`, `price_present`, `price_currency`, `availability`, `additional_property`; `fit_port_in_additional_property` (via the pack synonyms). Published: pooled counts and percents over crawled product pages.
Method caveats: a plain GET misses JSON-LD that a script injects, so the field means "in the server HTML"; 21m is a sample; the price value is never read into the file; with JSON-LD in one shop only, most "has X" counts are null (see G1).

## E. Cost and politeness

| Shop | Requests | Time at 1 s delay |
|---|---|---|
| 17m | about 2812 (the 709 non-product pages are categories: free facet data) | about 70 min |
| 19m | about 3341 (with about 255 category pages) | about 95 min |
| 21m sample | about 4823 | about 2.1 h |
| 21m full (optional) | about 400 listing pages + up to 16102 | about 7 h at 1 s, 12 h at 2 s |

- Total without full 21m: about 11,000 requests, about 4.7 h. Shops may run in parallel (different hosts); one host never gets parallel requests.
- robots.txt is re-read at the start and after each resume; a new disallow stops the run.
- Run at night, 22:00-07:00 Romanian time (`--allow-day` for small runs). A full catalogue of a big shop runs over 2 nights with resume; the default is a 500-product sample.
- No paid AI in this plan (only a later full-21m rebuild would need it).

## F. Task cut (disjoint files; hand-made HTML fixtures until the dry run gives real pages; no network in tests)

Wave 1 (parallel, no network):
- T1: `extract/fetch.py`, `tests/extract/test_fetch.py` (fake opener: robots path deny, Crawl-delay, 429 STOP, bot page STOP, login redirect STOP, retry on 503, non-ASCII URL).
- T2: `extract/snapshot.py`, the 2 page schemas, `paths.crawl_dir`, tests (round trip, resume, schema).
- T3: `extract/page_facts.py` (JSON-LD, microdata, OG), `tests/extract/fixtures/*.html`, tests (`@graph`, list, broken JSON, no block).
- T4: `knowledge/craft/pair_slots.json`, `build/pair_fit.py`, tests on a tiny fake build (fits, block, no_proof, no_check, both directions).

Wave 2:
- T5: `extract/discover.py`, `extract/crawl.py`, `shops/<id>/crawl.json` for the 3 shops and its schema; tests with a fake fetcher.
- Lead: review, full tests. **With the owner's yes**, the DRY RUN: 21m `--limit 20` (robots + home + 2 listings + 20 products), then 20 pages on 17m and 19m. Check sizes and STOP behaviour. Read 15 pages by hand for related blocks, facets, the 21m page-2 link, 19m microdata. Save 2 trimmed pages per shop as fixtures.

Wave 3 (after the dry run):
- T6: related and facet readers in `page_facts.py`, selectors in `crawl.json`; tests on the real fixtures.
- T7: `market/readiness.py`, schema, tests. T8: `market/related.py`, schema, tests.
- Lead: add both names to `market/index.py` and `docs/DATA_API_MORE.md`. **With the owner's yes**, the full crawls at night. Then `page_facts`, the makers, and a hand check before anything goes public.

## G. Open questions for the owner
1. JSON-LD is in one shop of three: the readiness counts will be null or derivable. Publish only «X din 10 pagini de produs nu au marcaj de produs în HTML», or wait for 5 shops?
2. Full 21m (16k requests, 7-12 h)? Without it, most related links on 21m point outside the build. With it, a new raw version and paid AI reads follow.
3. Related blocks may be script-drawn or absent. OK to drop idea 2 for that shop?
4. Snapshots hold full shop pages (200-400 MB, not in git, not rebuildable). Where is the backup, and how long do we keep them?
5. `warn` in related pairs: its own count, or folded into «no proof»?

## Lead decisions (2026-12-02)
- **User agent: an honest bot name** (for example `portmatch-research/2 (read-only; +contact page)`), not the v1 browser string. A browser string to look like a person is close to passing a bot check (hard rule). If a shop blocks the honest name, that shop STOPS; we do not switch agents.
- **Crawl config lives in `shops/<id>/crawl.json`**, not inside `shop.json`: the P2d task edits `shop.json` (one-line notes, `crawled` field), and the build must stay blind to crawl config.
- **`pair_slots.json` is market knowledge**: each row needs a basis (physical / standard) like the pack rules; the market agent or the lead writes it, with sources.
- robots.txt is checked per path (not only a whole-site disallow), Crawl-delay is honoured, and the fetcher never sends a request to a disallowed path.
- The snapshots stay local (not published, not in git). Only aggregates from them become public, through `market.common`.
- Wave 1 can start without network. The dry run, each full run and the full-21m option each need the owner's yes.

## Dry run results (2026-12-02, with the owner's yes)
20 product pages per shop, honest user agent `portmatch-research/2 (read-only)`. No shop blocked it, no stop, no error, no Crawl-delay in any robots.txt. Snapshots: `store/crawl/<shop>/2026-12-02/` (local only).

| Shop | Requests | s/request | Page KB raw / gzip | Product markup in the server HTML | Related block in the server HTML |
|---|---|---|---|---|---|
| 17m | 21 (+70 in a first run, see below) | 1.5 | 285 / 34 | JSON-LD Product 20/20 (name, image, description, sku, offers, price, currency, availability; no gtin, mpn, brand, additionalProperty) | none: the one product slider shows the same 6 products on every page (site-wide promo) |
| 19m | 23 | 1.9 | 396 / 41 | microdata Product 11/20 (no description, gtin, mpn, brand); no JSON-LD | «Produse similare» 11/20 and «Clienții care au cumpărat acest produs au mai cumpărat» 11/20, about 8 links each; «Cele mai vândute» is site-wide (excluded) |
| 21m | 23 | 1.6 | 90 / 11 | none | none (a product page links to no other product) |

- 17m first run: its sitemap lists 231 info, blog and category pages before the first product, so the request cap (70) stopped the run cleanly with 0 products. Fix: a sitemap `<priority>` filter (`product_priority ["0.9"]`; all 2086 current-build products have 0.9). The second run reached 20 products in 21 requests.
- Facets: not seen. 21m filter boxes are empty in the server HTML; 17m and 19m category pages were not fetched (listings are deferred in a limited run). 21m page-2 link: not in the server HTML.
- Full-crawl estimate: about 250 MB gzip (17m about 72 MB, 19m about 126 MB, 21m sample about 51 MB) and about 4.5 h (17m about 55 min, 19m about 100 min, 21m sample about 2.1 h).

### What this means for the public files
- **related_fit.json cannot publish with these 3 shops.** Only 19m has related blocks, so every pooled count comes from one shop and `market.common.pooled` returns null. Keep the code (wave 3 T6/T8) for later, when 2 or more shops have related blocks; until then it is at most a private finding for one shop owner.
- **feed_readiness.json can publish a few numbers.** Product markup comes from 2 shops (17m JSON-LD, 19m microdata), so «has product markup» passes the privacy rule. gtin, brand, mpn and additionalProperty are 0 everywhere, so those zeros publish: no shop gives a fit value as a structured product property. 21m has no markup at all.

## Wave 3 state (2026-12-02)
- Related-products reader (`page_facts` `related`, `related_blocks_found`) and `market/related.py` (`related_fit.json`): built. Not publishable while fewer than 2 shops have related blocks (today only 19m).
- Filter reader (`page_facts` `facets`, `facet_values_count`; listing pages now get facts): built and tested on generic fixtures. `facet_selectors` stays null for every shop until real category pages are read by hand. 19m `listing_url_regex` set from the saved sitemap (249 category pages). 21m's filter boxes are empty in the server HTML.