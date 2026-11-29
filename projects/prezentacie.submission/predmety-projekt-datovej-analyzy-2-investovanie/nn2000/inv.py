"""Inverted yield curve 1953-2026, monthly. Question 1: does it predict a recession, a fall, stocks worse than cash? Question 2: can a trained
rule earn with it? Every model and every parameter is trained again each January on the past only; what is shown is never in the training.
Rates are the averages of the month before the decision. python inv.py <talk folder> | check"""
import json
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from articles import curve
from nets import RAW, load

IB01 = 0.043                                                                    # money outside stocks earns a fixed rate a year (assumption)
COST, FIRST, START = 0.001, 1970, "1953-04"                                     # before 1953 there is no monthly 10-year rate and the Fed held rates fixed
SETS = {"len krivka": ["spread"], "krivka + jej pohyb": ["spread", "min12", "chg12"],
        "krivka + úvery + trh": ["spread", "min12", "chg12", "credit", "ma10"], "len trh": ["ma10", "mom12", "vol"]}
LABEL = {"rec": (25, "Recesia do 12 m."), "fall": (25, "Pád ≥ 20 % do 24 m."), "bad": (13, "Akcie horšie než IB01 za 12 m.")}   # months until the label is known
                                                                                # (a recession is announced with a delay, hence 12 + 12)


def fred(n):
    s = pd.read_csv(os.path.join(RAW, f"fred_{n}.csv"), index_col=0, parse_dates=True).iloc[:, 0]
    return s.set_axis(s.index.to_period("M"))


def spread(c):
    """10 years minus 3 months; the T-bill is quoted as a discount and is turned into a yield first (bond equivalent), as the New York Fed does"""
    d = c["bill"] / 100
    return c["long"] - 100 * 365 * d / (360 - 91 * d)


def panel(df=None, c=None, lag=1):
    df = load() if df is None else df
    c = curve() if c is None else c
    m = df.index.to_period("M")
    mon = lambda s: np.expm1(np.log1p(s).groupby(m).sum())
    P = pd.DataFrame({"mkt": mon(df["Mkt"])}).loc[START:]
    P["cash"] = P["rf"] = (1 + IB01) ** (P.index.days_in_month / 365) - 1
    lvl = (1 + df["Mkt"]).cumprod()
    last = lvl.groupby(m).last()
    s = spread(c).loc[START:]
    cr = fred("BAA") - fred("AAA")
    X = pd.DataFrame(index=P.index)                                             # row t: decision at the end of month t; rates of month t-1
    X["spread"] = s.shift(lag).reindex(P.index)
    X["min12"] = s.rolling(12, min_periods=1).min().shift(lag).reindex(P.index)
    X["chg12"] = (s - s.shift(12)).shift(lag).reindex(P.index)
    X["credit"] = cr.shift(lag).reindex(P.index)
    X["ma10"] = (last / last.rolling(10).mean() - 1).reindex(P.index)
    X["mom12"] = (last / last.shift(12) - 1).reindex(P.index)
    X["vol"] = (df["Mkt"].groupby(m).std() * 252 ** 0.5).rolling(3).mean().reindex(P.index)
    P["lvl"] = (1 + P["mkt"]).cumprod()
    inv = (s < 0).shift(lag).reindex(P.index).fillna(False).astype(bool)
    P["inv18"], P["inv"] = inv.rolling(18, min_periods=1).max().astype(bool), inv
    v, pos = lvl.to_numpy(), {k: np.flatnonzero(m == k)[-1] for k in P.index}
    P["fall"] = [float(v[pos[k] + 1:pos[k] + 505].min() / v[pos[k]] - 1 <= -0.2) if pos[k] + 504 < len(v) else np.nan for k in P.index]
    ex = (np.log1p(P["mkt"]) - np.log1p(P["cash"])).rolling(12).sum().shift(-12)
    P["bad"] = (ex < 0).astype(float).where(ex.notna())
    rec = fred("USREC")
    P["rec"] = [float(rec.loc[k + 1:k + 12].max()) if k + 12 <= rec.index[-1] else np.nan for k in P.index]
    P["inrec"] = rec.reindex(P.index)
    return P, X.dropna()


def model(kind, seed):
    m = LogisticRegression(C=1.0) if kind == "logit" else MLPClassifier((4,), alpha=1.0, max_iter=1000, solver="lbfgs", random_state=seed)
    return make_pipeline(StandardScaler(), m)


