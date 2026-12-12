# AI jobs: one question each

AI only proposes. Code checks every answer. The engine decides every fit. Each job asks ONE question and has its own job folder, schema and store.
`<shop>` below is the build folder of the shop (`store/shops/<id>/`, or `PORTMATCH2_BUILD`); the stored answers live in `shops/<id>/ai/` (sources, in git) and are copied to `<shop>/data/` by the build.

| Job (task) | ONE question | Job folder / file | Answer file | Store (per backend) | Module |
|---|---|---|---|---|---|
| `category_map` | Which market role does this shop category have? | `data/ai_catmap/job.json` | `answer.json` | `data/category_map.json` | `ai/category_map.py` |
| `key_map` | Which port does this spec key carry? | `data/ai_keymap/job.json` | `answer.json` | `data/key_map.json` | `ai/key_map.py` |
| `value_map` | Which allowed value does this value word say? | `data/ai_valuemap/job.json` | `answer.json` | `data/key_map.json` (merged into the key_map answer) | `ai/key_map.py` |
| `page_read` | Which port values does this product page state, with the quote? | `data/ai_jobs/jobs_NNN.jsonl` | `answers.jsonl` | `data/ai_reads.json` | `ai/claude_read.py` |

Backend labels (same in every store): `api` (production and final tests; PAID, needs the user's yes on `ai.ai plan`) and `agent` (development: a Claude Code session answers the job files). `api` wins over `agent` when both exist. Mode comes from `PORTMATCH_AI` (`session` default, `api`). Run order: category_map, key_map, value_map (after the key_map answer is imported), page_read. CLI: `python -m portmatch.ai.ai status|pending|plan|ask|collect <build> [--out FILE]` (stdout: 1-3 summary lines, the last names the file; the full JSON goes to `--out`, default `<build>/ai_<command>.json`; the flow passes `--out <build>/flow_ai_<step>.json` and reads it); every job module also has a thin CLI (`plan`, `run`, `export-job`, `import-answer`).

## category_map
- Input: `{site, roles: [{role, label}], categories: [{category, products, no_role, title_roles, titles[]}]}`. Asked only for categories no pack category rule matches that hold a product with no role.
- Output: `{categories: [{category, role: string|null}]}`.
- Code checks: the role exists in the pack; the category was asked; the pack TITLE rules on the same products agree (validated: at least 3 products and 90% agree; plausible: 1-2 products, all agree; confirm: no product has a title role, goes to the review queue; rejected: otherwise). The title rule always wins in the build.

## key_map (job 1)
- Input: `{site, prompt_version, ports: [{attr, label, kind}], keys: [{key, products, samples[]}]}`. Keys the pack already knows, shop bookkeeping keys and filter-bucket keys (ranges) are not asked. No allowed values are sent: the question is only which port.
- Output: `{keys: [{key, attr: string|null}]}`. `null` = the key carries no port.
- Code checks (`validate`): the key was asked and the port exists. A key that overlaps known values is validated when at least 98% of at least 5 agree. With no overlap, 95% of the values must parse and a number must lie inside the port range of the OTHER shops (`<build root>/<shop>/data/products.json`, at least 10 values, the current shop excluded). A text map with no range to check is `confirm`: it waits for a person. Statuses: validated, plausible, rejected, no_port, not_answered.

## value_map (job 2)
- Input: `{site, prompt_version, keys: [{key, attr, label, allowed[], products, samples[]}]}`. Only keys that the key_map answer mapped to an enum port, and that have no value words yet.
- Output: `{keys: [{key, value_map: [{raw, value: allowed value|null}]}]}`.
- Code checks: a mapped value must be an allowed value (else the whole key is rejected); then the same `validate` checks as job 1 run on the merged answer (the value words are used to read the shop's values).
- Compatibility: the stored `answer` in `key_map.json` is the MERGED answer, in the old shape `{keys: [{key, attr, value_map}]}`. An OLD answer (one answer with `value_map` inside each key) is read as it is (`split_answer` converts it to the two new answers; `merge_answer` goes back). A key answer imported alone keeps the value words answered before. `remeasure` re-checks the stored `answer` unchanged.

## page_read
- Input, one line per product: `{key, id, fields: [{attr, label, kind, allowed?}], text}`. `kind` is `enum`, `number` or `range` (a pack entry of type `range`). `key` = sha1 of product id + page text + the prompt version: `PROMPT_VERSION` (1), or `RANGE_PROMPT_VERSION` (2) when the job asks a range port. Asked only for ports still missing after page reading, learned keys and inference, and not for ports the page contradicts.
- Output, one line per job: `{key, ports: [{attr, value: string|null, quote: string|null}]}`. A range value is `"lo-hi"` (for example `"190-215"`; `-`, `–`, `..` or `to` between), or one number when the page states only one.
- Code checks: the quote is in the page text; the value is an allowed value, a number or a range; a number appears in the quote; an enum value agrees with what the pack patterns read from the quote. A range: lo <= hi; when the pack's range patterns read the quote (with their units), the answer must be one of their readings (so one bound of a written range, «190-215» answered as 190, is dropped); when they read nothing, every bound must be a number written in the quote (no computed bound: «210 ± 10» is never 200-220). Stored with source `ai_read` and check level `checked` (pack agrees) or `quoted` (pack silent; goes to the review queue).
- Range ports in the store and the export: the store keeps `[lo, hi]`, or `[n]` for one number. `build/export_data.ai_value` gives the pack shape as for a page range (`$lo`, `$hi`, `$q`: `{lo, hi, q}`). One number becomes the range n-n: never wider than the quote. A pack entry with `"ai_single": "none"` does not use one number (the port stays missing; use it when a rule must not block on one recommended value). An old reading of a range port (one bare number, from before 2026-12-11, when a range was asked as «a number») is not used: the port is missing and its job (new key, prompt version 2) is asked again.
- Carry to a changed page text (`claude_read.carry`, 2026-12-11): a new text gets a new job key. Before a job is asked, the answers of the same product on an earlier text are re-checked on the new text. A value carries only when `verify()` accepts it on the new text (its quote is still there and the pack still reads the same value); it keeps its first `reader` and `read_at`. A null («not stated») carries only when the new text adds no folded word the old text did not have. Every other port is asked again (`open`). The export (`build/export_data`) uses only the readings of the product's current page text (`claude_read.text_keys`), so a value of an old text that did not carry never reaches `products.json`. Schema: `schema/ai_reads.schema.json`.

## Open questions check

`python -m portmatch.ai.ai uncovered [<ids>|--market <m>] [--fresh]` lists the questions a fresh build would ask that no stored answer in `shops/<id>/ai/` covers. Goal line 8 («no open AI jobs») means this check reports 0; `ai pending` alone is not enough, because a build writes no job folder. Collect and copy the AI files before `next --restart`: a restart copies the data folder's AI files over the store.

## Prompts and versions
Prompts are market-neutral (no cars, no wheels). `key_map` `PROMPT_VERSION` is 2 (split jobs); stored version 1 answers are still read. `claude_read` `PROMPT_VERSION` stays 1: its cache key holds only that number, not the prompt text, and the wording change (neutral text) does not change what a stored read means, so all stored reads still import. A change of meaning must bump it, and then the old reads must stay readable (keep the old key as a fallback). The range question (2026-12-11) changed the meaning for range ports only: a job that asks a range port uses `RANGE_PROMPT_VERSION` 2 in its key, so only those jobs are asked again; the export reads the readings of both prompt versions on the current page text, and drops the old one-number readings of range ports.
