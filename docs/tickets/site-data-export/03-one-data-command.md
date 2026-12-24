# 03: one command updates the site data

**Repo:** antohi-sevastre

**What to build:** `npm run data` does the full site update after a new portmatch export: sync, OG images, and the study date.

**Blocked by:** 02 (the site only copies and checks the file).

**Status:** ready-for-agent

**Acceptance criteria:**
- [ ] `npm run data` runs the sync, then makes the OG images. It stops at the first error.
- [ ] The study date (`STUDY_UPDATED`) comes from the data file. Nobody types it.
- [ ] A second run with the same input changes no file.
- [ ] The command prints a reminder to add a change-log row on the study pages. The row text stays manual.
- [ ] The README of the site describes the new flow: portmatch publish, portmatch export, `npm run data`, change-log row, commit.
- [ ] `npm test` and `npm run build` pass.
