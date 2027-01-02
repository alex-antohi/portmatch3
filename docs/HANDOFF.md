# Handoff: portmatch v3 (state of 2026-12-31)

Read in this order: `AGENTS.md` (rules), `README.md` (layout, run), this file, `docs/GAMEPLAN_2026-12-03.md` (the v3 plan and Alex's decisions).
v3 = v2 cleaned: new repo, one fresh commit, no shop data in git, feeds first, sampling, owner report, no equality checks. The v2 history is in `../portmatch3-data/portmatch2-history-2026-12-03.bundle` (local only).

## The owner (Alex)
- Talk style: his global CLAUDE.md. Decide yourself and report. Ask only before irreversible, paid or outward actions.
- Likes cheap parallel agents (Sonnet) and Fable advisors for design questions. The lead only orchestrates.

## Where data lives
| Data | Where |
|---|---|
| Code, packs, schemas, synthetic tests (`tests/fixtures/shops/`, `*.example.test`) | git |
| Shop data: `shops/<id>/` (fact rows, golden, AI answers, shop.json, crawl.json, last_read.json), `public/`, `crawl/` | data folder `../portmatch3-data` (`PORTMATCH2_DATA`); only copy, no backup (Alex) |
| Builds, cache, rows, check results, owner reports | `store/` (git-ignored, rebuildable) |
A guard test (`tests/test_no_shop_data.py`) fails when a repo file holds a shop domain from the data folder.

## How a change is checked
- `pytest -q tests`: fast level on invented shops, about 45 s.
- `python -m portmatch.measure.check <shop>`: one real shop: held-out gate (0 false allows) + aggregate moves.
- `pytest -m real tests`: optional, real shops.
- A build change: `python -m portmatch.build.cache --all --background` rebuilds every shop from saved rows. No compare.

## State on 2026-12-31 (read this first)
- Markets, shops, products, missing share, held-out results and open points: `docs/GOAL_STATUS.md` (the table at the top is the current truth). The rules a market must pass: `docs/GOAL_10_MARKETS.md`.
- Markets added after the ten of the goal: `electronics`, `pets` (reserves in the goal file), then `chainsaw`, `photo`, `plumbing`, `locks`, `lighting`, `bearings` (chosen by the lead, accepted by Alex on 2026-12-31).
- Shop id letters: craft `<number>m`, network `n`, wheels `w`, carbulbs `l`, 3dprint `p`, aquarium `q`, irrigation `i`, powertools `t`, coffee `c`, bike `b`, electronics `e`, pets `d`, chainsaw `s`, photo `f`, plumbing `h`, locks `k`, lighting `g`, bearings `r`.
- Shops that are held (not built, not published): `../portmatch3-data/held_2026-12-31/` (c37, e04, l09, n27, r10, r14, s02, w33). `w33` has the same catalogue as `w09` (97% of the titles): do not add it. Six shops were held because the bare domain redirects to its own `www` address. Alex allowed those six on 2026-12-31: b19, b20, b21, b28 and t23 are built and published, w33 stays held as the duplicate. The fetcher still treats another host as a stop: a new shop of this kind needs a yes from Alex.

- Market `fasteners` (bolts, nuts, anchors) was tried and parked before any pack: 34 candidates gave 3 feeds, and only 1 of them is a specialist. The specialists have no public feed; a page crawl of them is the only way on. Lists: `scan/candidates_fasteners*_2026-12-31.csv` in the data folder.

### How a new shop goes in
1. `shops/<id>/shop.json` and `crawl.json`, then a dry run with 5 pages, then the full read. A dry run with 0 rows and "cap reached" can mean that sitemap discovery used the whole cap: read `pages.jsonl` before you drop the shop.
2. `python -m portmatch.flow.cli next <id>` builds and exports the AI questions; session mode: an agent answers them, code checks each answer; `next` again.
3. Copy `category_map.json`, `key_map.json`, `ai_reads.json` to `shops/<id>/ai/`.
4. `python -m portmatch.ai.ai uncovered <ids> | --market <market> --fresh --out <file>` must give 0. It takes shop ids, never a folder path: a path checks nothing.
5. `python -m portmatch.measure.check <shop>`, then `python -m portmatch.market.publish <market>`.

What the round of 2027-01-02 showed:
- `next` at the state `measure` exports no questions. After an import, run `next <id> --restart`: it uses the stored answers and exports what is still open (often value questions).
- Have an agent that did not build the shops read a random sample of values with the page text before the market goes out. The first sample (168 values) found 9 faults that no test and no count showed.
- A phone, console or laptop part shop passes the dry run of `electronics`, because its products are called "carcasa" and "sursa". Look at the titles, not only at the role numbers.
- A shop whose domain redirects to another host stays out until Alex says yes. This includes the redirect from the bare domain to `www`.
- Shops that were read and left out (duplicate, too few products, forbidden) are in `held_2027-01-02/` in the data folder, with the reasons in `WHY.txt`.
- A category page can carry the facts of its first product. The build drops such a row (`drop_listing_rows`). The answers of that product then ask again: answer them, they are few.
- An old shop has its answers only in `shops/<id>/ai/`, not in `store/`. `next` then exports all questions, and a partial import plus a copy back would replace the stored answers. Copy the stored answers first.
- The `.venv` has no pytest: `uv run --no-sync --with pytest --with pytest-xdist python -m pytest -q -n 6 tests`.

### How a new market goes in
Scan (feeds first) -> evidence with quotes -> role and port design (one advisor) -> pack -> AI answers -> held-out set by an agent that never saw the pack -> check -> independent review -> fix -> publish. At most 2 pack rounds and 3 review rounds. Stop lines are in the goal file.

### Feeds read against robots.txt (found and replaced on 2026-12-31)
- An older robots.txt reader allowed the product feed of six shops (c16, l02, l03, l09, p01, q03) although their robots.txt forbids it. The current reader stops there.
- c16, l02, l03, p01 and q03 were read again from their allowed product pages, and the old feed crawls, their AI texts and cached builds were deleted. A check of all saved crawls finds no forbidden page in the new reads.
- l09 was taken out (Alex, 2026-12-31) and its feed data deleted: its server answers HTTP 500 for the sitemap, and it sells no car bulb. Only its two setting files stay, in the held folder.
- The breadcrumb fix of the same day (1c243da) is not applied to old shops. l25 has only the category "Magazin" on 642 of 721 products because of it.
- An AI answer imported by `next` was lost when the shop already had older stored answers (the build copied the old map back). Fixed in 68b3386.

### The reader fault of 2026-12-31 (fixed in 9771880)
- The page reader took the text from JSON-LD and skipped the visible description and specification blocks. JSON-LD often holds only a short text. `page_blocks` in `portmatch/extract/rows.py` now merges both.
- The shops that were still being set up on 2026-12-31 and all 17 3dprint shops were read again. Other older page-crawled shops still have the short text. Feed shops are not affected.
- Size of the effect, measured on a sample of saved pages: the rules find about 41 of about 739 missing port values in the new text (5 to 6 %; 3dprint 18 of 180). For four pet shops the AI answers on the new text added about 30 values and moved the missing share by 0.3 points.
- Cost of reading old shops again: AI answers are keyed by the text, so new text opens new questions (sample: from 511 to 1,071). Alex decides.

### Generic engine work that would help every market (not done)
- A title and a text that contradict each other must give unknown. Today the title wins.
- The attribute reader uses only the first match in a sentence.
- The fetcher has no overall time limit for one request (one shop hung a scan). Since da4529b a scan that is cut off keeps its finished shops and goes on from there.
- A verdict for a product with several variants on one page.
- A pack-level check of an AI answer against the title.
- `next` does not import a second answer to a value or category question.
- `market/sources.py` counts `category` and `url` as "other".

## State (wave 1 done, 2026-12-03)
- A: build cache = plain memo, builds in processes on all cores, `--all [--background]`.
- B: invented fixture shops, marker `real`, `check` tool, guard test; hash/baseline/v1 tests deleted.
- C: lxml, one parse per page, cached validators, selector prefilter, pages over all cores: 7 -> 44 pages/s (synthetic).
- D: crawl: feed first, `--sample N` (default 500, seeded; a shop with at most 1500 candidates is read whole, `--full-under`), refresh by default, gzip, last_read saved every 50, `crawl_many` (one process per host). No night window (Alex, 2026-12-10).
- E: `value_sources`, `related_fit` dropped; aggregate guards: 3+ shops, 100+ products per row, no min/max, median with 5+ shops, derivable hidden counts hidden, placeholder labels dropped.
- F: shop names out of `knowledge/` and docs (ids instead), README rewritten.
- G: `portmatch/extract/feed.py`: Google Shopping XML/Atom, Facebook catalogue, Shopify, Woo Store API, CSV; owner file import `python -m portmatch.extract.feed <shop> --file <path>`.
- H: owner report `python -m portmatch.report.owner <shop>` -> `store/report/<shop>/report.html` (Romanian).
- I: build hotspots (see git log).

## What is next
1. Try on real shops: feed discovery on the 10 shops, `crawl --sample 50` on 2 shops.
   Done 2026-12-07: feed discovery (probe only, nothing saved): feeds on 17m (Google XML), n02 and n06 (Woo API). Free audit of a NEW shop: see «Free audit of a new shop» below. Not yet tried live.
2. Alex shows the 17m owner report to one real owner.
3. Crawl of new shops with `crawl_many`. No yes needed (Alex, 2026-12-11): a dry run first (`crawl <id> --sample 20 --full-under 0 --max-requests 150`); a shop that passes it is crawled, a shop that fails or blocks stays out.
   Done 2026-12-10/11: 35 new shops (25m-61m, n07, n11, n13, n16, n17), 18,112 fact rows, AI answers in `shops/<id>/ai/`, all built (end: «no held-out set»). Public files rebuilt on 45 shops with `python -m portmatch.market.publish <market>` (craft 36 shops: gap 55.2% of 30,572 pairs missing, was 46.7% on 6; network 9 shops: 47.3%, was 42.9% on 4). Feed readiness is not publishable on the new shops (feed shops have no product pages); network keeps its old file from 4 shops.
4. ~~Pack labels~~ done 2026-12-07: `packs.attr_labels` labels every port and synonym key (a reader key takes its port's label; pack `attr_labels.json` names the rest). Owner report and review queue use it; a pack test checks it.
5. Feed scan of many shops: `python -m portmatch.extract.feed_scan <list.csv>` (lists and results in the data folder, `scan/`). First run 2026-12-10, 50 shops: 12 public catalogues (4 Shopify, 8 Woo), 0 public merchant XML feeds, 18 stops (10 robots.txt forbid AI agents). Public Shopify/Woo catalogues hide GTIN (and Woo hides brand): counted as `not_exposed`, never as missing. Second run, 61 shops of the v1 markets (wheels, coffee, bike, 3dprint, irrigation, printer ink, phones, power tools): 8 public catalogues, 34 none, 19 stops. At that time only craft and network had a v3 pack; v1 packs live in `../portmatch/levers/pachete/` (most worked: `auto`, wheel fixing).
6. ~~Website session~~ done 2026-12-11: `site/` reads the data folder's `public/` (as `paths.PUBLIC`); median-only spread (schema v2). `value_sources` is ported from v2 (with the v3 privacy rules) and written by `publish`. Open: `schema/` has no `related_fit` schema (a v2 sample; `npm run check` names it). antohi-sevastre reads the numbers through its own `scripts/sync-market-data.mjs` (see its README).
7. ~~Night guard~~ removed 2026-12-10 (Alex starts crawls when he wants); `--allow-day` is accepted and does nothing.

## Free audit of a new shop (agent steps)
The owner gives the shop address (and maybe a feed file). No login, ever. Only markets with a pack in `knowledge/`.
1. `python -m portmatch.report.audit <id> --origin https://host --market craft` -> 50 products (feed first), `shops/<id>/raw/`, a first report WITHOUT AI.
   It refuses a shop that already has raw rows. If the permission layer blocks the crawl, stop and ask Alex.
2. `python -m portmatch next <id>` -> build, export, then STOP (ai_answers) with the job folders under `store/shops/<id>/data/` (`ai_catmap`, `ai_keymap`, `ai_jobs`).
3. Answer each job folder by its `README.md` (session mode, free; never `PORTMATCH_AI=api` without Alex's yes on the cost). Code checks every answer.
4. `python -m portmatch next <id>` again -> collect, rebuild, review queue (repeat 3-4 if a value_map job appears). It ends with STOP «no held-out set»: expected for an audit shop.
5. `python -m portmatch.report.owner <id>` -> `store/report/<id>/report.html` (now with the AI answers).
6. Keep the answers: copy `category_map.json`, `key_map.json`, `ai_reads.json` from `store/shops/<id>/data/` to `shops/<id>/ai/`.
7. Read the report before it goes to the owner (Alex sends it, not the agent).

## Commands
```
.venv/Scripts/python.exe -m pytest -q tests
.venv/Scripts/python.exe -m portmatch.measure.check 17m
.venv/Scripts/python.exe -m portmatch.build.cache --all --background
.venv/Scripts/python.exe -m portmatch.report.owner 17m
.venv/Scripts/python.exe -m portmatch.market.publish craft
.venv/Scripts/python.exe -m portmatch.extract.feed <shop> --file feed.xml
.venv/Scripts/python.exe -m portmatch.extract.crawl_many <shop>... --sample 500
```
Windows, Git Bash: set `PYTHONUTF8=1`. The venv has no editable install; run from the repo root. Line endings are LF.
