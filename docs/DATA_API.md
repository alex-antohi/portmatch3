# Data API for the presentation site

This file is the data contract for the site agent. The site reads files. It calls no service.
The numbers in the examples come from a real run on the market `craft` (3 shops, 2026-12-02).

## 1. `market_gap.json` (public)

**What it says.** For each port that matters for fit, how many products of a market do NOT state it, where other shops of the same market do state it.
It is aggregate and anonymous. Prospects can see it.

**File.** `public/<market>/market_gap.json` (in git, not in `store/`). Schema: `schema/market_gap.schema.json`. Code: `portmatch/market/gap.py`.

**Regenerate.** Build the shops of the market first (`python -m portmatch build <shop>`, then `python -m portmatch.build.export_data <build dir>`).
Then run:

```
.venv/Scripts/python.exe -m portmatch.market.gap craft [--out PATH]
```

The command prints at most 3 lines. It exits 2 and writes no file when the market is not publishable. It exits 1 on a real error (for example a missing build).
Update cadence: run it after each build of any shop of the market. The site reads the newest file.

### Top-level fields

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | integer | `2` now (2026-12-02: `label_product_ro`, `*_definition_ro`, spread null under 5 shops). The site must check it. |
| `market` | string | Market id, for example `craft`. |
| `market_name_ro` | string | Market name in Romanian. |
| `publishable` | boolean | `false`: do not show any number. Show nothing, or a neutral text. |
| `reason` | string or null | Why the market is not publishable. `null` when it is. |
| `headline` | object or null | The one big number. `null` when not publishable. |
| `ports` | array | One row per listed port, sorted by `missing_pct_pooled`, highest first. Empty when not publishable. A port is left out when one shop gives more than 85% of its `products_should_have` or of its `products_missing`, or fewer than 2 shops add to either count (the same rule as every pooled count; stated in `method.notes`). |
| `method` | object | The method notes. The site must show them (or a link to them) next to the numbers. |

### `headline`

| Field | Type | Meaning |
|---|---|---|
| `pairs_total` | integer | Number of (product, port) pairs that should have a value, over all listed ports. |
| `pairs_missing` | integer | How many of those pairs have no value. |
| `missing_pct` | number | `pairs_missing / pairs_total`, in percent, 1 decimal. |
| `ports_listed` | integer | Length of `ports`. |

### `ports[]`

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Port id (an attribute id of the pack). Use it as a key, not as text. |
| `label_ro` | string | Buyer label of the port in Romanian, from the pack («gaura mărgelelor tale»). |
| `label_product_ro` | string or null | Neutral product-side label from the pack («diametrul găurii»). Use it on a market page. Null when the pack has none: then fall back to `label_ro`. |
| `roles` | array | The product types that carry this port: `{id, label_ro}`. |
| `shops_counted` | integer | Number of shops counted for this port (at least 2). |
| `products_should_have` | integer | Products of the counted shops whose role carries the port. |
| `products_missing` | integer | Of those, the products with no value for the port. |
| `missing_pct_pooled` | number | `products_missing / products_should_have`, in percent. |
| `missing_pct_median` | number or null | The same share per shop (each shop counts once), then the median. Only counted shops with 5 or more products that should have the port enter the median (`MIN_PRODUCTS_FOR_MEDIAN` in `portmatch/market/gap.py`, also in `method.notes`); the pooled share counts every counted shop. **Null when fewer than `method.min_shops_for_spread` (5) such shops are left.** Min and max are not published (schema version 2): they would be the values of single shops. |

### `method`

| Field | Type | Meaning |
|---|---|---|
| `shop_count` | integer | Shops in the market. |
| `crawl_date_first`, `crawl_date_last` | string or null | Date range (`YYYY-MM-DD`) of the crawls. Dates only, no names. |
| `missing_definition` | string | What «missing» means. English. |
| `fit_definition` | string | What «matters for fit» and «should have» mean. English. |
| `missing_definition_ro`, `fit_definition_ro` | string | The same two definitions in plain Romanian, for buyers. Show these on the page. |
| `others_write_threshold_pct` | number | A shop counts for a port only if another shop states the port on at least this share of its products (now 20). |
| `min_shops_per_port` | integer | A port with fewer counted shops is not listed (now 2). |
| `min_shops_for_spread` | integer | Min, median and max are given only from this many counted shops (now 5). |
| `data_source` | string | Which file the numbers come from. |
| `build_commit` | string | Git short hash of the code that made the file. |
| `generated_at` | string | UTC time, ISO 8601. |
| `notes` | array of strings | Short extra notes. |

