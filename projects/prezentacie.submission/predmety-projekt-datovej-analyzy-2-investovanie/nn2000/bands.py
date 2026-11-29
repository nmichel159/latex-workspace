"""Trained P/E limits: buy at or below the lower limit, sell (to IB01) at or above the upper one, hold in between.
Two signals: percentile of the P/E in its own last 20 years, and deviation from the 20-year median. EPS falling over a year: no new purchase.
Training: every pair of limits is scored on the training years by Sharpe or by growth after costs; a pair needs at least MIN_SW
changes (a pair with two trades in 70 years is luck), and the score of a pair is the mean of the pair and its neighbours in the map
(a plateau, not one lucky cell). A first version took the single best cell and failed.
Index (Shiller P/E, CRSP market): limits chosen on 1926-1999, test 2000-2026. 18 firms (SEC): limits chosen on 2016-2020, test 2021-2026.
python bands.py <talk folder> -> data-bands.js"""
import json
import os
import sys

import numpy as np
import pandas as pd

import pe
from nets import COST, load, month_ends, stats

GRID = {"percentil": (np.round(np.arange(0.05, 0.96, 0.05), 2), np.round(np.arange(0.10, 1.01, 0.05), 2)),
        "odchýlka": (np.round(np.arange(-0.5, 0.51, 0.05), 2), np.round(np.arange(-0.4, 1.01, 0.1), 2))}


MIN_SW = 10


def plateau(Z, N, least):
    """mean of a cell and its neighbours; cells with too few changes of position are not allowed"""
    P = np.full(Z.shape, np.nan)
    for i in range(Z.shape[0]):
        for j in range(Z.shape[1]):
            if np.isfinite(Z[i, j]) and N[i, j] >= least:
                w = Z[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2]
                P[i, j] = np.nanmean(w) if np.isfinite(w).sum() >= 4 else np.nan
    return P


def states(x, grow, lo, hi, start=1):
    """x: signal per decision; 1 = in stocks, 0 = in IB01"""
    out, s = np.empty(len(x), int), start
    for k, v in enumerate(x):
        if np.isfinite(v):
            if v >= hi:
                s = 0
            elif v <= lo and grow[k]:
                s = 1
        out[k] = s
    return out


def monthly(st, rm, rc):
    """st[k] holds from decision k to k+1; both legs of a switch cost 0.1 %; the first purchase costs once"""
    c = 2 * COST * np.abs(np.diff(np.r_[st[0], st]))
    c[0] = COST
    return np.where(st == 1, rm, rc) * (1 - c) - c


def sharpe(r, rf):
    e = r - rf
    return e.mean() / e.std(ddof=1) * np.sqrt(12)


def search(x, grow, rm, rc, rf, a, b, kind):
    """Sharpe, growth and number of changes of every pair; the state runs from 1926 on, also through the first test day"""
    los, his = GRID[kind]
    Z, G, N = (np.full((len(los), len(his)), np.nan) for _ in range(3))
    for i, lo in enumerate(los):
        for j, hi in enumerate(his):
            if hi > lo:
                st = states(x[:b], grow[:b], lo, hi)[a:b]
                r = monthly(st, rm[a:b], rc[a:b])
                Z[i, j], G[i, j], N[i, j] = sharpe(r, rf[a:b]), np.log1p(r).mean() * 12, np.abs(np.diff(st)).sum()
    return Z, G, N


def daily(df_ret, cash, idx, st, i0, i1):
    v, vs, cur, turn = 1 - COST, [], None, 0
    act = dict(zip(idx, st))
    cur = act[i0]
    vs.append(v)
    for i in range(i0 + 1, i1 + 1):
        v *= 1 + (df_ret[i] if cur else cash[i])
        if i in act and i < i1 and act[i] != cur:
            v *= 1 - 2 * COST
            turn += 2
            cur = act[i]
        vs.append(v)
    return np.array(vs), turn


