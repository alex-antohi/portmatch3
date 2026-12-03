import { defineConfig } from "vite";
import { listMarkets, readMarket, readExtra, PUBLIC_DIR, SAMPLE_DIR, SCHEMA_DIR, DATA_FILE_NAMES, MARKET_ID } from "./server/market-data.mjs";

// Serves the market data as a tiny read-only API:
//   GET api/markets.json                -> summary of all markets
//   GET api/markets/<id>.json           -> one market_gap file
//   GET api/markets/<id>/<name>.json    -> one extra file (fit_funnel, value_sources), allowlisted
// Dev: files are read on each request, and a change in store/public pushes a reload event.
// Build: the same answers are written into dist/api/ as a snapshot.
function marketData() {
  // A data file, or a schema the server checks them with (a new schema can let a file in or keep it out).
  const slash = (p) => p.replace(/\\/g, "/").toLowerCase();
  const schemaDir = `${slash(SCHEMA_DIR)}/`;
  const isDataFile = (file) => {
    const f = slash(file);
    return DATA_FILE_NAMES.some((n) => f.endsWith(`/${n}`)) || (f.startsWith(schemaDir) && f.endsWith(".schema.json"));
  };
  const send = (res, status, body) => {
    res.statusCode = status;
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.setHeader("Cache-Control", "no-store");
    res.end(JSON.stringify(body));
  };
  const warnRejected = (logger, rejected) => {
    for (const r of rejected) logger.warn(`[market-data] ${r.market}: ${r.problems[0]}`);
  };

  return {
    name: "portmatch-market-data",

    configureServer(server) {
      server.watcher.add([PUBLIC_DIR, SAMPLE_DIR, SCHEMA_DIR]);
      const onChange = (file) => {
        if (isDataFile(file)) server.ws.send({ type: "custom", event: "market-data:changed", data: {} });
      };
      server.watcher.on("add", onChange).on("change", onChange).on("unlink", onChange);

      server.middlewares.use((req, res, next) => {
        const url = (req.url || "").split("?")[0];
        if (req.method !== "GET" || !url.startsWith("/api/")) return next();
        if (url === "/api/markets.json") {
          const { body, rejected } = listMarkets();
          warnRejected(server.config.logger, rejected);
          return send(res, 200, body);
        }
        const extra = url.match(/^\/api\/markets\/([^/]+)\/([a-z_]+)\.json$/);
        if (extra) {
          const doc = MARKET_ID.test(extra[1]) ? readExtra(extra[1], extra[2]) : null;
          return doc ? send(res, 200, doc) : send(res, 404, { error: "not found" });
        }
        const m = url.match(/^\/api\/markets\/([^/]+)\.json$/);
        const doc = m && MARKET_ID.test(m[1]) ? readMarket(m[1]) : null;
        return doc ? send(res, 200, doc) : send(res, 404, { error: "not found" });
      });
    },

    generateBundle() {
      const { body, rejected } = listMarkets();
      if (rejected.length) this.error(`market data has problems: ${rejected.map((r) => `${r.market}: ${r.problems[0]}`).join("; ")}`);
      this.emitFile({ type: "asset", fileName: "api/markets.json", source: JSON.stringify(body) });
      for (const { market, files } of body.markets) {
        this.emitFile({ type: "asset", fileName: `api/markets/${market}.json`, source: JSON.stringify(readMarket(market)) });
        for (const name of files) {
          this.emitFile({ type: "asset", fileName: `api/markets/${market}/${name}.json`, source: JSON.stringify(readExtra(market, name)) });
        }
      }
    },
  };
}

export default defineConfig({
  base: "./",
  plugins: [marketData()],
  server: { port: 5180, strictPort: true },
  preview: { port: 5181, strictPort: true },
});
