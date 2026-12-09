# v2 plan and state

## Phase 1: a PURE port (no behaviour change)
Copy the v1 live path (`../portmatch`, commit `ba242c7`) into the v2 layout. Change only imports and paths.
Do not "improve", rename, reformat or split dense code. Every stage must give the SAME output as v1 on the same input.
Rewrites (computed views, one job per AI step, no twins, short output, orchestrator) come in phase 2, one at a time,
each measured against the baseline.

## Decisions (all agents follow these)

1. **Layout**
   - `portmatch/engine/`: the engine bundle: `engine.js`, `levers/*.js` (the 13 JS levers), `bundle.py` (v1 `engine_bundle.py`), `node_runner.js` (v1 `engine_node.js`).
   - `portmatch/text/`: Python parsers (v1 `levers/extract/*.py` that the build imports).
   - `portmatch/extract/`: platform detection and crawlers.
   - `portmatch/build/`: v1 `levers/gen/auto` live modules, plus v1 `levers/data` (`ports`, `infer`, `learn_keys`, `export_data`, `score_data`).
   - `portmatch/review/`: `review_queue`, `check_answers`, `question_check`, `audit_site`.
   - `portmatch/ai/`: `backend.py`, `ai.py`, and the three jobs.
   - `portmatch/measure/`: `golden`, `round_score`, `remeasure`.
   - `portmatch/flow/`: the orchestrator (phase 2).
2. **Per-shop data**
   - `shops/<id>/` (in git): `shop.json`, `raw/` (input rows; small), `golden/` (held-out sets and their v1 results), `ai/` (stored AI answers: v1 `data/category_map.json`, `key_map.json`, `ai_reads.json`, and the job folders `ai_catmap/`, `ai_keymap/`, `ai_jobs/`), `owner/` (owner answers, when there are any).
   - `store/<id>/build/` (not in git): every build output.
   - These are SOURCES. The baseline depends on the stored AI answers.
3. **Market knowledge**
   - `knowledge/craft/pack/`: the pack, split into small files.
   - `knowledge/craft/{hosts.json, rounds.json, terms.md, decisions.md}`: v1 `evidence/hosts_beads.json`, `rounds_beads.json`, `terms_beads.md`, `decisions_beads.md`.
   - `knowledge/craft/evidence/`: v1 `evidence/craft.json` and the other beads quote files.
4. **The build never reads `shops/*/golden/`.** Reference hosts come only from `knowledge/<market>/hosts.json` (v1 read them from `golden/holdout.json` in `export_data.reference_cars` and `review_queue`).
5. **Imports**: package imports only (`from portmatch.text import compat_list`). No `sys.path` edits. Paths come from `portmatch/paths.py`.
6. **Stage files**: keep the v1 names and formats during the port: `canonical.json`, `roles.json`, `mapped.json`, `data_site.json`, `site_config.json`, `data/*.json`, `review_queue.json`.
7. **Pack loader**: `portmatch.packs.load_pack(market) -> dict`, identical to `json.load` of v1 `levers/pachete/<pack>.json`.
8. **Engine I/O**: the v1 `engine_node.js` contract: stdin `{evals: [{u, set, host}]}` → stdout `{results}`.
9. **Product ids**: `portmatch/ids.py` (`key`, `iid`). Since P2c every module uses `key`; there are no variants left.
10. **Pack choice**: `shop.json` must name the pack. No guessing over packs. A missing pack is a loud error. Drop `new_domain_pack` / `seed_synonyms` from the live path.
11. **Versions**: Python 3.12 (`.venv`, made with `uv`), Node 22. Libraries: `jsonschema`, `anthropic`, `beautifulsoup4`, `lxml`, `pytest`, `pytest-xdist`. Ask the lead before you add one.
12. **Windows**: tests run children with `PYTHONUTF8=1` and `PYTHONIOENCODING=utf-8` (v1 class G7).
13. **v1 reference outputs**: a clean re-run of v1 from raw, in `store/v1_ref/<shop>/` (not in git). Their sha256 values are in `shops/<id>/baseline_v1.json`. A stage passes when its output equals the v1 reference file, byte for byte.

## Baseline format (`shops/<id>/baseline_v1.json`)
`{v1_commit, made_at, stage_files: {name: sha256}, sets: {holdout|holdout_final: {cases, correct, correct_pct, false_allows, unknown_ours, verdicts: {case_id: verdict}}}, rerun_vs_stored: {same: bool, diffs: [...]}}`

