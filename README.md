# portmatch v3

[![tests](https://github.com/alex-antohi/portmatch3/actions/workflows/test.yml/badge.svg)](https://github.com/alex-antohi/portmatch3/actions/workflows/test.yml)
![python](https://img.shields.io/badge/python-3.12-blue)
![tests passed](https://img.shields.io/badge/tests-864%20passed-brightgreen)
![license](https://img.shields.io/badge/license-All%20rights%20reserved-lightgrey)

Reads an online shop's product catalogue, finds which products fit together, and shows what is missing.

## What it does

- Reads a shop's product feed. It reads the shop's public pages only when there is no feed.
- Finds which products fit together, and writes the reason for each fit.
- Uses AI only to propose matches. Plain code checks every answer before it is shown.
- Shows gaps: products a catalogue lacks for the fits that buyers need.
- Reads public pages only (GET requests, `robots.txt` respected). It never logs in or buys anything.

## Example output

This is a check case from an invented test shop (`craft1`). The bead hole (1 mm) takes the cord (1 mm), so the test expects `fits` or `warn`. The reason is in Romanian, the buyer language.

```json
{
  "id": "h02",
  "host": "Șnur de 1 mm",
  "product": "https://perlute-mici.example.test/margele-de-sticla-rotunde-6-mm-gaura-1-mm-50-buc",
  "expect": ["fits", "warn"],
  "why": "Gaura de 1 mm primește șnurul de 1 mm."
}
```

## How it works

```mermaid
flowchart LR
    feed[Product feed] --> facts[Fact rows]
    crawl[Page crawl<br/>only when no feed] --> facts
    facts --> build[Build<br/>roles, attributes, port values]
    build --> ai[AI proposes<br/>category map, key map, page reads]
    ai --> checks[Code checks<br/>every answer]
    checks -->|only checked answers| build
    build --> engine[JS fit engine]
    engine --> fits[Fits with reasons]
    build --> gaps[Gaps<br/>missing values per product type]
```

Facts come from a feed or from public pages. The build turns them into products with a role and port values (hole size, cord thickness, and so on). The AI may propose a category role, a spec key meaning, or a value quoted from a page. Code checks each answer. The build uses only the checked answers. The JS engine alone decides every fit. A value that nobody states stays unknown and shows up as a gap.

### How AI is kept honest

| AI step | Code check | What the check rejects |
|---|---|---|
| Category map: product category to role (`ai/category_map.py`) | `check` | A category that was not asked. A role that the market pack does not have. A role that the product titles contradict (needs 90% agreement when 3 or more titles give a role; with fewer, only a full match passes). A category the answer skipped. |
| Key map: shop spec key to port (`ai/key_map.py`) | `validate` | A key that was not asked. A port that the market does not have. An enum value that is not allowed. Values that disagree with known page values (needs 98% on 5 or more overlaps). Fewer than 95% of values readable. Numbers outside the range other shops show (with a 20% margin). |
| Page read: value from the page text (`ai/claude_read.py`) | `verify` | A port that was not asked. A quote that is not in the page text. A number that is not in the quote. An enum value that is not allowed, or that the pack reads differently from the quote. |
| Fit verdict | none: the AI never gives one | The engine decides every fit. A rule blocks only with a stated basis or a page quote. Unknown never means "does not fit". |

A paid API call needs an explicit `--yes`. What the code cannot decide goes to a review queue, never to a guess.

## Sample gap report

Gaps are products a catalogue does not describe well enough to match. This is the gap report of the invented test shop `craft1` (27 products), from `python -m portmatch demo --full`. The engine could not give a verdict for these because the value is missing, so it says "unknown" and does not guess.

| Product type | Missing value | Products missing it |
|---|---|---|
| jewelry clasp | attachment ring inner diameter | 2 of 2 |
| jump ring | inner diameter | 2 of 2 |
| jump ring | wire thickness | 2 of 2 |
| seed bead | hole diameter | 2 of 2 |
| bead cap | hole diameter | 1 of 1 |
| cord end | inner diameter | 1 of 1 |
| earring hook | hole diameter | 1 of 1 |
| head pin | thickness | 1 of 1 |
| pendant | hole diameter | 1 of 1 |

## Tech stack

- Python 3.12 or newer, with the Anthropic SDK for the optional AI steps.
- A JavaScript fit engine, run with Node.js.
- jsonschema, beautifulsoup4 and lxml. pytest and pytest-xdist for tests.

## Quick start

You need Python 3.12 or newer and Node.js (for the fit engine).

Windows:

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
set PYTHONUTF8=1
.venv/Scripts/python.exe -m portmatch demo
```

Linux or macOS:

```
python3 -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt
PYTHONUTF8=1 .venv/bin/python -m portmatch demo
```

`demo` runs the whole pipeline on the invented shop `craft1`. It uses the saved AI answers of the fixture, so it needs no API key and no network. It prints the fits and the gaps. Add `--full` to see every row. Shop data is not in this repo.

## Tests

```
.venv/Scripts/python.exe -m pytest -q tests
```

On Linux or macOS, use `.venv/bin/python`. The fast suite uses invented shops, not real shop data. It has 864 tests plus 1 skipped. It took about 60 to 90 seconds on a Windows 10 laptop with `pytest-xdist`.

The eval report shows precision and recall of the engine on the held-out cases of the invented shops. It runs offline, and CI writes it to the job summary:

```
.venv/Scripts/python.exe -m portmatch.measure.eval_report
```

## Contributing

Layout, data folder, commands and agent rules are in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

All rights reserved. Source is public for portfolio review. See LICENSE.