def index_part(out):
    df, t = load(), pe.shiller()
    me = [i for i in month_ends(df, "1926-11-30")]
    m = df.index.to_period("M")
    E = t["E"]
    e = pd.Series({k: E.get(q, np.nan) for k in t.index for q in [k - 3 - ((k - 3).month % 3)]})           # last quarter end at least 3 months old
    p = t["P"].shift(1)                                                         # the month before
    r = (p / e).where(e > 0)
    med = r.rolling(240, min_periods=240).median()
    pct = r.rolling(240, min_periods=240).apply(lambda h: (h < h[-1]).mean(), raw=True)
    g = e > e.shift(12)
    s = pe.index_signal(t, m[me[600]])
    assert abs(s["pct"] - pct[m[me[600]]]) < 1e-9 and abs(s["med"] - med[m[me[600]]]) < 1e-9, "the same signal as pe.py"
    X = {"percentil": np.array([pct.get(m[i], np.nan) for i in me]), "odchýlka": np.array([(r / med - 1).get(m[i], np.nan) for i in me])}
    grow = np.array([bool(g.get(m[i], False)) for i in me])
    lm, lc, lf = (np.r_[0, np.cumsum(np.log1p(df[k].to_numpy()))] for k in ("Mkt", "CASH", "RF"))
    ends = me[1:] + [len(df) - 1]
    rm, rc, rf = (np.array([np.expm1(c[b + 1] - c[a + 1]) for a, b in zip(me, ends)]) for c in (lm, lc, lf))
    k0 = next(k for k, i in enumerate(me) if df.index[i] >= pd.Timestamp("1999-12-31"))
    i0, i1 = me[k0], len(df) - 1
    res = {"Kúp a drž (trh CRSP)": (np.ones(len(me) - k0, int), None)}
    out["index"] = {"m": [df.index[i].strftime("%Y-%m-%d") for i in me], "pe": [None if not np.isfinite(r.get(m[i], np.nan)) else round(float(r[m[i]]), 2) for i in me],
                    "med": [None if not np.isfinite(med.get(m[i], np.nan)) else round(float(med[m[i]]), 2) for i in me], "k0": k0, "maps": {}}
    bh = sharpe(monthly(np.ones(k0, int), rm[:k0], rc[:k0]), rf[:k0]), sharpe(monthly(np.ones(len(me) - k0, int), rm[k0:], rc[k0:]), rf[k0:])
    for kind in GRID:
        (Z, G, N), (T, TG, TN) = search(X[kind], grow, rm, rc, rf, 0, k0, kind), search(X[kind], grow, rm, rc, rf, k0, len(me), kind)
        for crit, M in (("Sharpe", Z), ("výnos", G)):
            P = plateau(M, N, MIN_SW)
            i, j = np.unravel_index(np.nanargmax(P), P.shape)
            lo, hi = GRID[kind][0][i], GRID[kind][1][j]
            res[f"Natrénované: {kind}, {crit}"] = (states(X[kind], grow, lo, hi)[k0:], (lo, hi))
            print("index", kind, crit, "chosen", lo, hi, "changes in training", N[i, j], "| train Sharpe", round(Z[i, j], 3), "growth", round(G[i, j], 4), "| test Sharpe", round(T[i, j], 3), "growth", round(TG[i, j], 4), "B&H", np.round(bh, 3))
            if crit == "Sharpe":
                best = [float(lo), float(hi)]
        ok = np.isfinite(Z) & np.isfinite(T)
        out["index"]["maps"][kind] = {"lo": GRID[kind][0].tolist(), "hi": GRID[kind][1].tolist(), "train": [[None if not np.isfinite(v) else round(float(v), 3) for v in q] for q in Z],
                                      "test": [[None if not np.isfinite(v) else round(float(v), 3) for v in q] for q in T], "best": best, "bh": [round(float(v), 3) for v in bh],
                                      "corr": round(float(np.corrcoef(Z[ok], T[ok])[0, 1]), 3), "beat_train": round(float((Z[ok] > bh[0]).mean()), 3), "beat_test": round(float((T[ok] > bh[1]).mean()), 3)}
    st = states(X["percentil"], grow, 0.2, 0.8)[k0:]
    res["20 / 80 (percentil)"] = (st, (0.2, 0.8))
    st = states(X["odchýlka"], grow, -0.2, 0.2)[k0:]
    res["±20 % od mediánu"] = (st, (-0.2, 0.2))
    mk, ca, f = df["Mkt"].to_numpy(), df["CASH"].to_numpy(), df["RF"].to_numpy()
    keep = list(range(0, i1 - i0, 5)) + [i1 - i0]
    out["index"]["d"] = [df.index[i0 + k].strftime("%Y-%m-%d") for k in keep]
    out["index"]["lines"], out["index"]["stats"], out["index"]["state"] = {}, {}, {}
    for k, (st, lim) in res.items():
        vs, turn = daily(mk, ca, me[k0:], st, i0, i1)
        out["index"]["lines"][k] = np.round(vs[keep] / vs[0], 4).tolist()
        out["index"]["stats"][k] = {**{a: round(b, 5) for a, b in stats(vs, turn, f[i0 + 1:]).items()}, "lim": lim and [float(q) for q in lim], "in": round(float(st.mean()), 3),
                                    "sw": int(np.abs(np.diff(st)).sum())}
        out["index"]["state"][k] = st.tolist()
    print(pd.DataFrame(out["index"]["stats"]).T.to_string())
    # later data must not change earlier states
    a = states(X["percentil"][:700], grow[:700], 0.2, 0.8)
    y = X["percentil"].copy()
    y[650:] = 0
    print("later signals do not matter:", np.array_equal(a[:650], states(y[:700], grow[:700], 0.2, 0.8)[:650]))


