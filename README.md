# portmatch v3

Reads shop catalogues, finds which products fit together, and shows gaps.

**New agent? Read `AGENTS.md`, then `docs/HANDOFF.md` (state) and the newest `docs/GAMEPLAN_*.md` (current wave).**

## Layout

| Path | Holds |
|---|---|
| `portmatch/engine/` | the generic fit engine (JS levers + bundle) and its Python wrapper |
| `portmatch/text/` | value parsers used by the build |
| `portmatch/build/` | fact rows to products with roles and port values; export; views |
| `portmatch/extract/` | the read-only crawler, feed reader and page parser |
| `portmatch/ai/`, `review/`, `measure/`, `flow/` | AI jobs (code checks every answer), review queue, held-out checks, orchestrator |
| `portmatch/market/` | public, anonymous market data (`market_gap`, `fit_funnel`, `feed_readiness`, `index`) |
| `knowledge/<market>/` | the market packs (rules, types, synonyms), evidence quotes, rounds |
| `schema/` | JSON schemas of every file we write |
| `site/` | the presentation site (own session) |
| `tests/` | fast tests; they use invented shops on `*.example.test` |
| `docs/` | design notes, plans, handoff |

Shop data is NOT in the repo. It lives in the data folder (`PORTMATCH2_DATA`, default `../portmatch3-data`):

| Data folder | Holds |
|---|---|
| `shops/<id>/` | `shop.json`, fact rows, golden sets, AI answers, `crawl.json`, `last_read.json` |
| `public/<market>/` | the public aggregate files |
| `crawl/` | crawl data |

No shop name or domain goes into git. Shops are named by id (`17m`, `n04`) in docs and packs.

## Run

```
set PYTHONUTF8=1
.venv/Scripts/python.exe -m pytest -q tests                     # fast tests, about 20 s
.venv/Scripts/python.exe -m portmatch build <shop>              # fact rows -> products
.venv/Scripts/python.exe -m portmatch.measure.check <shop>      # held-out gate + aggregate check, one shop
.venv/Scripts/python.exe -m portmatch.extract.crawl <shop> --limit 20   # read-only crawl
```

Set `PORTMATCH2_BUILD` to a temp folder when you run tests.

## State

- Markets: `craft` (beads, 6 shops) and `network` (cabling and racks, 4 shops).
- Fast tests: about 20 s. A build change rebuilds all shops from saved fact rows in the background.
- See `docs/HANDOFF.md` for what is next.
