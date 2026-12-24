# 01: portmatch writes one site-ready file

**Repo:** portmatch3

**What to build:** `python -m portmatch.market.export_site` reads the public files of the markets and writes one file, `site_markets.json`, to the public data folder. The file has the shape that the site (antohi-sevastre) uses today in its `market-data.json`. After this, portmatch owns the shape, and a renamed field fails a portmatch test, not the site.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

**Facts (2026-12-24):**
- The site's sync script holds the reshape logic today. Move it; do not keep two copies after ticket 02.
- The market index lists only `market_gap`, `fit_funnel` and `feed_readiness`. It does not list `value_sources`, which the site needs. Add it to the index first, with its schema.
- 10 markets are publishable now. The site has pages for only two: `craft` and `network`. The export holds every publishable market. The site picks (ticket 02).
- A test on the real public files already checks that no known shop name or domain is in them. The site's pattern check (URL, domain, e-mail) has no portmatch equivalent.

**Acceptance criteria:**
- [ ] The market index lists `value_sources`.
- [ ] The export takes its markets from the indexes. It skips a market with a missing or not publishable file, and prints why.
- [ ] The file has a `schema_version` and a schema in `schema/`. The export validates before it writes. It writes a copy of the schema next to the file.
- [ ] The export stops, and writes nothing, if a string looks like a URL, a domain or an e-mail. A test with an invented shop proves it.
- [ ] For `craft` and `network`, the `markets` values equal the output of the site's current sync script on the same input. Compare parsed values, not bytes (Python and JS print numbers differently). Do not compare with the site's committed file: it is from an older publish.
- [ ] The CLI prints at most 10 lines. The fast tests pass.

**Rules:** Never name a shop. Do not commit the exported file: it is data. Do not change how a number is calculated.
