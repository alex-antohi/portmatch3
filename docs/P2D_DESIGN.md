# P2d design (Fable advisor, read-only, 2026-12-02) and the lead's decisions

## Decisions (lead, 2026-12-02)
- **Views = option (b).** `data/matches.json` and `data/ports.json` are no longer written. `portmatch/build/views.py` has `ports(build_dir)` and `matches(build_dir)`: the ONLY place that computes them. Every reader calls the function. A thin CLI dumps a view to `--out` for debugging.
- **The guard stays.** `shops/*/expected_v2.json` gets `"views": {"ports": sha, "matches": sha}`; `tests/e2e` hashes `json.dumps(view, ensure_ascii=False, indent=1).encode('utf-8')`. The `ports` view hash must equal today's `data/ports.json` hash.
- **Rename** in the matches view: `cars` → `buyers`, row `car` → `buyer`, `format` 2. Proof: rows equal v1 after renaming back.
- **Not now:** `other.side: "car"` in the ports view (a later small commit); the two different `engine_set` functions (`export_data.engine_set` sends only the export's values, `build/pair_fit.py` sends every final value; unifying may change verdicts: needs a decision).
- **D1 does not edit comments in files bundled into `data/engine.js`** (`engine/engine.js`, `engine/levers/*.js`), so `data/engine.js` keeps its hash.
- The `crawl_date` fallback that reads the date from `note` stays: other sessions' tests use it.

## Facts found
- Readers of `data/matches.json`: `measure/score_data.py` (34, 49, 64; also via `measure/remeasure.py` 70), `market/common.py` `read_matches` (+ `MATCH_BUYERS_KEY = 'cars'`), used by `market/funnel.py`; tests `tests/review/test_w2a_export_equality.py`, `tests/market/test_common.py`, `tests/market/test_funnel.py`; docs `DATA_API.md`, `DATA_API_MORE.md`, `MARKET_DATA_DESIGN.md`. No JS reader; the flow COMMANDS table does not name it; the site reads only `store/public`.
- Readers of `data/ports.json`: none (only the writer, the hash guard and an equality test). `market/gap.py` already calls `market_ports(pack)`.
- Rebuilding matches from `data/products.json` + `data/engine.js` + `knowledge/craft/hosts.json` equals the stored file row for row in all 3 shops, in 1.4 s / 1.9 s / 3.4 s (17m / 19m / 21m). The file holds no information of its own; a stored copy can be stale after a pack change.
- CLIs over ~10 lines: `build/run_auto.py` (the whole auto_report.md), `build/ports.py` (the whole JSON), `ai/ai.py` (JSON for status/pending/plan/ask/collect), `measure/golden.py` (one line per miss), `measure/round_score.py` (one line per role), `review/check_answers.py` (JSON up to 6000 chars), `text/chunk_transfer.py` (low priority).
- **The flow parses `ai.py` JSON output** (`flow/enrich.py` `step_ai`: `ask`, `pending`, `collect`). `ai.py` and `enrich.py` change together: `--out {build}/flow_ai_<step>.json` and the flow reads the file. `Flow._cmd` keeps the LAST output line as the result: the summary stays the last line. Exit codes are contracts (golden 1, flow 2, market 2).
- v1 usage lines and paths in docstrings: many files under `portmatch/ai`, `build`, `engine`, `measure`, `review`; real OUTPUT strings with v1 paths: `ai/backend.py` 157 (`sites/%s/data/%s`, shown in flow STOP text), `ai/claude_read.py` 180 and `review/question_check.py` 106 (texts for the answering agent: fix the path only), `build/detect_platform.py` `plan['steps']` (written into `crawl_plan.json`, a stage file; the 3 shops do not use those lines), `flow/enrich.py` 220, 243 (STOP texts naming v1 files). `knowledge/craft/terms.md` 53, `decisions.md` 17.

## Cut (one wave, disjoint files)
| Task | Owns | May change |
|---|---|---|
| V views | `build/views.py` (new), `tests/build/test_views.py` (new), `build/export_data.py`, `build/ports.py`, `measure/score_data.py`, `schema/matches.schema.json`, `schema/ports.schema.json`, `tests/review/test_w2a_export_equality.py`, `tests/build/test_p2a_hosts.py`, `tests/e2e/test_acceptance.py`; with the market session's yes: `market/common.py`, `market/funnel.py`, `tests/market/test_common.py`, `tests/market/test_funnel.py`, `docs/DATA_API.md`, `docs/DATA_API_MORE.md`, `docs/MARKET_DATA_DESIGN.md` | removes `data/matches.json`, `data/ports.json`; adds `views` hashes |
| C CLI + flow | `__main__.py`, `flow/enrich.py`, `flow/cli.py`, `ai/ai.py`, `ai/backend.py`, `measure/golden.py`, `measure/round_score.py`, `build/run_auto.py`, `review/check_answers.py`, `text/chunk_transfer.py`, `tests/flow/*`, `tests/test_cli_short.py` (new), `docs/FLOW.md`, `docs/AI_JOBS.md` | no stage file |
| D1 docstrings build + engine | `build/{classify_role,common,detect_platform,make_config,make_data,map_attrs,normalize}.py`, `engine/{bundle.py,node_runner.js,RULE_KINDS.md,rule_kinds_harness.js}`, `ids.py`, `text/page_claims.py` | no stage file |
| D2 docstrings ai + review + measure + knowledge | `ai/{category_map,key_map,claude_read}.py`, `review/{audit_site,question_check,review_queue}.py`, `measure/{remeasure,disputes}.py`, `knowledge/craft/terms.md`, `knowledge/craft/decisions.md` | no stage file |
| Lead | `shops/*/shop.json` (done, 72cd608), `shops/*/expected_v2.json`, `docs/PLAN.md`, `docs/HANDOFF.md`, `README.md` | logs every change |

Merge order: D2, C, D1, then V. A full test run after C and after V.

## Risks
- Shared working tree: an agent's full test run sees other agents' half-done edits. Each agent runs its own tests and e2e; the lead runs the full suite at merge.
- V must land in one commit with the market changes, or `tests/market/test_public_real.py` breaks. Fake-shop market tests need a monkeypatch of `views.matches`.
- C must keep the flow seeing the AI results (the slow real-21m flow test must pass) and keep every exit code.
- D2: the texts for the answering agent change only in their paths, never in their rules.