## Tasks
| Id | Task | Folders it owns | Depends on | State |
|---|---|---|---|---|
| D | Baseline: re-run v1 from raw in a clean clone (17m, 19m, 21m); move shop sources | `shops/`, `store/v1_ref/` | - | phase 1 |
| A | Engine bundle port + JS levers + tests | `portmatch/engine/`, `tests/engine/` | - | phase 1 |
| B | Pack split + loader + knowledge files | `knowledge/`, `portmatch/packs.py`, `schema/pack*`, `tests/packs/` | - | phase 1 |
| S1 | `common`, `detect_platform`, `normalize` → `canonical.json` | `portmatch/build/` (these files) | D | phase 1b |
| S2 | `classify_role`, `category_map` → `roles.json` | | D, B | phase 1b |
| S3 | `map_attrs` + `portmatch/text/` parsers → `mapped.json` | | D, B | phase 1b |
| S4 | `make_data`, `make_config`, bundle → `data_site.json`, `site_config.json` | | D, A, B | phase 1b |
| S5 | `ports`, `infer`, `learn_keys`, `key_map`, `export_data` → `data/*.json` | | D, B | phase 1b |
| S6 | review, golden, scores | | D | phase 1b |
| P2 | Rewrites, one at a time, each vs the baseline | | phase 1 | later |

Each stage task takes the v1 reference INPUT file of its stage and must give the v1 reference OUTPUT file, so stages can be ported in parallel.

## Progress (2026-12-02)
- Done: skeleton; B pack split (82 files, identical to v1); A engine bundle (byte-equal to v1 on 21m); D baseline (17m 70.7%, 19m 90.4% / 91.1%, 21m 98.2% / 91.5%, 0 false allows); `build/common.py`.
- Found by D: the stored v1 outputs of 17m and 19m were stale (built with older tools); the clean re-run is the baseline. 17m has no stored AI answers. `review_queue` reads the stored golden RESULT files: ordering rule needed (phase 2).
- Done: wave 1 (W1a, W1b, W1c) and wave 2 (W2a export + review queue + AI jobs, W2b run_auto + `python -m portmatch build <shop>`).
- **Phase 1 DONE.** `tests/e2e/test_acceptance.py`: v2 builds 17m, 19m, 21m from raw; every stage file is byte-equal to the v1 baseline and every held-out set gives the same score. 124 tests pass.