def walk(P, X, cols, y, kind, first=FIRST):
    """every January: training on months whose label was already known, prediction of the twelve months of the year"""
    warnings.filterwarnings("ignore")
    out = pd.Series(np.nan, index=X.index)
    for a in range(first, X.index[-1].year + 1):
        tr = X.index[(X.index <= pd.Period(f"{a}-01") - LABEL[y][0]) & P.loc[X.index, y].notna()]
        te = X.index[X.index.year == a]
        Y = P.loc[tr, y]
        out[te] = np.mean([model(kind, s).fit(X.loc[tr, cols], Y).predict_proba(X.loc[te, cols])[:, 1] for s in range(1 if kind == "logit" else 3)], 0) if Y.nunique() > 1 else Y.mean()
    return out


def job(a):
    P, X, cols, y, kind, roll = a
    if roll:                                                                    # chance: the same inputs, shifted in time against the labels
        X = pd.DataFrame(np.roll(X.to_numpy(), roll, 0), index=X.index, columns=X.columns)
    return auc(P, X, walk(P, X, cols, y, kind), y)


def auc(P, X, p, y):
    out = []
    for a, b in ((FIRST, 1999), (2000, 2026)):
        ok = p.notna() & P.loc[X.index, y].notna() & ((P.loc[X.index, "inrec"] == 0) | (y != "rec")) & (X.index.year >= a) & (X.index.year <= b)
        out.append(float(roc_auc_score(P.loc[X.index[ok], y], p[ok])))
    return out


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


GOAL = {"rast po nákladoch": lambda r, rf: np.log1p(r).mean() * 12, "Sharpe": lambda r, rf: (r - rf).mean() / (r - rf).std() * 12 ** 0.5}


def rules(P, X):
    """position at the end of every month for every pair of parameters"""
    s, ma = X["spread"].reindex(P.index), X["ma10"].reindex(P.index).fillna(0)
    th, ks = (-0.5, -0.25, 0, 0.25, 0.5), (1, 3, 6, 12, 18, 24)
    was = lambda a, k: (s < a).rolling(k, min_periods=1).max().astype(bool)
    end = lambda a: was(a, 12) & (s >= a) & (s.shift(1) < a)                    # the month in which the inversion ends
    return {"Inverzia → IB01 na K mesiacov": {(a, k): 1 - was(a, k).astype(float) for a in th for k in ks},
            "Po skončení inverzie → IB01 na K mesiacov": {(a, k): 1 - end(a).rolling(k, min_periods=1).max().astype(float) for a in th for k in ks},
            "Inverzia do K mesiacov A trh pod priemerom": {(a, k): 1 - (was(a, k) & (ma < 0)).astype(float) for a in th for k in (6, 12, 18, 24, 30, 36)},
            "Trend: pod K-mes. priemerom → IB01": {(0, k): (P["lvl"] >= P["lvl"].rolling(k, min_periods=1).mean()).astype(float) for k in (6, 8, 10, 12, 15, 18)}}


def choose(R):
    """plateau: a pair of parameters is judged by the mean of itself and its neighbours; at the edge the missing neighbour counts as the edge"""
    th, ks = sorted({a for a, _ in R}), sorted({b for _, b in R})
    G = np.pad([[R[(a, b)] for b in ks] for a in th], 1, mode="edge")
    best = np.array([[G[i:i + 3, j:j + 3].mean() for j in range(len(ks))] for i in range(len(th))])
    i, j = np.unravel_index(best.argmax(), best.shape)
    return th[i], ks[j]


def walk_rule(cand, base, goal):
    """every January the parameters with the best result so far (after costs); the next twelve decisions follow them"""
    R = {k: run(v, base) for k, v in cand.items()}
    rf, pos, par = base["rf"].to_numpy(), np.ones(len(base)), {}
    for a in range(FIRST, base.index[-1].year + 1):
        tr = np.asarray(base.index.year < a)
        k = choose({q: float(GOAL[goal](r[tr], rf[tr])) for q, r in R.items()})
        te = np.asarray(base.index.year == a)
        pos[te], par[a] = cand[k][te], k
    return pos, par


