"""Inverted yield curve (10 years - 3 months) and stocks. python curve.py <talk folder> -> data-curve.js
Monthly averages of rates (Shiller / FRED), recessions (NBER through FRED USREC), market and T-bills (CRSP, K. French)."""
import json
import os
import sys

import numpy as np
import pandas as pd

from articles import curve
from nets import COST, RAW, load, month_ends, simulate, stats


def main(talk):
    c = curve()
    s = (c["long"] - c["bill"])
    rec = pd.read_csv(os.path.join(RAW, "fred_USREC.csv"), index_col=0, parse_dates=True).iloc[:, 0]
    rec.index = rec.index.to_period("M")
    df = load()
    m = df.index.to_period("M")
    mk = (1 + df["Mkt"]).cumprod()
    last = mk.groupby(m).last()
    S = s.loc["1953-04":]                                                       # FRED rates on both ends from here on
    # episodes: first month with a negative average after at least 12 months without one
    neg = S < 0
    starts = [k for k in S.index if neg[k] and not neg.reindex(pd.period_range(k - 12, k - 1, freq="M")).fillna(False).astype(bool).any()]
    ep = []
    for k in starts:
        day0 = df.index[m == k][-1]                                             # the average is known at the end of the month
        fut = lambda n: float(last[k + n] / last[k] - 1) if (k + n) in last.index and k + n <= pd.Period("2026-09") else None
        path = mk.loc[day0:day0 + pd.DateOffset(months=24)]
        before = mk.loc[:day0].max()
        dd = float((path / np.maximum.accumulate(path.to_numpy()) - 1).min())
        r = [q for q in rec.index if q > k - 1 and rec[q] == 1 and rec.get(q - 1, 0) == 0 and q <= k + 36]
        inrec = bool(rec.get(k, 0) == 1)
        ep.append({"m": str(k), "months": int(neg.loc[k:k + 35].sum()), "rec": None if not r else int((r[0] - k).n), "inrec": inrec,
                   "r6": fut(6), "r12": fut(12), "r24": fut(24), "dd24": dd, "full": (k + 24) <= pd.Period("2026-09"), "up": float(path.max() / path.iloc[0] - 1),
                   "peak": int((path.idxmax().to_period("M") - k).n)})
    # base rates on all months of the same years
    base = {}
    months = [k for k in S.index if (k + 24) in last.index and k + 24 <= pd.Period("2026-09")]
    D = mk.to_numpy()
    pos = {k: np.flatnonzero(m == k)[-1] for k in months}
    dd = {}
    for k in months:
        a, b = pos[k], np.searchsorted(df.index, df.index[pos[k]] + pd.DateOffset(months=24), side="right")
        p = D[a:b]
        dd[k] = float((p / np.maximum.accumulate(p) - 1).min())
    R = {n: {k: float(last[k + n] / last[k] - 1) for k in months} for n in (6, 12, 24)}
    for name, sel in (("inverzná krivka", [k for k in months if neg[k]]), ("normálna krivka", [k for k in months if not neg[k]]), ("všetky mesiace", months)):
        base[name] = {"n": len(sel), **{f"r{n}": float(np.median([R[n][k] for k in sel])) for n in (6, 12, 24)},
                      "loss12": float(np.mean([R[12][k] < 0 for k in sel])), "dd20": float(np.mean([dd[k] <= -0.2 for k in sel]))}
    # rules fixed before they were run: decision at a month end from the average of the month before
    me = month_ends(df, "1953-12-31")
    full, out_ = np.r_[np.full(10, 0.1), 0.0], np.r_[np.zeros(10), 1.0]
    sig = {i: s.get(m[i] - 1, np.nan) for i in me}
    W = {"Kúp a drž 1/10": {me[0]: full}, "1/10 mesačne": {i: full for i in me}, "Pri inverzii do IB01": {i: (out_ if sig[i] < 0 else full) for i in me}}
    inv, w = {}, {}
    hist = list(me)
    for n, i in enumerate(hist):
        w[i] = out_ if any(sig[j] < 0 for j in hist[max(0, n - 17):n + 1]) else full
    W["Do IB01 na 18 mesiacov"] = w
    w, seen = {}, False
    for i in hist:                                                              # the curve was inverted in the last 18 months and is positive again
        n = hist.index(i)
        w[i] = out_ if (sig[i] >= 0 and any(sig[j] < 0 for j in hist[max(0, n - 17):n])) else full
    W["Až po skončení inverzie"] = w
    rf = df["RF"].to_numpy()
    res = {}
    for per, a in (("1954–2026", "1953-12-31"), ("2000–2026", "1999-12-31")):
        i0 = df.index.get_loc(pd.Timestamp(a))
        res[per] = {k: simulate(df, {**{i: v for i, v in x.items() if i >= i0}, i0: x.get(i0, full)}, i0, len(df) - 1) for k, x in W.items()}
    days = df.index[me[0]:]
    keep = list(range(0, len(days) - 1, 10)) + [len(days) - 1]
    d5 = pd.read_csv(os.path.join(RAW, "fred_T10Y2Y.csv"), index_col=0, parse_dates=True).iloc[:, 0]
    d5 = pd.to_numeric(d5, errors="coerce")
    two = d5.groupby(d5.index.to_period("M")).mean()
    out = {"m": [str(k) for k in S.index], "s": S.round(3).tolist(), "two": [None if not np.isfinite(two.get(k, np.nan)) else round(float(two[k]), 3) for k in S.index],
           "rec": [int(rec.get(k, 0)) for k in S.index], "ep": ep, "base": base, "d": [days[k].strftime("%Y-%m-%d") for k in keep],
           "lines": {k: np.round(r[0][keep] / r[0][0], 4).tolist() for k, r in res["1954–2026"].items()},
           "stats": {p: {k: {a: round(b, 5) for a, b in stats(*r, rf[len(df) - len(r[0]) + 1:]).items()} for k, r in x.items()} for p, x in res.items()}}
    dd_ = mk.loc["1953-04":]
    dm = (dd_ / np.maximum.accumulate(mk.to_numpy())[-len(dd_):] - 1).groupby(m[-len(dd_):]).last()
    out["dd"] = [round(float(dm.get(k, np.nan)), 4) if k in dm.index else None for k in S.index]
    open(os.path.join(talk, "data-curve.js"), "w", encoding="utf-8", newline="").write("window.CURVE = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(pd.DataFrame(ep).round(3).to_string())
    print(pd.DataFrame(base).T.round(3).to_string())
    for p in res:
        print(p, "\n", pd.DataFrame(out["stats"][p]).T.round(3).to_string())
    i = me[600]
    print("check: the decision at", df.index[i].date(), "uses the average of", m[i] - 1)


if __name__ == "__main__":
    main(sys.argv[1])
