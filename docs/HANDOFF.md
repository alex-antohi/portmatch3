# Handoff: portmatch v3 (2026-12-03)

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

## State (wave 1 done, 2026-12-03)
- A: build cache = plain memo, builds in processes on all cores, `--all [--background]`.
- B: invented fixture shops, marker `real`, `check` tool, guard test; hash/baseline/v1 tests deleted.
- C: lxml, one parse per page, cached validators, selector prefilter, pages over all cores: 7 -> 44 pages/s (synthetic).
- D: crawl: feed first, `--sample N` (default 500, seeded), refresh by default, gzip, last_read saved every 50, `crawl_many` (one process per host), night window 22:00-07:00.
- E: `value_sources`, `related_fit` dropped; aggregate guards: 3+ shops, 100+ products per row, no min/max, median with 5+ shops, derivable hidden counts hidden, placeholder labels dropped.
- F: shop names out of `knowledge/` and docs (ids instead), README rewritten.
- G: `portmatch/extract/feed.py`: Google Shopping XML/Atom, Facebook catalogue, Shopify, Woo Store API, CSV; owner file import `python -m portmatch.extract.feed <shop> --file <path>`.
- H: owner report `python -m portmatch.report.owner <shop>` -> `store/report/<shop>/report.html` (Romanian).
- I: build hotspots (see git log).

## What is next
1. Try on real shops: feed discovery on the 10 shops, `crawl --sample 50 --allow-day` on 2 shops.
   Done 2026-12-07: feed discovery (probe only, nothing saved): feeds on 17m (Google XML), n02 and n06 (Woo API). Free audit of a NEW shop: `python -m portmatch.report.audit <id> --origin https://host --market craft` (50 products, feed first -> raw/ -> build -> owner report; refuses a shop with raw rows). Not yet tried live.
2. Alex shows the 17m owner report to one real owner.
3. Night crawl of new shops with `crawl_many` (Alex's yes).
4. ~~Pack labels~~ done 2026-12-07: `packs.attr_labels` labels every port and synonym key (a reader key takes its port's label; pack `attr_labels.json` names the rest). Owner report and review queue use it; a pack test checks it.
5. Website session: point `site/` at the data folder's `public/` (`site/server/market-data.mjs` reads `store/public`).
6. Night guard: a 500-product sample counts as a big run (night only). Raise `NIGHT_LIMIT` in `crawl.py` if Alex wants day samples.

## Commands
```
.venv/Scripts/python.exe -m pytest -q tests
.venv/Scripts/python.exe -m portmatch.measure.check 17m
.venv/Scripts/python.exe -m portmatch.build.cache --all --background
.venv/Scripts/python.exe -m portmatch.report.owner 17m
.venv/Scripts/python.exe -m portmatch.extract.feed <shop> --file feed.xml
.venv/Scripts/python.exe -m portmatch.extract.crawl_many <shop>... --sample 500
```
Windows, Git Bash: set `PYTHONUTF8=1`. The venv has no editable install; run from the repo root. Line endings are LF.
