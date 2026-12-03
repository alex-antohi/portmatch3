# Advisor report: state of portmatch v2 (2026-12-03)

Read-only advisor (model fable). Question: opinion on what the app does, its aggregates, and what is saved in files.
Lead spot-check: the `outer_diameter_mm` leak (network, 2 shops, 160 products, 100.0%) and the `ring_wire_mm` min/max (17.9 / 100.0, label "ring wire mm", no product label) are confirmed in `public/`.

## 1. Corrections to the lead's answers
- Scale: 10 shops, 2 markets: `craft` (6 shops, 33,684 products), `network` (4 shops, 2,896 products). `README.md` is stale (3 shops, ~8-10 min tests).
- `feed_readiness` exists only for `network`.
- The site reads `store/public` (`site/server/market-data.mjs` line 21). The folders are equal today and will drift.
- The review queue has no answers yet: no shop has an `owner/` folder; `value_sources` shows `owner: 0`.
- Three guards, not two: `portmatch/market/common.py` also hides a count when fewer than 2 shops add to it or one shop gives more than 85%.

## 2. Product and data shape
The core is right (fact rows, role, port value with source and quote, generic engine, packs, held-out sets, facts-only storage). The weight is wrong: the per-shop output (`enriched/products.json`, `review_queue.json`, matches view) is the product and has no user. The aggregates are a sales hook.

## 3. Aggregate guards: holes
- Min and max are single-shop values (`craft` `ring_wire_mm` min 17.9, max 100.0 with 5 shops). Re-identifiable in a small known market.
- Two-shop ports leak (`network` `outer_diameter_mm`: 2 shops, 100.0% missing = both shops' exact value).
- Hidden counts can be computed: `network` `fit_funnel` hides `products_role_unknown`, but 2896 − 1866 − 1025 = 5 (the identity is printed in `docs/DATA_API_MORE.md`).
- Headline = one port and two shops: in `craft`, `hole_mm` gives 22,168 of 24,916 pairs; 23m and 24m hold 70% of products. The 85% rule is per shop, so two shops can dominate.
- "Missing" mixes shop gaps with our reading misses; reading depth differs per shop; no recall number is published next to the gap.
- Small bases: `outlets_count` 31 products, 0.0% missing (noise, and a "0% row").
- Placeholder label public: `ring_wire_mm` `label_ro` "ring wire mm".

Who pays: not for the aggregates. A shop owner may pay for their own report (missing values, review queue, fix list). A feed or marketplace tool may pay for enriched attributes. `feed_readiness` is nearest to a paid check.

## 4. Keep / freeze / drop
- Keep: engine, packs, fact rows, held-out sets, build cache, `market_gap`, `fit_funnel`.
- Freeze: `value_sources`, `related_fit`, the DB loader (`tables.py`): no reader.
- Drop: the 15 real HTML fixtures (`tests/extract/fixtures/rows_real_*.html`, replace with synthetic pages) and the AI job inputs (`shops/*/ai/ai_jobs/`).
- Drop from public files: min and max; ports with fewer than 3 shops; rows with fewer than about 100 products.

## 5. Top risks
1. Shop text in git before a push; a history rewrite is much harder after.
2. Re-identification in a market of 4-6 known shops.
3. No user: no owner or buyer has seen a result.
4. `store/crawl/` cannot be rebuilt and has one copy.
5. Legal base of the crawl (database rights, site terms); get advice before public use.

## 6. Advisor's top 3 next steps
1. Clean the repo, then push: remove fixtures and AI job inputs, decide the history rewrite, back up `store/crawl/`, push.
2. Fix the aggregate guards, tests first: remove min/max (keep median), 3 shops per port, a minimum product base, hide a second count when a hidden one can be computed, fix the label; point the site at `public/`.
3. Make one per-shop report from `review_queue.json` and the shop's gap numbers; show it to one real shop owner. Before "21m on its own crawl".
