# More public data for the site: fit_funnel, index

> Wave 1 (2026-12-03): `value_sources` and `related_fit` are dropped and removed from this file.

This file extends `docs/DATA_API.md` (which holds `market_gap.json`). Same contract style: the site reads files, it calls no service.
Design and reasons: `docs/MARKET_DATA_DESIGN.md`. Numbers in the examples: a real run on `craft` (3 shops, 2026-12-02, before the P2c rebuild; they will move).

## Common to all new files

- Path: `public/<market>/<name>.json` (repo root, in git; `PORTMATCH2_PUBLIC` moves the base). A file is rewritten only when its content, without `generated_at` and `build_commit`, changed. Each file has a strict schema in `schema/<name>.schema.json`.
- Shared top fields: `schema_version` (check it), `market`, `market_name_ro`, `publishable`, `reason`, `method`.
- Privacy rules (code: `portmatch/market/common.py`):
  - a market needs 3 shops or more, else `publishable: false` and no numbers;
  - every count is pooled over shops; a count is `null` when fewer than 2 shops add to it or one shop gives more than 85% of it;
  - spread values and per-port rows appear only with 5 shops or more.
- `method` always has: `shop_count`, `crawl_date_first`, `crawl_date_last`, `min_shops`, `min_contributing_shops`, `max_shop_share_pct`,
  `spread_min_shops`, `data_source`, `build_commit`, `generated_at`, `notes`, plus the file's own English definitions.

### Rules the site must keep (all files)
- All the rules of `docs/DATA_API.md` §1 stay: no shop name, domain, URL, title, product id or price; no per-shop rows; show the shop count and the crawl dates.
- `publishable: false` → no number. A `null` field → no number for that field (do not show 0, do not compute it from other fields).
- Never compute a hidden count as "total minus the other rows". The privacy rule hides it on purpose.
- Missing means unknown. Never write «nu se potrivește» for a product with no value.

## Make the files

Build and export the shops of the market first (see `docs/DATA_API.md`), and run the review queue (`python -m portmatch.review.review_queue <build dir>`). Then:

```
.venv/Scripts/python.exe -m portmatch.market.gap craft
.venv/Scripts/python.exe -m portmatch.market.funnel craft
.venv/Scripts/python.exe -m portmatch.market.sources craft
.venv/Scripts/python.exe -m portmatch.market.index craft
```

Each maker: exit 0 and at most 3 lines; exit 2 and no file when not publishable; exit 1 on a real error. `--out PATH` moves the file (`--dir` for the index).
Run the index last: it lists only files that exist and pass their schema.

## 1. `fit_funnel.json`: can a buyer get a fit answer?

Code: `portmatch/market/funnel.py`. Schema: `schema/fit_funnel.schema.json`. Source: `data/products.json` of each shop and its matches view (`portmatch/build/views.py`, computed, not a file).

| Field | Meaning | Example |
|---|---|---|
| `funnel.products_total` | all products | 8866 |
| `funnel.products_role_unknown` | the build could not tell the product type | 407 |
| `funnel.products_no_fit_port` | type known, but the rule pack has no fit check for it | 3487 |
| `funnel.products_checkable` | the type carries one or more fit ports | 4972 |
| `funnel.products_no_value` | checkable, no value for any fit port | 2736 |
| `funnel.products_all_values` | checkable, a value for every fit port that applies | 2236 |
| `funnel.products_with_answer` | has a value and gets a verdict fits / warn / block from one or more reference buyer cases | 2226 |
| `funnel.no_value_pct` | `products_no_value / products_checkable`, percent | 55.0 |
| `checks.reference_buyers` | reference buyer cases each product is checked against (same in every shop) | 9 |
| `checks.fits`, `warn`, `block`, `decided` | verdict counts over products with a value; `decided` = the sum | 9437 / 1147 / 1218 / 11802 |