def neuron(base, X, cols, goal):
    """one neuron: the share of stocks = sigmoid(a + b x), trained every January directly on the goal after costs"""
    Z = X.reindex(base.index)[cols].fillna(0).to_numpy()
    rf, pos, yr = base["rf"].to_numpy(), np.ones(len(base)), np.asarray(base.index.year)
    w = np.r_[2.0, np.zeros(len(cols))]
    share = lambda w, z: 1 / (1 + np.exp(-np.clip(w[0] + z @ w[1:], -30, 30)))
    for a in range(FIRST, yr[-1] + 1):
        tr, te = yr < a, yr == a
        mu, sd = Z[tr].mean(0), Z[tr].std(0) + 1e-9
        z, B = (Z - mu) / sd, base[tr]
        scale = 1.0 if goal == "Sharpe" else 10.0
        loss = lambda w: -scale * GOAL[goal](run(share(w, z[tr]), B), rf[tr]) + 0.01 * (w[1:] ** 2).sum() + 0.01 * (w[0] - 2) ** 2
        w = min((minimize(loss, i, method="BFGS", options={"maxiter": 100}) for i in (np.r_[2.0, np.zeros(len(cols))], w)), key=lambda o: o.fun).x
        pos[te] = share(w, z[te])
    return pos


def njob(a):
    return neuron(*a)


def luck(pos, base):
    """share of time shifts of the same positions that end at least as high: below 0.05 the timing is better than luck"""
    end = lambda p: float((1 + p * base["mkt"].to_numpy() + (1 - p) * base["cash"].to_numpy()).prod())
    e = end(pos)
    return float(np.mean([end(np.roll(pos, k)) >= e - 1e-12 for k in range(1, len(pos))]))


