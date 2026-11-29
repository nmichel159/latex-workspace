"""P/E and EPS rules, fixed before their first run.
Index (Shiller, from 1871): P/E of the S&P composite against its own last 20 years, stocks against T-bills, test from 2000.
Firms (SEC filings, from 2009): P/E of each of the 18 stocks against its own history, test from 2016 (20 years do not exist yet).
python pe.py -> prints the results and the look-ahead checks"""
import json
import os

import numpy as np
import pandas as pd

from nets import COST, RAW, load, month_ends, simulate, stats

STALE = 200
FLOOR, NEUTRAL, CAP = 0.4, 0.7, 1.0                                             # limits of the share of stocks


def shiller(rates=False):
    t = pd.read_csv(os.path.join(RAW, "shiller.csv"), header=None, names=["date", "P", "D", "E", "L"], skiprows=8, dtype=str)
    t = t[t["date"].fillna("").str.match(r"^\d{4}\.\d+$")].copy()
    y, m = t["date"].str.split(".").str[0].astype(int), t["date"].str.split(".").str[1].map({"01": 1, "02": 2, "03": 3, "04": 4, "05": 5, "06": 6, "07": 7, "08": 8, "09": 9, "1": 10, "10": 10, "11": 11, "12": 12})
    t.index = pd.PeriodIndex([pd.Period(year=a, month=b, freq="M") for a, b in zip(y, m)])
    return t[["P", "E"] + (["L"] if rates else [])].apply(pd.to_numeric, errors="coerce")


def index_signal(t, month):
    """decision at the end of `month`: the price average of the month before; earnings of the last calendar quarter that ended
    at least three months earlier (the quarter-end value only: the months between are interpolated in the source)"""
    def known(m):
        q = m - 3
        while q.month % 3:
            q -= 1
        return t["E"].get(q, np.nan), t["E"].get(q - 12, np.nan)
    e, e1 = known(month)
    hist = [t["P"].get(month - 1 - k, np.nan) / known(month - k)[0] if known(month - k)[0] > 0 else np.nan for k in range(240)]
    pe, h = hist[0], np.array([x for x in hist if np.isfinite(x)])
    if not np.isfinite(e) or e <= 0 or not np.isfinite(pe):
        return {"pe": None, "med": float(np.median(h)), "pct": None, "growth": None, "w": NEUTRAL}     # P/E not usable: neutral share
    pct = float((h < pe).mean())
    w = CAP - (CAP - FLOOR) * pct
    g = e / e1 - 1
    if g < 0:
        w = min(w, NEUTRAL)                                                     # falling EPS: a low P/E alone does not raise the share
    return {"pe": float(pe), "med": float(np.median(h)), "pct": pct, "growth": float(g), "w": float(np.clip(w, FLOOR, CAP)), "n": len(h)}


def index_weights(df, me, t):
    sig = {i: index_signal(t, df.index[i].to_period("M")) for i in me}
    return {i: np.r_[np.full(10, s["w"] / 10), 1 - s["w"]] for i, s in sig.items()}, sig


