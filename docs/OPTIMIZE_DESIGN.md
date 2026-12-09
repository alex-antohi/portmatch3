# Design: data homes, build cache, test tiers (advisor, 2026-12-03)

Status: advisor report (Fable, read-only), accepted by the lead as the plan for the optimization wave.
Owner decisions (2026-12-03): fact rows, enriched products, held-out sets, AI answers, last_read and ALL aggregates are in git (later the aggregates also go into a DB). Build intermediates: local cache only. Raw HTML and full descriptions: nowhere. The repo stays private. pytest-xdist: yes.

## 1. Folder layout
| Kind | Path in git |
|---|---|
| Fact rows | `shops/<id>/raw/products.jsonl` (K5 changes the content) |
| Enriched products | new `shops/<id>/enriched/products.json` (byte copy of the build's `data/products.json`) |
| Held-out sets, AI answers, last-read | `shops/<id>/golden/`, `shops/<id>/ai/`, `shops/<id>/last_read.json` |
| Aggregates | new `public/<market>/*.json` at the repo root (out of `store/public/`) |

- Guard: `sha256(enriched/products.json)` = `expected_v2.json` -> `stage_files["data/products.json"]` (a fast test).
- `store/` keeps only local things: `store/shops`, `store/cache/build`, `store/flow`, `store/rows`, `store/crawl`.
- `paths.py`: `PUBLIC` + `public_dir(market)` (`PORTMATCH2_PUBLIC`), `enriched_path(shop)`, `CACHE` (`PORTMATCH2_CACHE`), `flow_state(shop)`, `PORTMATCH2_STORE`.
- Stop writing `desc_kept.json` (nothing reads it; full descriptions). Declared stage change.
- Public files stay stable: rewrite a file only when its content (without `generated_at`, `build_commit`) changed.

## 2. Build cache
- `store/cache/build/<shop>/<key16>/` = the full build folder (build + export + review_queue + golden results) + `MANIFEST.json` (key, input sha per file, output sha per file).
- Key = sha256 over sorted (relative path, content sha) of: `shops/<id>/raw/**`, `shop.json`, `ai/**`, `golden/holdout*.json`; `knowledge/<market>/**`, `knowledge/roles.json`; `portmatch/{build,engine,text,ai,review,measure}/**`, `portmatch/{ids,packs,paths,__main__}.py`, `portmatch/extract/facts.py`; `schema/**`; Python X.Y, `node -v`, jsonschema version. Never: `expected_v2.json`, `baseline_v1.json`, mtimes, git HEAD.
- Tests: session fixture `shop_build(shop) -> Path` in `tests/conftest.py`. Hit = manifest present and output shas verified, read-only. Miss = build into `tmp-<pid>-<uuid>/`, then `os.replace`; if another worker won, drop your copy (Windows: retry, then use the winner).
- `@pytest.mark.xdist_group('<shop>')` + `--dist loadgroup`: one worker builds one shop.
- A test that writes uses `copy_build(shop, tmp_path, names)` with `shutil.copy2` (`engine/bundle.py` compares mtimes).
- Prune to the newest 3 entries per shop.
- No stale false pass: (1) hash guards always run on cached outputs; (2) a fast test builds a tiny synthetic shop and checks with `sys.addaudithook` that every loaded `portmatch.*` module and every file opened under ROOT is inside the key roots; (3) `--no-build-cache` / `PORTMATCH2_NO_CACHE=1` forces a cold build: the lead runs it before any commit that touches `expected_v2.json`; (4) a cold run checks its manifest equals the cached one for the same key.

## 3. Test tiers
- `pyproject.toml`: `pytest-xdist` in `dev`; marker `slow` (real shop data); `addopts = "-m 'not slow' -n auto --dist loadgroup"`.
- Slow: `tests/e2e/test_acceptance.py::test_v2_build_meets_baseline`, `tests/market/test_gap_real.py`, `tests/market/test_public_real.py`, the real 21m flow test, `tests/review/test_w1c_audit_site.py`, `tests/engine/test_bundle.py` (both move to the fixture), the 21m build in `tests/test_cli_short.py`, `tests/extract/test_rows.py::test_dry_run_pages_equal_the_v1_rows`.
- Make fast: `tests/build/test_w2b_pipeline.py` (3 synthetic rows instead of all of 21m).
- Agents run the default suite; an agent that owns files inside the key roots also runs `-m slow`. The lead runs all, cold before a hash commit.
- Global state: the real flow test writes `store/flow/21m.json` (needs `PORTMATCH2_STORE` in a temp folder); market CLIs default to the public folder, tests always pass `--out`.

## 4. DB-ready aggregates (DROPPED 2026-12-03: no database, no loader)
Do not change the files now (the site reads them schema-checked). DROPPED (2026-12-03): the plan for a loader `portmatch/market/tables.py` (doc -> rows) and a database is dropped. NULL = hidden by the privacy rule.
Tables: `agg_file` (one row per file: market, name, generated_at, schema_version, publishable, reason, shop_count, crawl dates, build_commit, method_json), `agg_metric` (market, name, generated_at, section, metric, value), `gap_port`, `gap_port_role`, `sources_place`, `sources_port`, `readiness_field`.

## 5. K4 and K5
- K4: readiness and related read `page_facts.jsonl` today. Add yes/no markup flags and related product ids to the fact row, then read fact rows.
- K5 changes every `raw/`, so every cache key misses once. Do the cache and tiers first. K5 also writes `enriched/products.json` and a first `expected_v2.json` for the 7 shops without one.

## 6. Cut
- Lead first: commit K1-K3; `paths.py` additions; `pyproject.toml` + install xdist; `.gitignore`.
- Wave (disjoint files): T1 cache (`portmatch/build/cache.py`, `tests/conftest.py`, `tests/build/test_cache.py`, `schema/build_cache_manifest.schema.json`); T2 tiers (the slow test files above); T3 data homes (`portmatch/market/{common,gap,index}.py`, `flow/enrich.py` state path, `build/run_auto.py` drop `desc_kept.json`, new `build/save_enriched.py`, `tests/build/test_enriched_tracked.py`, `docs/DATA_API.md`, `README.md`); T4 = K4 (`market/{readiness,related}.py`, their tests, `extract/facts.py`, `schema/fact_row.schema.json`, `tests/extract/test_facts.py`).
- Lead after: cold full run, `expected_v2.json`, commit per task, tell the site session about `public/`, then K5 alone.

## 7. Risks
1. An input missing from the cache key gives a false pass (audit-hook test, cold run).
2. Stored AI job files (`shops/*/ai/ai_jobs/jobs_*.jsonl`) may hold page text. Check before K5; keep answers only.
3. Real shop HTML is in git: `tests/extract/fixtures/rows_real_*.html`. Conflicts with "nowhere" (owner decision).
4. Git growth: enriched files are large (23m about 10 MB) and change at each recrawl.
5. Windows: a directory `os.replace` fails while a file is open.
6. Nondeterministic output breaks the cold-equals-cached check (wanted; expect it once).
7. The site breaks on the move to `public/` unless its allowlist path changes in the same step.
