# Design: one role catalogue, facts only, last-read info (2026-12-03)

Status: proposal (Alex asked for it on 2026-12-03). Nothing is built yet. Each task below is: a test first, then the change, then the acceptance test.

## Why
1. The role `other` hides what a product is. FIMO clay, yarn and stickers are real products with real names. The roles gate also counts a correct `other` as a miss (22m 93.1%, 23m 94.3%).
2. We keep more crawled material than we need: raw HTML snapshots (`store/crawl/*/pages/`, about 1.4 GB) and full shop descriptions (`shops/<id>/raw/products.jsonl`, in git). Alex's decision (2026-12-03): **keep only facts and aggregates, no raw HTML and no other directly crawled text.**
3. We do not know when a product page was last read, so we cannot tell when a recrawl is needed.

## Part A: one role catalogue
- New file `knowledge/roles.json` (schema `schema/roles.schema.json`). One entry per role, for all markets:
  `{"id": "polymer_clay", "label_ro": "Pastă polimerică (FIMO)", "family": "craft_material"}`.
  Families group roles (e.g. `jewelry_finding`, `bead`, `cord_wire`, `textile`, `craft_material`, `decor`, `packaging`, `network_passive`, `network_active`).
- Each pack names the roles it judges: `knowledge/<market>/pack/scope.json` → `{"in_scope": ["bead", "cord", ...]}`. Only in-scope roles have ports, slots and fit rules.
- Role rules may give **any** catalogue role. A product of an out-of-scope role is shown as "not judged in this market", never as a fit answer (the engine already answers «nu știm» for it).
- The value `other` is removed. Each current `other` rule gets the real role id (`polymer_clay`, `knitting_yarn`, `sticker`, `seasonal_decor`, `sequins`, `feather`, `greeting_card`, ...). `uncertain` stays: it means the rules could not decide.
- The roles gate (`portmatch/measure/golden.py`, `flow/enrich.py`) counts a miss only for `uncertain` or no role: `roles_pct = products with a catalogue role / all products`.
- A test checks: every role a pack or a rule uses exists in `roles.json`; no rule outputs `other`; domain words stay under `knowledge/`.
- Declared change: `roles.json`, `pack_used.json`, `data/*` and the views change in every shop (one entry per file in `expected_v2.json`). Held-out scores must not fall.

