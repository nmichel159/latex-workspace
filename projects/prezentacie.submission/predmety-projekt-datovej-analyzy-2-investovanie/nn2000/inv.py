"""Does the inverted yield curve predict a fall of stocks? Models trained on the past only, retrained every January, 1934-2026, monthly.
Question 1: probability of a fall: the market loses at least 20 % from its value today within the next 12 months; and of a recession.
Question 2: what to do with it: rules trained on 1934-1999 (growth after costs, plateau), shown on 2000-2026.
Every input is known at the decision (rates and spreads: average of the month before). python inv.py <talk folder> | check"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from articles import curve
from nets import RAW, load

COST = 0.001
SETS = {"len krivka": ["spread", "min12", "chg12"], "krivka + úvery": ["spread", "min12", "chg12", "credit", "dcredit"],
        "krivka + úvery + trh": ["spread", "min12", "chg12", "credit", "dcredit", "ma10", "mom12", "vol"], "len trh": ["ma10", "mom12", "vol"]}


def fred(n):
    s = pd.read_csv(os.path.join(RAW, f"fred_{n}.csv"), index_col=0, parse_dates=True).iloc[:, 0]
    return s.set_axis(s.index.to_period("M"))


def panel(df=None, c=None):
    df = load() if df is None else df
    c = curve() if c is None else c
    m = df.index.to_period("M")
    mon = lambda s: np.expm1(np.log1p(s).groupby(m).sum())
    P = pd.DataFrame({"mkt": mon(df["Mkt"]), "cash": mon(df["CASH"]), "rf": mon(df["RF"])}).loc["1934-01":]
    lvl = (1 + df["Mkt"]).cumprod()
    last = lvl.groupby(m).last()
    s = (c["long"] - c["bill"])
    cr = (fred("BAA") - fred("AAA"))
    X = pd.DataFrame(index=P.index)                                             # row t: decision at the end of month t; rates of month t-1
    X["spread"] = s.shift(1).reindex(P.index)
    X["min12"] = s.rolling(12).min().shift(1).reindex(P.index)
    X["chg12"] = (s - s.shift(12)).shift(1).reindex(P.index)
    X["credit"], X["dcredit"] = cr.shift(1).reindex(P.index), (cr - cr.shift(6)).shift(1).reindex(P.index)
    X["ma10"] = (last / last.rolling(10).mean() - 1).reindex(P.index)
    X["mom12"] = (last / last.shift(12) - 1).reindex(P.index)
    X["vol"] = (df["Mkt"].groupby(m).std() * 252 ** 0.5).rolling(3).mean().reindex(P.index)
    inv = (s < 0).shift(1).reindex(P.index).fillna(False).astype(bool)
    P["inv18"] = inv.rolling(18, min_periods=1).max().astype(bool)
    P["inv"] = inv
    # labels: the lowest daily value of the next 12 months against today; the recession (NBER) in the next 12 months
    v, pos = lvl.to_numpy(), {k: np.flatnonzero(m == k)[-1] for k in P.index}
    P["fall"] = [float(v[pos[k] + 1:pos[k] + 253].min() / v[pos[k]] - 1 <= -0.2) if pos[k] + 252 < len(v) else np.nan for k in P.index]
    rec = fred("USREC")
    P["rec"] = [float(rec.loc[k + 1:k + 12].max()) if k + 12 <= rec.index[-1] else np.nan for k in P.index]
    P["inrec"] = rec.reindex(P.index)
    return P, X.dropna()


def walk(P, X, cols, y, kind, first=1965):
    """every January: training on months whose label was already complete, prediction of the twelve months of the year"""
    out = pd.Series(np.nan, index=X.index)
    for a in range(first, X.index[-1].year + 1):
        t0 = pd.Period(f"{a}-01")
        tr = X.index[(X.index <= t0 - 13) & P.loc[X.index, y].notna()]
        te = X.index[X.index.year == a]
        if kind == "logit":
            mdl = make_pipeline(StandardScaler(), LogisticRegression(C=0.1))
            p = mdl.fit(X.loc[tr, cols], P.loc[tr, y]).predict_proba(X.loc[te, cols])[:, 1]
        else:
            p = np.mean([make_pipeline(StandardScaler(), MLPClassifier((8,), alpha=1.0, max_iter=200, solver="lbfgs", random_state=s)).fit(X.loc[tr, cols], P.loc[tr, y]).predict_proba(X.loc[te, cols])[:, 1] for s in range(3)], 0)
        out[te] = p
    return out


def job(a):
    P, X, cols, y, kind = a
    return walk(P, X, cols, y, kind)


def run(pos, P):
    """pos[t] decided at the end of month t, holds in month t+1; both legs of a switch cost 0.1 %"""
    p = np.r_[1.0, pos[:-1]]
    c = 2 * COST * np.abs(np.diff(np.r_[p[0], p]))
    return (1 + p * P["mkt"].to_numpy() + (1 - p) * P["cash"].to_numpy()) * (1 - c) - 1


def stats(r, rf, pos):
    v = np.cumprod(np.r_[1, 1 + r])
    e = r - rf
    return {"end": float(v[-1]), "cagr": float(v[-1] ** (12 / len(r)) - 1), "vol": float(r.std(ddof=1) * 12 ** 0.5), "mdd": float((v / np.maximum.accumulate(v) - 1).min()),
            "sharpe": float(e.mean() / e.std(ddof=1) * 12 ** 0.5), "in": float(np.mean(pos)), "sw": int((np.abs(np.diff(pos)) > 0.01).sum())}


def rules(P, X):
    """candidates with their parameters; the parameters are chosen on 1935-1999"""
    s = X["spread"].reindex(P.index)
    ma = X["ma10"].reindex(P.index).fillna(0)
    fam = {}
    fam["Inverzia → IB01 na K mesiacov"] = {(th, k): 1 - (s < th).rolling(k, min_periods=1).max() for th in (-0.5, -0.25, 0, 0.25, 0.5) for k in (1, 3, 6, 12, 18, 24)}
    fam["Trend: pod K-mes. priemerom → IB01"] = {(0, k): (P["lvl"] >= P["lvl"].rolling(k, min_periods=1).mean()).astype(float) for k in (6, 8, 10, 12, 15, 18)}
    fam["Inverzia do K mesiacov A trh pod priemerom"] = {(th, k): 1 - ((s < th).rolling(k, min_periods=1).max().astype(bool) & (ma < 0)).astype(float) for th in (-0.5, -0.25, 0, 0.25, 0.5) for k in (6, 12, 18, 24, 30, 36)}
    return fam


def choose(R):
    """plateau: mean growth of a parameter pair and its neighbours"""
    th, ks = sorted({a for a, _ in R}), sorted({b for _, b in R})
    best = {}
    for a, b in R:
        i, j = th.index(a), ks.index(b)
        nb = [R[(th[x], ks[y])] for x in range(max(i - 1, 0), min(i + 2, len(th))) for y in range(max(j - 1, 0), min(j + 2, len(ks))) if (th[x], ks[y]) in R]
        best[(a, b)] = float(np.mean(nb))
    return max(best, key=lambda q: best[q])


def main(talk):
    P, X = panel()
    P["lvl"] = (1 + P["mkt"]).cumprod()
    out = {"m": [str(k) for k in X.index], "spread": X["spread"].round(3).tolist(), "rec": [int(v) for v in P.loc[X.index, "inrec"].fillna(0)],
           "dd": (P["lvl"] / P["lvl"].cummax() - 1).reindex(X.index).round(4).tolist()}
    tab, pred = [], {}
    keys = [(y, n, kind) for y in ("fall", "rec") for n in SETS for kind in ("logit", "MLP")]
    Z = X.copy()
    for q in range(30):                                                         # chance: random inputs with the memory of a spread (AR 0.95)
        e = np.random.default_rng(q).normal(size=len(X))
        Z[f"noise{q}"] = pd.Series(e, index=X.index).ewm(alpha=0.05).mean()
    jobs = [(P, X, SETS[n], y, k) for y, n, k in keys] + [(P, Z, [f"noise{q}"], y, "logit") for y in ("fall", "rec") for q in range(30)]
    with ProcessPoolExecutor(24) as ex:
        res = list(ex.map(job, jobs))
    yn = {"fall": "pád akcií ≥ 20 % do 12 mesiacov", "rec": "recesia do 12 mesiacov"}

    def auc(p, y, a, b):
        ok = p.notna() & P.loc[X.index, y].notna() & ((P.loc[X.index, "inrec"] == 0) if y == "rec" else True) & (X.index.year >= a) & (X.index.year <= b)
        return float(roc_auc_score(P.loc[X.index[ok], y], p[ok])), int(P.loc[X.index[ok], y].sum())
    for (y, n, kind), p in zip(keys, res):
        pred[(y, n, kind)] = p
        tab.append({"y": yn[y], "x": n, "k": kind, **{f"{a}–{b}": round(auc(p, y, a, b)[0], 3) for a, b in ((1965, 1999), (2000, 2026))}})
    out["chance"] = {}
    for i, y in enumerate(("fall", "rec")):
        for a, b in ((1965, 1999), (2000, 2026)):
            q = sorted(auc(p, y, a, b)[0] for p in res[len(keys) + 30 * i:len(keys) + 30 * (i + 1)])
            out["chance"][f"{yn[y]}|{a}–{b}"] = [round(q[1], 2), round(q[14], 2), round(q[28], 2)]
    print("chance (5 %, median, 95 %)", out["chance"])
    out["auc"] = tab
    print(pd.DataFrame(tab).to_string())
    # base rates of a fall by the state of the curve
    q = P.loc[X.index]
    q = q[q["fall"].notna() & (q.index >= pd.Period("1953-04"))]
    out["rate"] = {}
    for n, sel in (("normálna krivka", ~q["inv18"]), ("inverzia práve teraz", q["inv"]), ("do 18 mes. po inverzii (už nie je)", q["inv18"] & ~q["inv"])):
        out["rate"][n] = {"n": int(sel.sum()), "fall": round(float(q.loc[sel, "fall"].mean()), 3), "rec": round(float(q.loc[sel, "rec"].mean()), 3), "r12": round(float(np.expm1(np.log1p(P["mkt"]).rolling(12).sum().shift(-12).reindex(q.index)[sel]).median()), 3)}
    print(pd.DataFrame(out["rate"]).T.to_string())
    best_fall = {k: pred[("fall", k, "logit")].round(3) for k in ("len krivka", "krivka + úvery + trh")}
    out["p"] = {k: [None if not np.isfinite(v) else float(v) for v in s] for k, s in best_fall.items()}
    out["fall"] = [None if not np.isfinite(v) else int(v) for v in P.loc[X.index, "fall"]]
    # rules
    base = P.loc["1953-05":]                                                    # both rates from FRED
    fam = rules(P, X)
    tr, te = base.index.year <= 1999, base.index.year >= 2000
    R = {"Kúp a drž": np.ones(len(base))}
    out["maps"], out["chosen"] = {}, {}
    for name, cand in fam.items():
        g = {k: np.log1p(run(v.reindex(base.index).fillna(1).to_numpy(), base)) for k, v in cand.items()}
        gtr = {k: float(v[tr].mean() * 12) for k, v in g.items()}
        k = choose(gtr)
        R[name.replace("K", str(k[1]), 1) if "K-mes" in name or "K mes" in name else name] = cand[k].reindex(base.index).fillna(1).to_numpy()
        out["chosen"][name] = list(k)
        hb = float(np.log1p(base["mkt"][tr]).mean() * 12), float(np.log1p(base["mkt"][te]).mean() * 12)
        th, ks = sorted({a for a, _ in cand}), sorted({b for _, b in cand})
        out["maps"][name] = {"th": th, "k": ks, "best": list(k), "train": [[round(gtr[(a, b)] - hb[0], 4) for b in ks] for a in th], "test": [[round(float(g[(a, b)][te].mean() * 12) - hb[1], 4) for b in ks] for a in th]}
        print(name, "chosen", k, "training growth over B&H", round(gtr[k] - hb[0], 4), "test", round(float(g[k][te].mean() * 12) - hb[1], 4))
    # trained probability of a fall -> threshold chosen on the predictions of 1965-1999
    for n, label in (("krivka + úvery + trh", "Logit: krivka + úvery + trh"), ("len krivka", "Logit: len krivka")):
        p = pred[("fall", n, "logit")].reindex(base.index)
        qs = {(0, q): (1 - (p > q).astype(float)).to_numpy() for q in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5)}
        mask = (base.index.year >= 1965) & tr
        k = choose({a: float(np.log1p(run(v, base))[mask].mean() * 12) for a, v in qs.items()})
        R[f"{label} (> {int(k[1] * 100)} %)"] = qs[k]
        print(label, "threshold", k[1])
    out["periods"] = {}
    for per, a, b in (("1954–1999 (učenie)", 1954, 1999), ("2000–2026 (test)", 2000, 2026), ("2000–2009", 2000, 2009), ("2010–2026", 2010, 2026)):
        s = (base.index.year >= a) & (base.index.year <= b)
        T, L = {}, {}
        for n, v in R.items():
            r = run(v, base)[s]
            T[n] = {k: round(x, 4) for k, x in stats(r, base["rf"].to_numpy()[s], np.r_[1, v[:-1]][s]).items()}
            L[n] = np.round(np.cumprod(np.r_[1, 1 + r]), 4).tolist()
        mm = base.index[s]
        out["periods"][per] = {"m": [str(mm[0] - 1)] + [str(k) for k in mm], "stats": T, "lines": L}
        print(per, "\n", pd.DataFrame(T).T.to_string())
    ev = []
    inv = P["inv"].loc["1953-05":]
    for k in inv.index:
        if inv[k] and not inv.loc[k - 12:k - 1].any():
            nxt = P.loc[k:k + 24]
            v = nxt["lvl"] / P["lvl"][k] - 1
            rc = [q for q in nxt.index if P["inrec"].get(q, 0) == 1 and P["inrec"].get(q - 1, 0) == 0]
            ev.append({"m": str(k - 1), "rec": int((rc[0] - k).n) + 1 if rc else None, "r12": None if k + 12 > P.index[-1] else round(float(P["lvl"][k + 12] / P["lvl"][k] - 1), 3),
                       "r24": None if k + 24 > P.index[-1] else round(float(P["lvl"][k + 24] / P["lvl"][k] - 1), 3), "low": round(float(v.min()), 3), "high": round(float(v.max()), 3)})
    out["ev"] = ev
    print(pd.DataFrame(ev).to_string())
    open(os.path.join(talk, "data-inv.js"), "w", encoding="utf-8", newline="").write("window.INV = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("NaN", "null") + ";\n")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        df, c = load(), curve()
        P, X = panel(df, c)
        k = pd.Period("2007-08")
        d2 = df.copy()
        d2.loc[d2.index.to_period("M") > k, "Mkt"] *= -3
        c2 = c.copy()
        c2.loc[c2.index >= k] += 5
        X2 = panel(d2, c2)[1]
        print("later data do not matter:", np.allclose(X.loc[k], X2.loc[k]))
        c2 = c.copy()
        c2.loc[k - 1] *= 2
        print("the last known month does:", not np.allclose(X.loc[k], panel(df, c2)[1].loc[k]))
        r = run(np.zeros(len(P)), P)
        print("out of the market from the second month:", np.isclose(np.prod(1 + r[1:]), np.prod(1 + P["cash"].iloc[1:]) * (1 - 2 * COST)))
        # planted signal: a series that knows the label must reach AUC near 1, noise near 0.5
        X["cheat"], X["noise"] = P.loc[X.index, "fall"].fillna(0) + np.random.default_rng(0).normal(0, 0.1, len(X)), np.random.default_rng(1).normal(size=len(X))
        for n in ("cheat", "noise"):
            p = walk(P, X, [n], "fall", "logit")
            ok = p.notna() & P.loc[X.index, "fall"].notna()
            print("AUC of", n, round(roc_auc_score(P.loc[X.index[ok], "fall"], p[ok]), 3))
    else:
        main(sys.argv[1])
