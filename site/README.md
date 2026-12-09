# portmatch presentation site

A site for prospects. It shows how much of the data that decides product fit is missing from product pages, for every market we measure.
It is generic: no shop names, domains, URLs or product titles. It shows totals only.

Stack: [Vite](https://vite.dev) and vanilla JavaScript. No framework, no backend service, no paid service.

**Design.** Palette from the refs color rule «oat, marigold, forest green»: forest and oat bases, marigold only for «missing». Type: Bricolage Grotesque (condensed for big numbers) and JetBrains Mono for table numbers, both self-hosted from npm (`@fontsource-variable`). Signature visuals: a waffle grid (1 cell ≈ 1% of the checks; dashed empty cells are the missing ones), striped marigold gap bars, and a port schema for each market (product types linked to the information they need; a dashed line goes to information that is missing for at least half of the products). Floating pill navbar, dark hero band. Text is at least 14 px, tap targets at least 44 px. One motion moment (the hero waffle), off with `prefers-reduced-motion` and on live data updates. The Impeccable and Taste Skill reviews (2 December 2026) set these rules.

**Words.** One «verificare» is one product × one piece of information. Percents also show as «X din 10» (`outOf10` in `src/lib/dom.js`), next to the exact value. One heading per block: no labels above headings and no subtitles under them (ui-polish rule 8, refs). Port details stay folded, because buyers do not think in ports. Facts show only gaps: good news (a value that is almost always there, pages that are already readable) helps no client, so the page does not show it.

**Contact band.** The pages end with «Vrei să vezi cum stă magazinul tău?» and a mailto button only when `VITE_CONTACT_EMAIL` is set at dev or build time, for example in `site/.env.local` (git ignores it). Without it, the band does not show.

## Run it

You need Node.js 20 or newer. Run all commands in this folder (`site/`).

```powershell
npm install
```

```powershell
npm run dev
```

Open http://localhost:5180. The dev server reads the JSON files on each request. When a data file changes, the open page updates by itself, with no reload.

To make static files in `dist/`:

```powershell
npm run build
```

To see the built site, run `npm run preview` and open http://localhost:5181. `dist/` uses relative paths, so it works from any static host or folder.

## Pages

| Route | Page |
|---|---|
| `#/` | All markets. The finding in plain words («Adică peste 5 din 10»), with its scope, sample size and dates, then the markets: cards for 1–5 markets (each with a small port schema, «N tipuri de produs cer M informații», and the free-text share from `value_sources`), a sortable table for 6 or more. The headline is the market value for 1 market, the range for 2–4 markets, and the median for 5 or more. Markets measure different ports, so the page never ranks them. Markets that are not publishable show under «În lucru», with no number. |
| `#/piata/<id>` | One market. A «← Toate piețele» pill at the top. The finding in plain words, then «Pe scurt»: «X din 10» facts (the information missing most often, free text, pages that give the fit value as structured data, suggested products), each with the exact percent, and a «Ce trebuie să știi» box. Then «Ce informații cere fiecare tip de produs»: the port schema (`src/views/portmap.js`); tap or hover a row to light its links. Then «De la produs la valoare»: bar rows for `fit_funnel` (what happens to the products read) and `value_sources` (where the values were found), and «Toate cifrele» folded (each port: pooled share, counts, per-shop spread only when at least 5 shops count, CSV and JSON download). Then the method and «Cum citezi», then «Vezi și celelalte piețe» (links to the other markets and a «← Toate piețele» button). |
| `#/metoda` | The general method, with no data numbers. First a demo (`src/views/demo.js`): a made-up product page that the visitor steps through with buttons («Pornește robotul», «Află tipul de produs», «Caută informațiile», «Numără ce lipsește»): a scan line reads the page, the product type appears, each piece of information is looked for in title, table and description and marked found or missing. The page and the three pieces of information are placeholders, not data. Off-motion with `prefers-reduced-motion`. Then the counting rules. |

Unknown routes show a 404 page. While data loads, a skeleton shows. If the data cannot load, an error page shows.

The patterns come from statistics sites (ONS, Our World in Data, FRED, HTTP Archive Web Almanac): a sentence with the number above the fold, the sample size next to it, figure titles that state the finding, a source line, "last updated", and downloads.

## Data

The page reads a small read-only API. Today the API reads JSON files. Later a database can answer the same two routes, and the page code does not change.

| Route | Answer |
|---|---|
| `api/markets.json` | `{schema_version, markets: [...]}`: one summary row per market (name, headline, shop count, crawl dates, `generated_at`, `is_sample`). |
| `api/markets/<id>.json` | The market's `market_gap.json` as it is. Contract: `docs/DATA_API.md` section 1, `schema/market_gap.schema.json`. |
| `api/markets/<id>/<name>.json` | An extra file, only `fit_funnel`, `value_sources`, `feed_readiness` or `related_fit` (allowlist), as it is. Contract: `docs/DATA_API_MORE.md`. The summary row lists which ones a market has (`files`). |

Where the files come from (`server/market-data.mjs`):

- **Real:** `../store/public/<market>/market_gap.json`, made by `python -m portmatch.market.gap <market>`. Set `PORTMATCH_PUBLIC_DIR` to read another folder.
- **Sample:** `data/<market>/market_gap.sample.json`. The values are made up for layout. The site uses samples only when no real file exists, or when `PORTMATCH_SITE_SAMPLES=1`. It never mixes real and sample markets. With samples, the page shows a yellow «Date de probă» banner.
- **Extra files:** the market's `index.json` (`index.sample.json` for samples) says which extra files exist. The server opens only names on its allowlist (`fit_funnel`, `value_sources`, `feed_readiness`, `related_fit`), with its own file names, and checks each one: schema, leak check, same market, sums, and no numbers when not publishable. A bad extra file is left out; the market page still shows. `market_gap` schema_version 1 and 2 are both read (2 may send null per-shop spread).
- The server reads only files named exactly `market_gap.json` or `market_gap.sample.json`, in a folder with a safe market id (`a-z`, `0-9`, `_`, `-`). It never reads other files in `store/`, because they name shops.
- In dev, the server watches both folders and `../schema/`, and tells the page to fetch again when a data file or a schema changes. This works even when `store/public/` does not exist yet. A changed schema (for example a schema_version bump) is read again on the next request, with no server restart. A broken schema lets no file through until it is fixed. `PORTMATCH_SCHEMA_DIR` reads the schemas from another folder (for tests).
- `npm run build` writes the same two answers into `dist/api/` as a snapshot. A static host shows that snapshot until the next build.

Every number on a page comes from these files. The overview range and median across markets, and the weight of the biggest port, are computed in the browser from the file values. Computed values are rounded to 1 decimal, like the file values.

Text rules from `docs/DATA_API.md`: the page says «nu am găsit valoarea» (we did not find the value), never «the shop does not write it», and it says that a small part of «lipsă» can be our own reading miss.

Extra files on the market page: the buyer story from `fit_funnel` is a sentence («Pentru 55 din 100 de produse care pot fi verificate…»), never a second big number next to the headline. `value_sources` shows as «scrise doar în titlu sau în descriere», with the crawler note beside it. `feed_readiness` shows only `fit_value_as_property`: how many product pages give the value that decides fit as a structured property («Pe nicio pagină…» while `pages` is exactly 0), always with «în HTML-ul trimis de server; datele adăugate de un script după încărcare nu sunt văzute». General markup (name, price, image) is not shown: it is good news for the shop and says nothing about fit. When `fit_value_as_property.pages` is null, the fact does not show. `related_fit` shows how many suggested products have no proof that they fit, always with «O recomandare a magazinului nu este o promisiune de potrivire»; no proof is unknown, never «nu se potrivește». A null field shows no number and no bar («ascuns», with a note), and the page never computes a hidden count from other fields. A value place with 0 values is left out of the bars; a hidden minor place (AI read, inferred, owner, other) is left out too.

Port schema: the product types and their links come from `ports[].roles` in `market_gap.json`, labels from `label_product_ro`, `src/labels.js` or `label_ro`, and role `label_ro`. The page draws no line that is not in the file and gives no number per link (the file has none). Product types are ordered by the mean row of their information, so fewer lines cross. Lists are HTML text (screen readers read each row with its links); the lines are an SVG redrawn on resize.

Port labels: `src/labels.js` maps port ids to short public labels (for example `hole_mm` → «diametrul găurii»), as the contract allows until the pack has product-side labels. A port that is not in the map shows `label_ro` from the file.

**Contract note:** `docs/DATA_API.md` («The site in this repo») still says the site copies the file into `site/data/` and reads only `site/data/`. The owner chose direct reads from `store/public/` (a database later), so that line must change.

## Data check

The server checks each file before it serves it, and leaves out a bad file with a warning in the dev console. `npm run build` fails on a bad file. `npm run check` checks all real and sample files:

1. The file matches `../schema/market_gap.schema.json`. The check only reads that file. If it is missing, the schema step is skipped with a warning.
2. The headline totals equal the sums of the port rows, and each percent matches its counts.
3. No string looks like a URL, a domain or an e-mail address.
4. A market that is not publishable has no numbers.

## Files

| Path | What |
|---|---|
| `index.html` | Page shell: top bar, footer. |
| `src/main.js` | Router and render loop, live reload hook. |
| `src/api.js` | Client for the two API routes. |
| `src/views/` | `overview.js`, `market.js`, `method.js`, `portmap.js` (port schema and the small card version), `demo.js` (method demo), shared `parts.js`. |
| `src/lib/dom.js` | Element helper, Romanian number, plural and date formats. |
| `src/labels.js` | Short public port labels by market and port id. |
| `src/style.css` | Design tokens (forest + oat, marigold accent, 4 px spacing scale, one radius), light and dark. |
| `server/market-data.mjs` | Finds, reads and checks the data files. Used by the dev server, the build and the check. |
| `vite.config.js` | Vite plugin that serves the API in dev and writes it into `dist/` on build. |
| `scripts/check-data.mjs` | `npm run check`. |
| `data/<market>/` | Sample files. |