`funnel` and `checks` are `null` when not publishable. `role_unknown + no_fit_port + checkable = total`. `no_value + all_values ≤ checkable` (a product with some ports filled is in neither).

Site wording:
- Yes: «Pentru 55 din 100 de produse care pot fi verificate, cumpărătorul nu poate afla ce i se potrivește: nu am găsit valoarea pe pagină.»
- `block` may show as «regula a găsit o nepotrivire, fiecare cu un motiv», never as a fault of a shop.
- `products_no_fit_port` means «nu avem încă o regulă pentru acest tip», never «nu are nevoie».
- Never use `products_total` as the base of a headline percent. Use `no_value_pct`.
- Do not use `no_value_pct` and the market-gap headline as two big numbers: they say nearly the same (55.0% of products vs 54.8% of pairs). Use the gap as the headline, the funnel for the buyer story.
- No `unknown` counts exist on purpose: they mix «not related» with «missing».

## 2. `index.json`: which files exist

Code: `portmatch/market/index.py`. Schema: `schema/public_index.schema.json`.

```json
{"schema_version": 1, "market": "craft", "generated_at": "2026-12-02T18:00:00Z",
 "files": [{"name": "market_gap", "file": "market_gap.json", "schema_version": 2, "publishable": true, "generated_at": "..."}]}
```

`name` is one of `market_gap`, `fit_funnel`. The index lists a file only when it exists, passes its schema and names the same market.

## For the site server (owned by the site session)
- Keep a hard-coded allowlist: name → schema file (`market_gap`, `fit_funnel`, plus `index` → `public_index`). Read `index.json` to learn which files exist; never open a name outside the allowlist.
- Check every file against its schema and run the leak check on each, as for `market_gap.json` today.
- Suggested route: `api/markets/<market>/<name>.json`.

## 3. `feed_readiness.json`: can Google and AI shopping assistants read the product?

Code: `portmatch/market/readiness.py`. Schema: `schema/feed_readiness.schema.json`. Source: the newest crawl of each shop, `store/crawl/<shop>/<YYYY-MM-DD>/page_facts.jsonl` (product pages only; `docs/CRAWL_PLAN.md`). Not a build output: run it after a crawl.

```
.venv/Scripts/python.exe -m portmatch.market.readiness craft
```

Extra rule: every shop needs a crawl with 100 product pages or more (`method.min_pages_per_shop`), so a dry run never publishes. A shop with no crawl makes the market not publishable.

| Field | Meaning | Dry-run check (20 pages per shop, NOT publishable) |
|---|---|---|
| `headline.pages_total` | crawled product pages | 60 |
| `headline.pages_with_markup` | pages with schema.org Product in the server HTML (JSON-LD or microdata) | 31 |
| `headline.markup_pct` | percent | 51.7 |
| `fields[]` | `{id, pages, pct}` in a fixed order: `has_product_markup`, `has_product_jsonld`, `has_product_microdata`, `name`, `image`, `description`, `sku`, `gtin`, `mpn`, `brand`, `offers`, `price_present`, `price_currency`, `availability`, `additional_property` | gtin, mpn, brand, additional_property: 0 |
| `fit_value_as_property` | `{pages, pct}`: pages whose JSON-LD `additionalProperty` names a fit port of the pack | 0 |

All values are yes/no per page; no price value is read into the file. `method.fit_property_definition` says how property names are matched (pack words, whole words; generic words can make the count a little high).

Site wording:
- Yes: «Doar X din 10 pagini de produs au date de produs pe care Google și asistenții AI le pot citi.» and «Pe nicio pagină, mărimea care decide potrivirea (de exemplu gaura) nu e dată ca proprietate structurată.» (only while `fit_value_as_property.pages` is 0).
- Always add: «în HTML-ul trimis de server; datele adăugate de un script după încărcare nu sunt văzute.»
- Never «magazinul nu apare în Google»: markup is one signal, not a ranking.