def main(talk):
    P, X = panel()
    out = {"m": [str(k) for k in X.index], "spread": X["spread"].round(3).tolist(), "rec": [int(v) for v in P.loc[X.index, "inrec"].fillna(0)],
           "dd": (P["lvl"] / P["lvl"].cummax() - 1).reindex(X.index).round(4).tolist()}
    keys = [(y, n, kind) for y in LABEL for n in SETS for kind in ("logit", "MLP")]
    rolls = [int(q) for q in np.random.default_rng(0).integers(60, len(X) - 60, 100)]
    base = P.loc["1953-05":]
    S3 = ["spread", "min12", "ma10"]
    with ProcessPoolExecutor(20) as ex:
        res = list(ex.map(job, [(P, X, SETS[n], y, k, r) for y, n, k in keys for r in [0] + rolls[:100 if k == "logit" else 40]], chunksize=4))
        nn = list(ex.map(njob, [(base, X, c, g) for c in (["spread", "min12"], S3) for g in GOAL]))
    out["auc"], i = [], 0
    for y, n, k in keys:
        q = 100 if k == "logit" else 40
        a, z = res[i], np.array(res[i + 1:i + 1 + q])
        out["auc"].append({"y": LABEL[y][1], "x": n, "k": k, "v": [round(v, 3) for v in a], "lim": np.quantile(z, 0.95, 0).round(3).tolist(), "med": np.median(z, 0).round(3).tolist()})
        i += 1 + q
    print(pd.DataFrame(out["auc"]).to_string())
    q = P.loc[X.index]
    out["rate"] = {}
    for n, sel in (("normálna krivka", ~q["inv18"]), ("inverzia práve teraz", q["inv"]), ("do 18 mes. po inverzii (už nie je)", q["inv18"] & ~q["inv"])):
        f = q[sel]
        out["rate"][n] = {"n": int(sel.sum()), **{y: round(float(f[y].mean()), 3) for y in LABEL}}
    print(pd.DataFrame(out["rate"]).T.to_string())
    fam = {f: {k: v.reindex(base.index).fillna(1).to_numpy() for k, v in c.items()} for f, c in rules(P, X).items()}
    tr, te = np.asarray(base.index.year <= 1999), np.asarray(base.index.year >= 2000)
    g0 = np.log1p(base["mkt"].to_numpy())
    out["maps"], out["par"], R = {}, {}, {}
    for f, c in fam.items():
        g = {k: np.log1p(run(v, base)) - g0 for k, v in c.items()}
        th, ks = sorted({a for a, _ in c}), sorted({b for _, b in c})
        M = lambda s: [[round(float(g[(a, b)][s].mean() * 12), 4) for b in ks] for a in th]
        out["maps"][f] = {"th": th, "k": ks, "best": list(choose({k: v[tr].mean() for k, v in g.items()})), "train": M(tr), "test": M(te)}
    for i, goal in enumerate(GOAL):
        R[goal] = {"Kúp a drž": np.ones(len(base))}
        out["par"][goal] = {}
        for f, c in fam.items():
            R[goal][f], par = walk_rule(c, base, goal)
            out["par"][goal][f] = {a: list(k) for a, k in par.items()}
        R[goal]["Neurón: krivka"], R[goal]["Neurón: krivka + trend"] = nn[i], nn[2 + i]
    out["periods"] = {}
    for per, a, b in (("1970–2026", 1970, 2026), ("2000–2026", 2000, 2026), ("1970–1999", 1970, 1999), ("2000–2009", 2000, 2009), ("2010–2026", 2010, 2026)):
        s = np.asarray((base.index.year >= a) & (base.index.year <= b))
        mm = base.index[s]
        out["periods"][per] = {"m": [str(mm[0] - 1)] + [str(k) for k in mm], "goal": {}}
        for goal in GOAL:
            T, L = {}, {}
            for n, v in R[goal].items():
                r, held = run(v, base)[s], np.r_[1, v[:-1]][s]
                T[n] = {k: round(x, 4) for k, x in {**stats(r, base["rf"].to_numpy()[s], held), "luck": luck(held, base[s])}.items()}
                T[n]["turn"] = round(float(np.abs(np.diff(held)).sum()), 1)
                L[n] = np.round(np.cumprod(np.r_[1, 1 + r]), 4).tolist()
            out["periods"][per]["goal"][goal] = {"stats": T, "lines": L}
            print(per, goal, "\n", pd.DataFrame(T).T.to_string())
    ev, inv = [], P["inv"]
    for k in inv.index:
        if inv[k] and not inv.loc[k - 12:k - 1].any():
            rc = [q for q in P.loc[k:k + 24].index if P["inrec"].get(q, 0) == 1 and P["inrec"].get(q - 1, 0) == 0]
            ev.append({"m": str(k - 1), "rec": int((rc[0] - k).n) + 1 if rc else None})
    out["ev"] = ev
    print(pd.DataFrame(ev).to_string())
    open(os.path.join(talk, "data-inv.js"), "w", encoding="utf-8", newline="").write("window.INV = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("NaN", "null") + ";\n")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        df, c = load(), curve()
        P, X = panel(df, c)
        k = pd.Period("2007-08")
        d2, c2 = df.copy(), c.copy()
        d2.loc[d2.index.to_period("M") > k, "Mkt"] *= -0.5
        c2.loc[c2.index >= k] += 5
        P2, X2 = panel(d2, c2)
        print("later data do not change the inputs:", np.allclose(X.loc[:k], X2.loc[:k]))
        c2 = c.copy()
        c2.loc[k - 1, "long"] += 1
        print("the last known month does:", not np.allclose(X.loc[k], panel(df, c2)[1].loc[k]))
        B, B2 = P.loc["1953-05":], P2.loc["1953-05":]
        for f in rules(P, X):
            a, b = [walk_rule({q: v.reindex(Q.index).fillna(1).to_numpy() for q, v in rules(p, x)[f].items()}, Q, "Sharpe")[0] for p, x, Q in ((P, X, B), (P2, X2, B2))]
            n = B.index.get_loc(k) + 1
            print("rule, past unchanged:", np.array_equal(a[:n], b[:n]), "| later changed:", not np.array_equal(a[n:], b[n:]))
        a, b = neuron(B, X, ["spread", "ma10"], "Sharpe"), neuron(B2, X2, ["spread", "ma10"], "Sharpe")
        print("neuron, past unchanged:", np.allclose(a[:n], b[:n]))
        for y in LABEL:
            q = P.copy()
            q.loc[q.index > pd.Period("2006-12") - LABEL[y][0] + 12, y] = 1 - q[y]   # labels not yet known in January 2007
            a, b = walk(P, X, SETS["len krivka"], y, "logit"), walk(q, X, SETS["len krivka"], y, "logit")
            print(y, "labels of the future do not matter:", np.allclose(a.loc["1970":"2006"], b.loc["1970":"2006"]), "| later they do:", not np.allclose(a.loc["2010":], b.loc["2010":]))
        Z = X.copy()
        Z["cheat"] = P.loc[X.index, "bad"].fillna(0) + np.random.default_rng(0).normal(0, 0.1, len(X))
        print("planted signal: AUC", job((P, Z, ["cheat"], "bad", "logit", 0)), "shifted", job((P, Z, ["cheat"], "bad", "logit", 100)))
        nxt = (P["mkt"].shift(-1) > P["cash"].shift(-1)).astype(float)
        Z["oracle"] = nxt.reindex(X.index)
        print("neuron with tomorrow's answer ends at", stats(run(neuron(B, Z, ["oracle"], "Sharpe"), B)[200:], B["rf"].to_numpy()[200:], np.ones(len(B)))["end"])
        r = run(np.zeros(len(B)), B)
        print("cost of one switch:", np.isclose(np.prod(1 + r[1:]), np.prod(1 + B["cash"].iloc[1:]) * (1 - 2 * COST)))
    else:
        main(sys.argv[1])
