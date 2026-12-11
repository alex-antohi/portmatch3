# Flow: one client enrich run (`python -m portmatch.flow.cli`)

```
python -m portmatch.flow.cli next <shop> [--fixed "what changed"] [--ai-later] [--restart]
python -m portmatch.flow.cli status <shop>
```
`next` runs steps until a STOP or `done` and prints at most 10 lines. Exit code 0 = done, 2 = stopped (someone must act).
State: `store/flow/<shop>.json` (not in git, schema `schema/state_enrich.schema.json`): current state, iteration, history of steps
(command, exit code, short result, time), open stops. Scores are NOT copied: the gate reads the held-out result and `data_site.json`.
Every command the flow runs is in ONE table, `COMMANDS` in `portmatch/flow/enrich.py`.
Every module CLI prints a SHORT summary (at most ~10 lines, the summary last) and writes its details to a file. The flow reads those files, never stdout:
`<build>/flow_ai_ask.json`, `flow_ai_pending.json`, `flow_ai_collect.json` (`ai.ai --out`; each is deleted before its run and after the flow reads it, so a stale file never counts or stays behind; a missing file after exit 0 = `step_failed`)
and `<build>/flow_result.json` (`measure.golden --out`). The flow keeps only the LAST output line of a command as `result` in the state history.

| State (next step) | Runs | Goes on when | STOP (kind) and what waits | Resume |
|---|---|---|---|---|
| build | `portmatch build <shop>` | exit 0 | `step_failed` | fix the cause, `next` |
| export | `build.export_data <build>` | exit 0 | `step_failed` | `next` |
| ai | `ai.ai ask`, `pending`, `collect` | no open question; collect done. If a map changed: build + export again; if page reads changed: export again | `ai_answers`: open job folders; a Claude Code session or subagent answers each by its README. `ai_paid`: mode is api, show `ai.ai plan` to the user, wait for a yes | `next` (paid: `ai.ai ask <build> --yes`, then `next`). `next --ai-later` goes on; open questions stay missing values in the review queue |
| queue | `review.review_queue <build>` | exit 0 | `step_failed` | `next` |
| measure | `measure.golden <build> shops/<shop>/golden/holdout_final.json` | gate passes: correct >= 90%, false allows 0, roles >= 95% (from `knowledge/<pack>/rounds.json` "thresholds" when present, else `DEFAULT_GATE`) | `holdout_set`: no `holdout_final.json`; an independent checker writes it | `next` |
| iterate | nothing | `--fixed` given | `iterate`: gate failed; a person or agent fixes the classes (shared code, pack, key map) | `next <shop> --fixed "what changed"` (iteration +1, back to build) |
| done | nothing | | | `next --restart` to begin again |

A step that fails keeps the state; running `next` again repeats it. A repeated `next` at a STOP only re-checks that STOP.
A held-out set you fixed on is no longer held out: for the next iteration a checker writes a fresh `holdout_final.json`.

Left out of v1: learn-market rounds (set 1, `round_score --add/--final`, remeasure of older shops, question check, decide),
Phase A, checker and builder agents (the STOP text says what to do), the paid API run itself, forecasts, hours, the dashboard.