- **Phase 2 wave 1 DONE** (2026-12-02): P2a (items 1+2; declared `review_queue.json` change), P2b (item 3 + one job per AI step), P2e (`portmatch next|status`), plus the market-gap data (`portmatch/market/`, `docs/DATA_API.md`). Advisor design: `docs/P2_DESIGN.md`. Next: G, then P2c, then P2d (`docs/HANDOFF.md`).
- **Public data + crawler (side track, 2026-12-02, committed)**: new public files `fit_funnel`, `value_sources`, `feed_readiness` and an `index` (`docs/MARKET_DATA_DESIGN.md`, `docs/DATA_API_MORE.md`); the read-only crawler `portmatch/extract/` (waves 1-2 of `docs/CRAWL_PLAN.md`), its dry run (20 product pages per shop, no block), and `build/pair_fit.py`. Not part of the build: `shops/<id>/raw/` and every stage file are unchanged. Next on this track: the full night crawl (owner's yes), then the crawl-based public file; wave 3 (related and facet readers) only when 2 or more shops have related blocks.

- **Night run 2026-12-02/03 (lead alone)**: generic row parser `portmatch/extract/rows.py`; full night crawls of 10 shops (0 stops); new bead shops 22m, 23m, 24m; new market `network` (`knowledge/network/`, shops n02, n04, n05, n06); fresh `holdout_final.json` sets from independent checkers; 17m and 19m on the new rows; craft role rules for the machine-translated catalogues (classes N23m, N24m); fixes: staging merges AI answers, a 0-free-U rack is a value. Every changed stage file is logged in `shops/*/expected_v2.json` (tasks night-1, night-2, ...). Scores, skips and open decisions: `docs/NIGHT_2026-12-03.md`.

- **K1-K3 DONE** (2026-12-03, commit `4be0620`): one role catalogue, no `other` role; fact rows and `last_read.json` (`docs/DATA_KEEP_DESIGN.md`).
- **Optimization wave DONE** (2026-12-03, commit `c05d635`, `docs/OPTIMIZE_DESIGN.md`): build cache, fast test level (~20 s, was 16.5 min) and slow real-shop level, aggregates in `public/<market>/` (git), enriched products in `shops/<id>/enriched/`, K4 (market files read fact rows). 

- **K5 DONE** (2026-12-03): all 10 shops build from fact rows; held-out results equal case by case; `last_read.json` per shop; first `expected_v2.json` for 7 shops. Next: `docs/HANDOFF.md`, "What is next".

## Open decisions after the night run (Alex)
| Id | Question | Where |
|---|---|---|
| N1 | Decided 2026-12-03: no `other` role; every product gets a named role from one catalogue, and only `uncertain` counts as a miss (task K1 in `docs/DATA_KEEP_DESIGN.md`) | `docs/DATA_KEEP_DESIGN.md` |
| N2 | Relax the fetcher rule "any AI agent banned in robots.txt → stop" to "our agent banned → stop" (then shop-a.example.test can be crawled)? | `portmatch/extract/fetch.py` `AI_AGENTS` |
| N3 | Check the shop-i.example.test bot-check stop by hand (3 saved pages)? | `store/crawl/n03/` |
| N4 | A veto for soldered jump rings on rule 0036? | `knowledge/craft/pack/engine/rules/0036_jump_ring_wire.json` |
| N6 | Decided 2026-12-03: facts only; fact rows, enriched products, held-out sets, AI answers and aggregates in git. Still open: deletion of `store/crawl/*/pages/`, old shop text in git (`docs/HANDOFF.md`) | `docs/DATA_KEEP_DESIGN.md` |
| N5 | Sew-on stones and stones «în coș metalic»: bead or jewelry_blank? | `knowledge/craft/pack/role_rules.json` |

## Open items for phase 2 (each one: a test, then the change, then the acceptance test again)
1. Decision 4: the build still reads `golden/` (`_golden_read_TODO_decision4` in `review_queue.py` and `export_data.py`; the build CLI stages `golden/` into the build dir). Read hosts from `knowledge/<market>/hosts.json` instead; move the disputes list out of the build.
2. `review_queue` reads the stored golden RESULT files: define the order (build → export → queue → golden), or move that part into measuring.
3. `key_map._ranges` reads the other shops' exports from `ROOT/sites` (not in v2): point it at `store/shops/*/data/products.json`.
4. `TODO(ids)`: one product id function everywhere.
5. Python/JS twins (`tests/engine/oracle/`, `portmatch/text/` vs `portmatch/engine/levers/`): keep one.
6. Docstrings still show v1 `python levers/...` usage lines.
7. Then the saved proposals: computed views (matches, ports), one job per AI step, short CLI output, the orchestrator `portmatch next`, state as JSON, the dashboard.

## Phase 2 rules
- A change may change outputs ON PURPOSE. Then: held-out `correct` must not fall below v1 and false allows stay 0 (`tests/e2e`), and every changed stage file is DECLARED in the report: which file, why, a short diff summary, and its new sha256 per shop.
- Only the lead updates `shops/<id>/expected_v2.json` (it logs each change in its `changes` list). Agents never edit it.
- Agents work in their own files only, do not commit, and run `tests/e2e` with the default temp build folder (no shared `store/shops`).
- Every behaviour change: a test first.

## Phase 2 tasks
| Id | Task | Owns | Wave |
|---|---|---|---|
| P2a | Items 1+2: the build stops reading `golden/`; hosts from `knowledge/<market>/hosts.json`; disputes and golden-result reads move to measuring | `review/review_queue.py`, `build/export_data.py`, `__main__.py`, `measure/` new files | 1 |
| P2b | Item 3 + one job per AI step: `key_map` ranges from `store/shops/*`; split key→port and value words→enum; market-neutral prompts; `docs/AI_JOBS.md` contracts | `ai/`, `tests/ai/`, `docs/AI_JOBS.md` | 1 |
| P2e | The orchestrator `python -m portmatch next <market>` and the state as JSON (process out of prose), on the current CLIs | `flow/`, `schema/state*.json`, `tests/flow/` | 1 |
| G (done) | Guard before wave 2: per-case verdict check in `tests/e2e` (a case v1 got right stays right, or is declared) | `tests/e2e/` | 2 (first) |
| P2c (done) | Item 4 ids + item 5 twins. Decision (Alex, 2026-12-02): v2 is beads only, so REMOVE the code and tests that beads does not use (car/phone logic, the oracles, unused levers and parsers) instead of keeping twins in sync. v1 keeps them; a new market brings back only what it needs, in one language. Where beads needs a lever in both build and engine, keep one language (`docs/P2_DESIGN.md` §1). | many files | 2 (after P2a, G) |
| P2c+ (done) | Cleanup in P2c (Alex, 2026-12-02): delete the v1 script copies kept as tests (`tests/*/legacy_*`, `tests/build/w1a_scripts`, `tests/engine/oracle`, `tests/engine/legacy`) once G is in; delete the craft pack's sewing / yarn rules that no beads shop uses (e.g. `open_questions.json` #21, #52) and the v1 version note `pack/engine/note.json` (declare the `data/engine.js` change); delete dead code (`make_data.py` `host_slot` import, `text/requirement_parse.py`, `mention_scope.js`) | many files | 2 |
| P2d (done) | Computed views (matches, ports), short CLI output, item 6 docstrings and v1 path references (`RULE_KINDS.md`, `decisions.md`, `terms.md`), `shops/*/shop.json` notes cut to one line (crawl date, robots.txt read, GET only) | many files | 3 |