### Example (shortened)

```json
{
 "schema_version": 2,
 "market": "craft",
 "market_name_ro": "Mărgele, fire și materiale handmade",
 "publishable": true,
 "reason": null,
 "headline": {"pairs_total": 4900, "pairs_missing": 2687, "missing_pct": 54.8, "ports_listed": 4},
 "ports": [
  {"id": "hole_mm", "label_ro": "gaura mărgelelor tale", "label_product_ro": "diametrul găurii",
   "roles": [{"id": "bead", "label_ro": "Mărgele"}, {"id": "seed_bead", "label_ro": "Mărgele de nisip (rocaille, Miyuki, Toho)"}],
   "shops_counted": 3, "products_should_have": 4176, "products_missing": 2423,
   "missing_pct_pooled": 58.0, "missing_pct_median": null}
 ],
 "method": {"shop_count": 3, "crawl_date_first": "2026-11-29", "crawl_date_last": "2026-11-30",
  "others_write_threshold_pct": 20, "min_shops_per_port": 2, "build_commit": "b10a3a4", "generated_at": "2026-12-02T15:45:39Z", "...": "..."}
}
```

### Rules the site must keep

- Never show a shop name, a domain, a URL, a product title, a product id or a price next to this data. The file holds none. Do not add them from other files.
- Never show per-shop rows. Only the aggregates in the file.
- If `publishable` is `false`, show no number.
- Show the crawl date range and the shop count with the numbers. Say that the shops were read for learning only.
- Do not round, rank or reword the numbers into claims about one shop. The text says «products that should have the port», not «shops that fail».
- Do not call a missing value an error. «Missing» means our build found no value on the shop's page (spec table, title, description, AI page read). We never guess it.
- Be honest about the limit: a small part of «missing» can be our own reading miss, not the shop's. Do not write «the shops do not write X»; write «we found no X on N% of the products that need it».

### Labels
`label_ro` is the pack's buyer text («gaura mărgelelor tale»). Since schema 2 the pack also gives `label_product_ro` («diametrul găurii») for every fit port; the site shows it and needs no label map of its own.

## The site in this repo
- The site lives in `site/` (its own `package.json` and build). `site/node_modules/` and `site/dist/` are ignored by git; pytest skips `site/`.
- The site server reads `public/<market>/market_gap.json` directly (owner's decision, 2026-12-02: no sync, no copy). It reads ONLY files that match `public/*/market_gap.json`, and it checks each one against `schema/market_gap.schema.json` before it serves it. No other file outside `site/` is read.
- The site does not use `site/data/` for real data.
- `portmatch/` never reads `site/`, and `site/` never imports or runs portmatch code. The site is outside the build and measure loop.

## 2. Other stable data files (internal, per shop, not public)

A site build may read these. They name shops, URLs and products. Never publish them.

**`<build dir>/data/products.json`** (internal, per shop, not public). All products of a shop with their role and their port values. Each port value has a `source`:
`page`, `ai_read`, `inferred`, `owner` (a value), `missing` (no value) or `not_applicable`. Schema: `schema/products.schema.json`.
`market_gap.json` is computed from this file.

**`<build dir>/review_queue.json`** (internal, per shop, not public). The questions for the shop owner: values we cannot prove, conflicting values, disputed fits.
Each item has a question, the fields to fill, the products it covers and an impact count. Schema: `schema/review_queue.schema.json`.

**`<build dir>/data/pairs.json`, `inference.json`** (internal, per shop, not public). The product-to-product ports and the inferred values.
Schemas: `schema/pairs.schema.json`, `inference.schema.json`.

**The ports view and the matches view** (internal, per shop, not public; not files). `portmatch/build/views.py` computes them: `ports(build_dir)` (the ports of the market) and
`matches(build_dir)` (the fit verdicts with their reasons, per product and reference buyer: keys `buyers`, rows `product`, `buyer`, `verdict`, `reason`; format 2).
Debug dump: `python -m portmatch.build.views matches|ports <build dir> --out FILE`. Schemas: `schema/ports.schema.json`, `schema/matches.schema.json`.

The build dir is `store/shops/<id>/`, or `$PORTMATCH2_BUILD/<id>/` when that variable is set. These files are rebuilt at any time and are not in git.