def ttm_table(f):
    """list of (known from, TTM EPS in today's share units), using only filings and the splits after them"""
    rows = pd.DataFrame(f["facts"], columns=["start", "end", "filed", "form", "val", "accn", "tag"])
    rows["days"] = (pd.to_datetime(rows["end"]) - pd.to_datetime(rows["start"])).dt.days
    rows = rows.sort_values(["filed", "tag"], ascending=[True, False]).drop_duplicates(["start", "end", "accn"])
    fac = lambda filed: float(np.prod([r for d, r in f["splits"] if d > filed] or [1.0]))
    out, annual = [], None
    for accn, g in rows.groupby("accn", sort=False):
        filed, form = g["filed"].iloc[0], g["form"].iloc[0]
        k = fac(filed)
        last = g["end"].max()
        if form.startswith("10-K"):
            a = g[(g["days"] > 340) & (g["days"] < 380)].sort_values("end")
            if len(a) and (annual is None or a["end"].iloc[-1] >= annual[0]):
                annual = (a["end"].iloc[-1], a["val"].iloc[-1] / k)
                out.append((filed, annual[0], annual[1]))
        elif annual:
            cur = g[(g["end"] == last) & (g["start"] > annual[0])].sort_values("days")
            if not len(cur):
                continue
            c = cur.iloc[-1]                                                    # longest period of the running fiscal year
            end1 = pd.to_datetime(c["end"]) - pd.DateOffset(years=1)
            e = pd.to_datetime(g["end"])
            prev = g[((e - end1).abs().dt.days <= 10) & ((g["days"] - c["days"]).abs() <= 10)]
            if len(prev) and 0 <= (pd.to_datetime(c["start"]) - pd.to_datetime(annual[0])).days <= 10:
                out.append((filed, last, annual[1] + (c["val"] - prev["val"].iloc[0]) / k))
    t = pd.DataFrame(out, columns=["filed", "end", "eps"]).sort_values("filed", kind="stable")
    return t[t["end"] >= t["end"].cummax()].reset_index(drop=True)              # an amended old report does not replace a newer one


def firms(path=os.path.join(RAW, "firms.json")):
    F = json.load(open(path))
    close = pd.DataFrame({k: pd.Series(v["close"], index=pd.to_datetime(v["d"])) for k, v in F.items()}).ffill()
    adj = pd.DataFrame({k: pd.Series(v["adj"], index=pd.to_datetime(v["d"])) for k, v in F.items()}).ffill()
    return F, close, adj


def firm_panel(F, close):
    """EPS known on the close of a day: reports filed strictly before that day"""
    eps = {}
    for k, f in F.items():
        t = ttm_table(f)
        s = pd.Series(t["eps"].to_numpy(), index=pd.to_datetime(t["filed"])).groupby(level=0).last()
        eps[k] = s.reindex(s.index.union(close.index)).ffill().shift(1).reindex(close.index)
        seen = pd.Series(s.index, index=s.index).reindex(s.index.union(close.index)).ffill().shift(1).reindex(close.index)
        eps[k] = eps[k].where((close.index - seen).dt.days <= STALE)            # an old report is not a current EPS
    return pd.DataFrame(eps)


def firm_weights(close, eps, i, months, lo=0.02, hi=0.10):
    """decision with data of the day before; history: month ends of the last 20 years known so far, at least five years"""
    t = i - 1
    k = [m - 1 for m in months if m < i][-239:] + [t]
    p, e = close.to_numpy()[k], eps.to_numpy()[k]
    with np.errstate(invalid="ignore", divide="ignore"):
        pe = np.where(e > 0, p / e, np.nan)
    score, pcts = np.ones(close.shape[1]), []
    e1 = eps.to_numpy()[max(t - 252, 0)]
    for j in range(close.shape[1]):
        h = pe[:, j][np.isfinite(pe[:, j])]
        if not e[-1, j] > 0:
            score[j] = 0.5 if e[-1, j] <= 0 else 1.0                            # EPS zero or negative: P/E not usable, smallest score; EPS unknown: neutral
            pcts.append(None)
        elif len(h) < 60:
            pcts.append(None)                                                   # history shorter than five years: neutral
        else:
            q = float((h < pe[-1, j]).mean())
            pcts.append(q)
            score[j] = 1.5 - q
            if not e[-1, j] > e1[j]:
                score[j] = min(score[j], 1.0)                                   # EPS not growing: no overweight
    w = score / score.sum()
    for _ in range(50):                                                         # limits 2 % and 10 %
        w = np.clip(w, lo, hi)
        free = (w > lo) & (w < hi)
        if abs(w.sum() - 1) < 1e-12:
            break
        w[free] += (1 - w.sum()) * w[free] / w[free].sum()
    return w, pcts


def firm_run(adj, W, i0, i1, cost=COST):
    R = adj.pct_change().to_numpy()
    h = (1 - cost) * W[i0]
    vs, turn = [h.sum()], 0.0
    for i in range(i0 + 1, i1 + 1):
        h = h * (1 + R[i])
        v = h.sum()
        if i in W and i < i1:
            tv = np.abs(W[i] - h / v).sum()
            v, turn = v * (1 - cost * tv), turn + tv
            h = v * W[i]
        vs.append(v)
    return np.array(vs), turn


