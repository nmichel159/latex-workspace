"""Networks of growth.py, benchmarks and the P/E rule on 2000-2026 -> data-articles.js. python growth_results.py <talk folder>"""
import json
import os
import sys

import numpy as np
import pandas as pd
import torch

import pe
from growth import ARCH, SETS, YEARS
from nets import HERE, RAW, load, month_ends, simulate, stats

PERIODS = {"2000–2026": ("1999-12-31", "2026-12-31"), "2000–2009": ("1999-12-31", "2009-12-31"), "2010–2019": ("2009-12-31", "2019-12-31"), "2020–2026": ("2019-12-31", "2026-12-31")}


def buys(df, W, i0, i1, cost=0.001):
    """number of purchases: at the start every asset with a weight, then at each monthly trade every asset whose weight rises by more than 0.1 % of the portfolio"""
    R = np.c_[df.iloc[:, :10].to_numpy(), df["CASH"].to_numpy()]
    v = 1 - cost
    h, n = v * W[i0], int((W[i0] > 0.001).sum())
    for i in range(i0 + 1, i1 + 1):
        h = h * (1 + R[i])
        v = h.sum()
        if i in W and i < i1:
            n += int((W[i] - h / v > 0.001).sum())
            v *= 1 - cost * np.abs(W[i] - h / v).sum()
            h = v * W[i]
    return n


def main(talk):
    df = load()
    me = month_ends(df)
    res = torch.load(os.path.join(RAW, "growth.pt"), weights_only=True)
    tab = {(r["arch"], r["set"], r["year"], r["seed"]): dict(zip(r["i"], r["W"].numpy())) for r in res}
    S = sorted({r["seed"] for r in res})
    end = {y: df.index.searchsorted(pd.Timestamp(f"{y}-12-31"), side="right") - 1 for y in YEARS}
    s = open(os.path.join(talk, "data-sp500.js"), encoding="utf-8").read().strip()
    j = json.loads(s[len("window.SP500 = "):].rstrip(";"))
    spy = pd.Series(j["c"]["SPY"], index=pd.to_datetime(j["d"]))
    rf, ten = df["CASH"].to_numpy(), np.r_[np.full(10, 0.1), 0.0]
    pew, _ = pe.index_weights(df, me, pe.shiller())
    sel = json.load(open(os.path.join(HERE, "growth.json")))
    out = {"modes": {}, "folds": [{k: t[k] for k in ("arch", "set", "epochs", "val", "base", "folds")} for t in sel]}
    for mode in ("zmrazené 1999", "doučené 2009 a 2019"):
        def w(a, k, seeds):
            o = {}
            for i in me:
                y = 1999 if mode[0] == "z" else max(q for q in YEARS if end[q] <= i)
                o[i] = np.mean([tab[(a, k, y, q)][i] for q in seeds], 0)
            return o
        P, SW = {}, {}
        extra = sorted({(r["arch"], r["set"]) for r in res if r["arch"] not in ARCH})          # e.g. "CNN + sviečky" of candles.py
        for a, k in [(a, k) for k in SETS for a in ARCH] + extra:
            n = a + (" + P/E a krivka" if k != "výnosy" else "")
            P[n], SW[n] = w(a, k, S), [w(a, k, [q]) for q in S]
        P["1/10 mesačne"] = {i: ten for i in me}
        P["P/E a EPS (index)"] = pew
        block = {"lines": {}, "stats": {}, "seeds": {}, "cash": {n: round(float(np.mean([x[10] for x in W.values()])), 3) for n, W in P.items()},
                 "top": {n: round(float(np.mean([x[:10].max() for x in W.values()])), 3) for n, W in P.items()}}
        for per, (a, b) in PERIODS.items():
            i0, i1 = df.index.get_loc(pd.Timestamp(a)), df.index.searchsorted(pd.Timestamp(b), side="right") - 1
            days, f = df.index[i0:i1 + 1], rf[i0 + 1:i1 + 1]
            r = {n: simulate(df, W, i0, i1) for n, W in P.items()}
            r["Kúp a drž S&P 500 (SPY)"] = (0.999 * spy.reindex(days).to_numpy() / spy.loc[days[0]], 0.0)
            block["stats"][per] = {n: {x: round(y, 5) for x, y in stats(*q, f).items()} for n, q in r.items()}
            for n in r:
                block["stats"][per][n]["buys"] = 1 if n not in P else buys(df, P[n], i0, i1)
            block["seeds"][per] = {n: [{x: round(y, 4) for x, y in stats(*simulate(df, x_, i0, i1), f).items()} for x_ in l] for n, l in SW.items()}
            if per == "2000–2026":
                keep = list(range(0, len(days) - 1, 5)) + [len(days) - 1]
                out["d"] = [days[k].strftime("%Y-%m-%d") for k in keep]
                block["lines"] = {n: np.round(q[0][keep] / q[0][0], 4).tolist() for n, q in r.items()}
        out["modes"][mode] = block
        pd.set_option("display.width", 200)
        for per in PERIODS:
            print(mode, per, "\n", pd.DataFrame(block["stats"][per]).T.round(3).assign(cash=pd.Series(block["cash"]), top=pd.Series(block["top"])).to_string())
        print({n: (round(min(x["end"] for x in l), 2), round(max(x["end"] for x in l), 2)) for n, l in block["seeds"]["2000–2026"].items()})
    open(os.path.join(talk, "data-articles.js"), "w", encoding="utf-8", newline="").write("window.ARTICLES = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    main(sys.argv[1])
