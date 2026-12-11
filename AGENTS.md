# Rules for agents in portmatch v3

Read `README.md` (layout), `docs/HANDOFF.md` (state, how the lead and the agents work) and `docs/GAMEPLAN_2026-12-03.md` (current wave). Keep this file short.

## Working as the lead session (Alex, 2026-12-11)
- Commit and push each finished, tested step yourself. Do not ask first.

## Working as a task agent
- Touch only the files your brief says you own. Do not commit. Use LF line endings.
- Run tests with `PORTMATCH2_BUILD` set to a temp folder.
- Say in your report which files you changed and why.
- If the permission layer refuses an action, stop and report it. Do not try another way.

## Shop data (Alex, 2026-12-03)
- No shop data and no shop name or domain in git. Shop data lives in the data folder (`PORTMATCH2_DATA`, default `../portmatch3-data`: `shops/`, `public/`, `crawl/`). Tests use invented shops on `*.example.test` domains.
- Old shops are never crawled or parsed again because of a code change. A build change rebuilds all shops from their saved fact rows, in the background. No compare with old output, no hashes, no "prove nothing changed". One slightly wrong shop is fine.
- New shops: read the product feed first; crawl pages only when there is no feed. Sample about 500 products per shop for market numbers; a shop with at most 1500 products is read whole (Alex, 2026-12-10); a full catalogue of a big shop only for a shop that gets its own report.

## How a change is checked
1. Fast tests (synthetic, about 20 s).
2. If the change touches building or rules: `python -m portmatch.measure.check <shop>` on one shop you work on: held-out gate (0 false allows is hard; a few lost cases are fine) and the aggregate check (a move over 1 percentage point is printed, never fails).
Nothing else. No full real-shop retest.

## Language
Talk to the user by the user's own global instructions. Code, file names, comments and docs: English. Buyer- and owner-facing text: plain Romanian.

## Hard rules
- Never invent a product value. Missing = unknown. Unknown never means «nu se potrivește».
- A rule blocks only with a basis (physical / standard / safety / identity) or a page quote (lists).
- Domain words only in `knowledge/<market>/pack/`. The engine stays generic (a test checks it).
- AI only proposes. Code checks every answer. The engine decides every fit.
- What cannot be decided goes to the review queue, never guessed.
- Shops are read-only: GET only, no cart, forms or logins. Never pass a CAPTCHA, bot check or age gate. Respect robots.txt.
- Paid API calls only after the user's yes on the cost. For now Alex starts a Claude agent for crawling, AI jobs (session mode) and the rest; the paid API is only for a future mode where the program runs fully by itself (Alex, 2026-12-11).
- Never commit `.env` or a key.

## How code is written
- One implementation per piece of logic (no Python/JS twins).
- Each tool is a function with a thin CLI. A CLI prints a SHORT summary (at most ~10 lines); details go to a file.
- Every bug: a test first, then the fix.
- Imports are package imports (`from portmatch.build import ...`). No `sys.path` hacks.
- Paths come from `portmatch/paths.py`. Never hard-code a repo path.
- Every file we write has a schema in `schema/`.