def firm_test(start="2015-12-31"):
    F, close, adj = firms()
    eps = firm_panel(F, close)
    m = close.index.to_period("M")
    ends = [i for i in range(len(m) - 1) if m[i] != m[i + 1]]
    hist = [i for i in ends if close.index[i] >= pd.Timestamp("2009-06-30")]
    i0, i1 = close.index.get_loc(pd.Timestamp(start)), len(close) - 1
    me = [i for i in ends if i >= i0]
    res = {i: firm_weights(close, eps, i, hist) for i in me}
    W = {i: r[0] for i, r in res.items()}
    eq = np.full(close.shape[1], 1 / close.shape[1])
    runs = {"P/E a EPS": firm_run(adj, W, i0, i1), "1/18 mesačne": firm_run(adj, {i: eq for i in me}, i0, i1), "Kúp a drž": firm_run(adj, {i0: eq}, i0, i1)}
    return F, close, adj, eps, i0, i1, me, res, runs


if __name__ == "__main__":
    t = shiller()
    print("Shiller", t["P"].dropna().index[[0, -1]].tolist(), "E to", t["E"].dropna().index[-1])
    df = load()
    me = month_ends(df)
    W, sig = index_weights(df, me, t)
    s = pd.DataFrame(sig).T
    print(s.iloc[[0, 12, 60, 105, 110, 114, 240, -1]].to_string(), "\nlength of the history at the first decision:", sig[me[0]]["n"], "months")
    t2 = t.copy()
    m = df.index[me[100]].to_period("M")
    t2.loc[t2.index > m - 1, "P"] *= 3
    t2.loc[t2.index > m - 3, "E"] *= 5
    print("index: later data do not matter:", index_signal(t2, m) == index_signal(t, m))
    t2 = t.copy()
    t2.loc[m - 1, "P"] *= 3
    print("index: last known price matters:", index_signal(t2, m) != index_signal(t, m))
    F, close, adj, eps, i0, i1, me18, res, runs = firm_test()
    for k in ("AAPL", "JPM", "INTC", "DIS", "GOOGL", "AMZN", "XOM"):
        print(k, "EPS known at 2015-12-31, 2021-12-31, 2024-12-31:", [round(eps[k].loc[d], 2) for d in ("2015-12-31", "2021-12-31", "2024-12-31")], "P/E now", round(close[k].iloc[-1] / eps[k].iloc[-1], 1))
    print("EPS missing at the start:", [k for k in close if not np.isfinite(eps[k].iloc[i0 - 1])], "| reports older than 400 days at any decision:")
    for k in close:
        tt = pd.to_datetime(ttm_table(F[k])["filed"])
        gap = tt.diff().dt.days.max()
        print(" ", k, len(tt), "reports, first", tt.iloc[0].date(), "largest gap", gap, "negative EPS months", int((eps[k].iloc[me18] <= 0).sum()), "unknown", int(eps[k].iloc[me18].isna().sum()))
    i = me18[60]
    c2, e2 = close.copy(), eps.copy()
    c2.iloc[i:] *= 2
    e2.iloc[i:] *= -1
    hist = [j for j in range(len(close) - 1) if close.index[j].month != close.index[j + 1].month and close.index[j] >= pd.Timestamp("2009-06-30")]
    print("firms: later data do not matter:", np.array_equal(firm_weights(c2, e2, i, hist)[0], firm_weights(close, eps, i, hist)[0]))
    f = F["AAPL"]
    day = close.index[i]
    print("firms: EPS on", day.date(), "comes from a report filed", max(x for x in ttm_table(f)["filed"] if pd.Timestamp(x) < day))
    print("limits:", min(r[0].min() for r in res.values()), max(r[0].max() for r in res.values()), "sum", {round(r[0].sum(), 9) for r in res.values()})
