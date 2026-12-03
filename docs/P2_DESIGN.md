# Phase 2 design notes (Fable advisor, 2026-12-02)

## 1. Python/JS twins (task P2c)

**Decision (Alex, 2026-12-02): remove, do not sync.** v2 is beads only. Code and tests that beads does not use (car and phone logic, the oracles, unused levers and parsers) are deleted; v1 is the archive. A future market brings back only what it needs, in one language. This also removes risk 1 below (no auto-pack shop and no differential test needed). Done in P2c (2026-12-02): no lever is left in both languages, so the table below is history. Kept in JS: `compat_list`, `gift_safety`, `recipe_calc`, `search_norm`, `site_ux`; kept in Python: `chunk_transfer`, `mention_scope`, `page_claims`.

Facts:
- `engine.js` calls most levers at buyer time (the chosen host against product data). Runtime stays JS.
- `mention_scope.js` is in the bundle, but `engine.js` never calls it.
- The build uses only: `compat_list.parse_compat/key_of`, `phone_models.extract/label`, `quantity_type.classify`, `mention_scope.*`, `title_units.*`, `page_claims.own_text`, and `gift_safety.py` (`brands_named`, `consumable_specific`) in `bundle.py`.
- Neither side is a superset of the other (the Python files are about twice the JS size).
- 5 oracle files in `tests/engine/oracle/` equal `portmatch/text/` (only the imports differ).

Per lever:
| Lever | Keep | How |
|---|---|---|
| mention_scope | Python | drop the JS file from the bundle `LEVERS` (changes `data/engine.js`: declare it) |
| title_units, page_claims, chunk_transfer | Python | no twin |
| size_fit, thread_pair, recipe_calc, host_derive, model_match | JS | freeze the oracle verdicts into JSON case files, then delete the oracles |
| site_ux, search_norm | JS | no twin |
| identity | JS | Python keeps only `name_key` (used by `compat_list.py`), with a shared case file |
| quantity_type, phone_models, gift_safety | JS | one batch Node helper per build stage |
| compat_list | both | trim each side to its live callers; a shared case file for `key_of` and `parse_compat` |

Order:
1. Delete the 5 duplicate oracles; point the legacy tests at `portmatch.text`. No risk.
2. Case files for the 5 JS-only levers.
3. Drop `mention_scope.js`.
4. A differential test, Python vs JS, over all raw titles of all shops.
5. Switch quantity_type, phone_models, gift_safety, one at a time, only at zero diff.
6. compat_list last.

## 2. Orchestrator (task P2e)

One learn-market round:
| State | Command | Gate | Stops for |
|---|---|---|---|
| new_shop | none | `shops/<id>/raw`, `shop.json` with a pack | agent (builder) |
| build | `portmatch build`, `build.export_data` | stage files valid | |
| ai | `ai.ai ask`, then `collect` | every answer passes; roles changed → build once more | AI; in api mode the owner's yes on `plan` |
| queue | `review.review_queue` | file valid | |
| set1 | none | `golden/holdout.json`, no open doubts | checker 1 |
| first_score | `measure.golden`, `round_score --add` | result written | |
| rebuild (loop, counted) | build, export, queue, golden set 1, `measure.remeasure` | tests pass, no older shop falls; exit on `next --data-right` | agent (fixes) |
| set2 | `measure.golden` on `holdout_final.json` | set exists, no open doubts | checker 2 |
| questions | `question_check export-job` / `import-answer` | answer imported | checker |
| final | `round_score --final --iterations N` | pass or fail recorded | |
| decide | `round_score --state` | no open principle ≥10%, no PLATEAU | owner |

An enrich-client run uses the same states without set1 and `--add`. `new_shop` waits for the client export. A fail goes back to rebuild and needs another fresh set. Owner answers: wait, then `check_answers`, then rebuild.

State: derive gates from files. Store only what files cannot say (rebuild count, waiting, "data right"). `knowledge/<market>/rounds.json` stays the score record; do not copy scores.

Leave out of version 1: Phase A, agent spawning (print the brief path), forecasts, hours, worktree merges, the dashboard.

## 3. Risks (guards to add before wave 2)

1. The acceptance test covers 3 beads shops only. The twins are mostly car and phone logic (compat_list, phone_models, identity, the brand guard). Before P2c: the differential test (twins step 4), and one shop of the auto pack in `tests/e2e`.
2. Wave 1 overlap: P2a owns `__main__.py`; P2e reports its CLI lines and the lead adds them. Keep the P2e command list as one data table, so P2a/P2b changes need one edit.
3. Byte equality stops being a guard when three tasks change outputs on purpose. Compare per-case held-out verdicts (`baseline_v1.json` has them): a case that v1 got right must stay right, or be declared. 17m has no stored AI answers, so AI changes are tested on 2 shops only.

## Side findings
- `portmatch/build/make_data.py:113` imports `portmatch.text.host_slot`, which does not exist (3dprint path; dead for beads).
- `portmatch/text/requirement_parse.py` has no build caller.
