// `npm run check`: checks every data file the site can show (real and sample): each market_gap file,
// and the extra files its index lists (fit_funnel, value_sources).
// Prints a short summary. Exits 1 on any problem. The rules live in server/market-data.mjs.
import { relative } from "node:path";
import { allFiles, activeFiles, readFile, extrasOf, schemaFound, PUBLIC_DIR, SITE_DIR } from "../server/market-data.mjs";

const files = allFiles();
const problems = [];
let extras = 0;
for (const f of files) {
  const where = relative(SITE_DIR, f.path);
  problems.push(...readFile(f).problems.map((p) => `${where}: ${p}`));
  const x = extrasOf(f);
  extras += Object.keys(x.files).length;
  problems.push(...x.problems.map((p) => `${where} (extra): ${p}`));
}
if (files.length === 0) problems.push("no market_gap file found");

const active = activeFiles();
const source = active.length && !active[0].isSample ? relative(SITE_DIR, PUBLIC_DIR) : "site/data samples";
if (!schemaFound()) console.log("warning: schema/market_gap.schema.json not found, schema check skipped");
console.log(`check-data: ${files.length} market file(s) + ${extras} extra file(s), ${problems.length} problem(s); site shows ${active.length} market(s) from ${source}`);
for (const p of problems.slice(0, 8)) console.log(`  - ${p}`);
if (problems.length > 8) console.log(`  ... and ${problems.length - 8} more`);
process.exit(problems.length ? 1 : 0);
