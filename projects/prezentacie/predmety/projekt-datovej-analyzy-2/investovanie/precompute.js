// Precomputes the heavy data of the interactive slides with Node: calibration grid, portfolio cloud and, when the
// price data is given, the scan of all trading rules over all stocks and periods.
// Usage: node precompute.js <output.json> [data-cache.json]. The build injects the JSON as window.WIDGET_CACHE.
"use strict";
global.d3 = require("./lib-d3.min.js");
const fs = require("fs");
const core = require("./widgets.js");

const [out, dataPath] = process.argv.slice(2);
if (!out) throw new Error("usage: node precompute.js <output.json> [data-cache.json]");
const t0 = Date.now();
const msm = core.msmGrid();
const t1 = Date.now();
const build = core.encodeBuild(core.buildData());
const t2 = Date.now();
let scan = null, pf = null, pfWin = null;
if (dataPath && fs.existsSync(dataPath)) {
  const data = JSON.parse(fs.readFileSync(dataPath, "utf8"));
  if (data.all) {
    data.all.ib = JSON.parse(fs.readFileSync(__dirname + "/data-ib01.js", "utf8").trim().replace(/^window\.IB01 = /, "").replace(/;$/, ""));
    scan = core.scanAll(data.all); pf = core.pfScan(data.all); pfWin = core.pfWindows(data.all); }
}
const t3 = Date.now();
fs.writeFileSync(out, JSON.stringify({msm, build, scan, pf, pfWin}));
console.log(`precompute: calibration grid ${t1 - t0} ms, portfolios ${t2 - t1} ms, rule scan and portfolios ${t3 - t2} ms -> ${out}`);
