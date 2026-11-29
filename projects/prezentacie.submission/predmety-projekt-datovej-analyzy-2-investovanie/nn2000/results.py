"""Frozen networks, benchmarks and the P/E rules on 2000-2026 -> data-nn2000.js of the talk. python results.py <talk folder>"""
import json
import os
import sys

import numpy as np
import pandas as pd
import torch

import pe
from nets import ARCH, HERE, RAW, load, month_ends, simulate, stats, weights

PERIODS = {"2000–2026": ("1999-12-31", "2026-12-31"), "2000–2009": ("1999-12-31", "2009-12-31"), "2010–2019": ("2009-12-31", "2019-12-31"),
           "2020–2026": ("2019-12-31", "2026-12-31")}


def main(talk):
    df = load()
    me = month_ends(df)
    sel = json.load(open(os.path.join(HERE, "select.json")))
    fin = torch.load(os.path.join(RAW, "frozen.pt"), weights_only=True)
    raw = weights(df, fin, me)
    nets = {a: np.mean([w for (b, _), w in raw.items() if b == a], 0) for a in ARCH}
    sig_w, sig = pe.index_weights(df, me, pe.shiller())
    ten = np.r_[np.full(10, 0.1), 0.0]
    rf = df["CASH"].to_numpy()
    s = open(os.path.join(talk, "data-sp500.js"), encoding="utf-8").read().strip()
    j = json.loads(s[len("window.SP500 = "):].rstrip(";"))
    spy = pd.Series(j["c"]["SPY"], index=pd.to_datetime(j["d"]))
    P = {a: {i: nets[a][k] for k, i in enumerate(me)} for a in ARCH}
    P["1/10 mesačne"] = {i: ten for i in me}
    P["P/E a EPS (index)"] = sig_w
    out = {"lines": {}, "stats": {}, "seeds": {}, "chosen": sel["chosen"], "grid": sel["grid"], "folds": [1959, 1969, 1979, 1989]}
    for name, (a, b) in PERIODS.items():
        i0 = df.index.get_loc(pd.Timestamp(a))
        i1 = df.index.searchsorted(pd.Timestamp(b), side="right") - 1
        days = df.index[i0:i1 + 1]
        res = {}
        for k, W in P.items():
            res[k] = simulate(df, W, i0, i1)
        res["Kúp a drž 1/10"] = simulate(df, {i0: ten}, i0, i1)
        res["Kúp a drž S&P 500 (SPY)"] = ((1 - 0.001) * spy.reindex(days).to_numpy() / spy.loc[days[0]], 0.0)
        assert np.isfinite(res["Kúp a drž S&P 500 (SPY)"][0]).all()
        out["stats"][name] = {k: {m: round(v, 5) for m, v in stats(*r, rf[i0 + 1:i1 + 1]).items()} for k, r in res.items()}
        out["seeds"][name] = {}
        for x in ARCH:
            l = []
            for (b_, sd), w in raw.items():
                if b_ == x:
                    vs, t = simulate(df, {i: w[k] for k, i in enumerate(me)}, i0, i1)
                    l.append({m: round(v, 5) for m, v in stats(vs, t, rf[i0 + 1:i1 + 1]).items()})
            out["seeds"][name][x] = l
        if name == "2000–2026":
            keep = list(range(0, len(days) - 1, 5)) + [len(days) - 1]
            out["d"] = [days[k].strftime("%Y-%m-%d") for k in keep]
            out["lines"] = {k: np.round(r[0][keep] / r[0][0], 4).tolist() for k, r in res.items()}
    out["cash"] = {k: [round(float(W[i][10]), 4) for i in me] for k, W in P.items() if k in ARCH or k.startswith("P/E")}
    out["m"] = [df.index[i].strftime("%Y-%m-%d") for i in me]
    out["index"] = [[None if sig[i][q] is None else round(sig[i][q], 4) for q in ("pe", "med", "pct", "growth", "w")] for i in me]
    out["dist"] = {a: float(np.abs(nets[a] - 1 / 11).sum(1).mean()) for a in ARCH}
    # firms
    F, close, adj, eps, i0, i1, me18, res, runs = pe.firm_test()
    days = close.index[i0:i1 + 1]
    r18 = 1.043 ** (pd.Series(days).diff().dt.days.to_numpy()[1:] / 365) - 1
    keep = list(range(0, len(days) - 1, 5)) + [len(days) - 1]
    runs = dict(runs)
    runs["S&P 500 (SPY)"] = (0.999 * spy.reindex(days).ffill().to_numpy() / spy.loc[days[0]], 0.0)
    out["firm"] = {"d": [days[k].strftime("%Y-%m-%d") for k in keep], "lines": {k: np.round(r[0][keep] / r[0][0], 4).tolist() for k, r in runs.items()},
                   "stats": {k: {m: round(v, 5) for m, v in stats(*r, r18).items()} for k, r in runs.items()},
                   "m": [close.index[i].strftime("%Y-%m-%d") for i in me18], "names": list(close.columns),
                   "w": [np.round(res[i][0], 4).tolist() for i in me18],
                   "pct": [[None if q is None else round(q, 3) for q in res[i][1]] for i in me18],
                   "eps": [[None if not np.isfinite(x) else round(float(x), 3) for x in eps.iloc[i - 1]] for i in me18],
                   "pe": [[None if not (np.isfinite(e) and e > 0) else round(float(p / e), 2) for p, e in zip(close.iloc[i - 1], eps.iloc[i - 1])] for i in me18]}
    m = close.index.to_period("M")
    hist = [i for i in range(len(m) - 1) if m[i] != m[i + 1] and close.index[i] >= pd.Timestamp("2009-06-30")]
    H = (close / eps.where(eps > 0)).iloc[[i - 1 for i in hist]]
    med = H.rolling(240, min_periods=60).median()
    out["firm"]["med"] = [[None if not np.isfinite(x) else round(float(x), 2) for x in med.iloc[hist.index(i)]] for i in me18]
    f = os.path.join(talk, "data-nn2000.js")
    open(f, "w", encoding="utf-8", newline="").write("window.NN2000 = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    pd.set_option("display.width", 200)
    for k, t in out["stats"].items():
        print(k, "\n", pd.DataFrame(t).T.round(3).to_string())
    print("firms\n", pd.DataFrame(out["firm"]["stats"]).T.round(3).to_string())
    for x in ARCH:
        l = pd.DataFrame(out["seeds"]["2000–2026"][x])
        print(x, "seeds: Sharpe", l["sharpe"].min(), l["sharpe"].max(), "end", l["end"].min(), l["end"].max(), "| distance from equal weights", round(out["dist"][x], 3),
              "mean cash", round(float(np.mean(out["cash"][x])), 3))
    print(os.path.getsize(f), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