def firm_part(out):
    F, close, adj = pe.firms()
    eps = pe.firm_panel(F, close)
    m = close.index.to_period("M")
    ends = [i for i in range(len(m) - 1) if m[i] != m[i + 1]]
    hist = [i for i in ends if close.index[i] >= pd.Timestamp("2009-06-30")]
    me = [i for i in ends if close.index[i] >= pd.Timestamp("2015-12-31")]
    n = close.shape[1]
    c, e = close.to_numpy(), eps.to_numpy()
    pct, dev, grow, bad = (np.full((len(me), n), np.nan) for _ in range(4))
    for k, i in enumerate(me):
        t = [h - 1 for h in hist if h < i][-239:] + [i - 1]
        with np.errstate(invalid="ignore", divide="ignore"):
            P = np.where(e[t] > 0, c[t] / e[t], np.nan)
        for j in range(n):
            h = P[:, j][np.isfinite(P[:, j])]
            if e[i - 1, j] > 0 and len(h) >= 60:
                pct[k, j], dev[k, j] = (h < P[-1, j]).mean(), P[-1, j] / np.median(h) - 1
            grow[k, j] = float(e[i - 1, j] > e[max(i - 1 - 252, 0), j])
            bad[k, j] = float(e[i - 1, j] <= 0)
    ib = json.load(open(os.path.join(pe.RAW, "ib01.json")))
    ibs = pd.Series(ib)
    ibs.index = pd.to_datetime(ibs.index)
    rf = load()["RF"].reindex(close.index).ffill()
    cash = ibs.reindex(ibs.index.union(close.index)).ffill().reindex(close.index).pct_change(fill_method=None).fillna(rf - 0.0007 / 252).fillna(0).to_numpy()
    R = adj.pct_change().to_numpy()

    def run(X, lo, hi, a, b, start=None):
        """every firm has 1/18; a sold firm's share is in IB01; monthly back to 1/18 of the portfolio"""
        S = np.ones((b - a, n), int) if X is None else np.stack([states(X[:b, j], grow[:b, j] == 1, lo, hi)[a:b] for j in range(n)], 1)
        if X is not None:
            S[bad[a:b] == 1] = 0                                                # EPS zero or negative: P/E not usable, the firm is sold
        i0, i1 = me[a], (me[b] if b < len(me) else len(close) - 1)
        act = {me[a + k]: np.r_[S[k] / n, 1 - S[k].sum() / n] for k in range(b - a)}
        h = (1 - COST) * act[i0]
        vs, turn = [h.sum()], 0.0
        for i in range(i0 + 1, i1 + 1):
            h = h * (1 + np.r_[R[i], cash[i]])
            v = h.sum()
            if i in act and i < i1:
                tv = np.abs(act[i] - h / v).sum()
                v, turn = v * (1 - COST * tv), turn + tv
                h = v * act[i]
            vs.append(v)
        return np.array(vs), turn, S, i0, i1
    b0 = next(k for k, i in enumerate(me) if close.index[i] >= pd.Timestamp("2020-12-31"))
    f = rf.fillna(0).to_numpy()
    score = lambda q: stats(q[0], q[1], f[q[3] + 1:q[4] + 1])["sharpe"]
    res, out["firm"] = {}, {"maps": {}}
    bh = score(run(None, 0, 0, 0, b0)), score(run(None, 0, 0, b0, len(me)))
    coarse = {"percentil": ([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7], [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]), "odchýlka": ([-0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2], [0.1, 0.2, 0.3, 0.4, 0.6, 0.8, 1.0])}
    for kind, X in (("percentil", pct), ("odchýlka", dev)):
        los, his = coarse[kind]
        trn = [[run(X, lo, hi, 0, b0) if hi > lo else None for hi in his] for lo in los]
        tst = [[run(X, lo, hi, b0, len(me)) if hi > lo else None for hi in his] for lo in los]
        Z, T = (np.array([[score(q) if q else np.nan for q in row] for row in M]) for M in (trn, tst))
        G = np.array([[np.log(q[0][-1] / q[0][0]) if q else np.nan for q in row] for row in trn])
        N = np.array([[np.abs(np.diff(q[2], axis=0)).sum() if q else np.nan for q in row] for row in trn])
        for crit, M in (("Sharpe", Z), ("výnos", G)):
            P = plateau(M, N, n)                                                # on average at least one change per firm
            i, j = np.unravel_index(np.nanargmax(P), P.shape)
            res[f"Natrénované: {kind}, {crit}"] = (X, los[i], his[j])
            print("firms", kind, crit, "chosen", los[i], his[j], "changes", N[i, j], "train", round(Z[i, j], 3), "1/18", round(bh[0], 3), "| test", round(T[i, j], 3), "1/18", round(bh[1], 3))
            if crit == "Sharpe":
                best = [los[i], his[j]]
        ok = np.isfinite(Z)
        g = lambda M: [[None if not np.isfinite(v) else round(float(v), 3) for v in q] for q in M]
        out["firm"]["maps"][kind] = {"lo": los, "hi": his, "train": g(Z), "test": g(T), "best": best, "bh": [round(v, 3) for v in bh], "corr": round(float(np.corrcoef(Z[ok], T[ok])[0, 1]), 3),
                                     "beat_train": round(float((Z[ok] > bh[0]).mean()), 3), "beat_test": round(float((T[ok] > bh[1]).mean()), 3)}
    res["1/18 mesačne"] = (None, 0, 0)
    res["20 / 80 (percentil)"] = (pct, 0.2, 0.8)
    res["±20 % od mediánu"] = (dev, -0.2, 0.2)
    out["firm"]["lines"], out["firm"]["stats"], out["firm"]["state"] = {}, {}, {}
    for k, (X, lo, hi) in res.items():
        vs, turn, S, i0, i1 = run(X, lo, hi, b0, len(me))
        keep = list(range(0, i1 - i0, 5)) + [i1 - i0]
        out["firm"]["d"] = [close.index[i0 + q].strftime("%Y-%m-%d") for q in keep]
        out["firm"]["lines"][k] = np.round(vs[keep] / vs[0], 4).tolist()
        out["firm"]["stats"][k] = {**{a: round(b, 5) for a, b in stats(vs, turn, f[i0 + 1:i1 + 1]).items()}, "lim": None if X is None else [lo, hi], "in": round(float(S.mean()), 3), "sw": int(np.abs(np.diff(S, axis=0)).sum())}
        out["firm"]["state"][k] = S.T.tolist()
    out["firm"]["m"] = [close.index[i].strftime("%Y-%m-%d") for i in me[b0:]]
    out["firm"]["names"] = list(close.columns)
    out["firm"]["pct"] = [[None if not np.isfinite(v) else round(float(v), 3) for v in q] for q in pct[b0:].T]
    print(pd.DataFrame(out["firm"]["stats"]).T.to_string())


if __name__ == "__main__":
    out = {}
    index_part(out)
    firm_part(out)
    open(os.path.join(sys.argv[1], "data-bands.js"), "w", encoding="utf-8", newline="").write("window.BANDS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