## Part B: keep facts, not crawled text
### What we keep (per product, a "fact row", schema `schema/fact_row.schema.json`)
- Identity: shop id, product id, URL, SKU.
- Short factual fields: title (the product's name; the role rules need it), price, currency, stock, brand, category names, image URL (a link only, never the file).
- Spec pairs as the page states them: `{"Orificii": "0.8 mm"}`.
- **Fact snippets** instead of the description: only the fragments (at most 200 characters each) that state a measurement (a number with a unit) or a cue word from the pack (e.g. «fără gaură», «nu se poate înșira»). The pack lists the cue words (`knowledge/<market>/pack/fact_cues.json`). The prose is dropped.
- Our own results: role, port values with their source and quote (already at most 200 characters), AI answers.
- A hash of the description (`desc_sha256`) to detect a change without keeping the text.

### What we never keep
- Raw HTML, page bodies, gzip snapshots.
- Full descriptions, reviews, reviewer names, Q&A.
- Contact details found in text (phone numbers, e-mail addresses): removed by the parser before anything is written.
- Images (files).

### Pipeline change
crawl → parse **in memory** → fact row + last-read entry → the body is dropped. `extract/rows.py`, `page_facts.py` (related blocks, filter groups) and `snapshot.py` read the body from memory instead of from `store/crawl/`. `market/readiness.py` and `market/related.py` read fact rows and last-read entries instead of saved pages.
The build reads fact rows (`shops/<id>/raw/` holds fact rows). The AI page-read job gets title + spec + fact snippets.

### Risk and check
A fact stated in prose without a number or a cue word is lost. Before the switch: build every shop from fact rows in a temp folder and compare the held-out results with the current build. A lost case means a missing cue word (add it to `fact_cues.json`), not a reason to keep the prose.

## Part C: last-read info
New file per shop `shops/<id>/last_read.json` (schema `schema/last_read.schema.json`; small, in git):
```
{"shop": "23m", "last_full_crawl": "2026-12-02",
 "products": {"<product id>": {"url": "...", "last_read": "2026-12-03T01:12:09Z", "status": 200,
   "fact_sha256": "...", "etag": "...", "last_modified": "...", "sitemap_lastmod": "2026-11-20"}},
 "gone": {"<product id>": {"url": "...", "gone_since": "2026-12-02", "why": "redirect to a category"}}}
```
A product needs a recrawl when one of these is true:
1. its `sitemap_lastmod` in the newest sitemap is later than `last_read`;
2. `last_read` is older than the shop's `max_age_days` (`crawl.json`, default 30);
3. a conditional GET (`If-None-Match` with the etag, or `If-Modified-Since`) does not answer 304. A 304 costs the shop almost nothing and is still a read-only GET.
New URLs in the sitemap are crawled. URLs that left the sitemap or redirect to a category move to `gone` (the held-out "retired" cases come from here).
`python -m portmatch.extract.plan <shop>` prints how many products are new, stale or gone, and the request count of a refresh crawl.

## Part D: migration (needs Alex's yes before any deletion)
1. Parse every saved crawl (10 shops, and the partial 21m crawl of 15,343 pages) once into fact rows and `last_read.json`.
2. Build all shops from fact rows in a temp folder; check the held-out results (Part B, "Risk and check").
3. Switch `shops/<id>/raw/` to fact rows; declare every changed stage file in `expected_v2.json`.
4. **Delete `store/crawl/*/pages/`** (about 1.4 GB). This cannot be undone. Ask Alex first.
5. Old full descriptions stay in the git history. Removing them needs a history rewrite and a force push. That is Alex's decision.

## Part E: legal notes (not legal advice; ask a Romanian IP lawyer before any commercial use of the data)
- Text and data mining exception (EU Directive 2019/790, Art. 4; in Romanian copyright law since 2022): copying publicly accessible content for analysis is allowed unless the owner reserves it in a machine-readable way (robots.txt). We keep copies only as long as the analysis needs them. With Part B, we keep no copies at all, only facts.
- Database right (Directive 96/9/EC): taking a substantial part of a shop's catalogue is "extraction". We publish only pooled, anonymous aggregates, never a shop's catalogue.
- Copyright: descriptions and photos belong to the shops. Part B keeps neither.
- GDPR: product facts are not personal data. Part B removes contact details and keeps no reviews or names.
- Terms of service may forbid scraping (a contract question). The crawler never logs in or accepts terms.

## Open decision: crawlers banned by name (N2 in `docs/PLAN.md`)
shop-a.example.test's robots.txt (read 2026-12-03) allows `User-agent: *` except shop paths (cart, admin, WooCommerce files). It bans these 19 crawlers by name: meta-externalagent, Bytespider, AhrefsBot, SemrushBot, SiteAuditBot, MJ12bot, DotBot, BLEXBot, DataForSeoBot, Barkrowler, serpstatbot, ZoominfoBot, MegaIndex, PetalBot, AspiegelBot, SeekportBot, YouBot, magpie-crawler, CMS-Checker.
It does not name our agent (`portmatch-research/2`), nor GPTBot, ClaudeBot or CCBot. Our fetcher stops the whole shop because one banned name, Bytespider (ByteDance's AI-data crawler), is in `AI_AGENTS` in `portmatch/extract/fetch.py`. meta-externalagent (Meta's AI crawler) is not in that list today.
Choices:
- **Keep the rule** (today): any AI-crawler ban counts as a reservation against AI data mining. This is the careful reading of the exception above.
- **Relax it**: stop only when robots.txt names our agent, or `*` disallows the path. Then shop-a.example.test can be crawled.
Recommendation: keep the rule for crawling, and ask the shop by e-mail if shop-a.example.test matters (a written yes removes the doubt).

## Tasks (order)
| Id | Task | Owns |
|---|---|---|
| K1 | Role catalogue + scope + gate change (Part A) | `knowledge/roles.json`, `knowledge/*/pack/scope.json`, role rules, `measure/golden.py`, `flow/enrich.py`, schemas, tests |
| K2 | Fact rows and fact snippets, parse in memory (Part B) | `extract/rows.py`, `extract/page_facts.py`, `extract/crawl.py`, `extract/snapshot.py`, `fact_cues.json`, schemas, tests |
| K3 | Last-read file and `extract.plan` (Part C) | `extract/` new module, `schema/last_read.schema.json`, tests |
| K4 | Market files read facts (Part B) | `market/readiness.py`, `market/related.py` |
| K5 | Migration (Part D), steps 1-3; step 4 and 5 only after Alex's yes | `shops/*/raw`, `shops/*/last_read.json`, `expected_v2.json` (lead) |
K1 and K2/K3 own different files and can run in parallel. K4 waits for K2. K5 runs last, alone.
