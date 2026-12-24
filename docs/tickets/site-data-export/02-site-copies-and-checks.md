# 02: the site only copies and checks the file

**Repo:** antohi-sevastre

**What to build:** the sync script reads the one exported file, checks it against the schema next to it, and writes the markets that the site shows to `market-data.json`. It has no knowledge of the portmatch source fields.

**Blocked by:** 01 (portmatch writes one site-ready file).

**Status:** ready-for-agent

**Acceptance criteria:**
- [ ] The reshape code and the per-market file reads are gone from the sync script.
- [ ] The script stops with a clear message, and keeps the old file, if the export is missing, fails the schema, or does not have a market that the site shows.
- [ ] The list of shown markets is in one place. It stays `craft` and `network`. New markets need their own pages and are not part of this work.
- [ ] `PORTMATCH_PUBLIC_DIR` still sets the source folder.
- [ ] Tests cover a good file, a file that fails the schema, and a missing market.
- [ ] `npm test` and `npm run build` pass. With the same portmatch input, the study pages show the same numbers as before.

**Rules:** Never name a shop. Do not type a number by hand. `market-data.json` stays committed, because Vercel cannot see the data folder.
