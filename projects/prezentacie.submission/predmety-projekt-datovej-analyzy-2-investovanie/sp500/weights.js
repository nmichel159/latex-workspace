// Adds to data-sp500.js the monthly target weights of every method (run after fetch.py): node weights.js <talk folder>
"use strict";
const fs = require("fs"), path = require("path"), talk = path.resolve(process.argv[2]);
global.d3 = require(talk + "/lib-d3.min.js");
const core = require(talk + "/widgets.js"), file = talk + "/data-sp500.js";
const D = JSON.parse(fs.readFileSync(file, "utf8").trim().replace(/^window\.SP500 = /, "").replace(/;$/, ""));
const C = core.SPN.map(k => D.c[k]), n = D.d.length;
D.w = {};
// month ends from 1999-12 on; the weights use the closes up to the day before
const ends = d3.range(251, n - 1).filter(i => D.d[i] >= "1999-12" && D.d[i].slice(0, 7) !== D.d[i + 1].slice(0, 7));
for (const s of core.SP_SOURCES) if (s !== "1/N" && s !== core.NN) D.w[s] = Object.fromEntries(ends.map(i => [i, core.spTarget(s, C, i - 1).map(x => Math.round(x * 1e5) / 1e5)]));
// the neural network (nn.py): ensemble as a method, single networks as sources NN0..NN9
const N = JSON.parse(fs.readFileSync(path.join(__dirname, "nn.json"), "utf8")), nn = {start: N.start, years: N.years, scores: N.scores, hist: N.hist};
D.w[core.NN] = N.w;
N.seeds.forEach((w, k) => { D.w["NN" + k] = w; });
// the two linear programs (lp.py): Min. MAD and Min. CVaR 95 %
Object.assign(D.w, JSON.parse(fs.readFileSync(path.join(__dirname, "lp.json"), "utf8")));
fs.writeFileSync(file, "window.SP500 = " + JSON.stringify({d: D.d, c: D.c, w: D.w, nn}) + ";\n");
console.log(ends.length, "month ends,", D.d[ends[0]], "to", D.d[ends.at(-1)], fs.statSync(file).size, "bytes");
