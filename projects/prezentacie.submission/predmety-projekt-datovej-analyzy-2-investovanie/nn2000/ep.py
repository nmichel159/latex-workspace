"""P/E rules and a network on all US firms sorted by E/P (K. French, CRSP and Compustat, 1951-2026, dead firms included).
Groups: firms with E <= 0 and ten deciles of E/P; formed at the end of June with the earnings of the previous fiscal year and the
price of the previous December, so every P/E was known. Objective of the training: growth after costs.
  limits   buy the cheapest x % (weight b), hold the middle (weight 1), sell the most expensive y % and the firms with E <= 0 (weight 0);
           x, y, b chosen on 1951-1999 as a plateau (mean with the neighbours, over five blocks of years)
  network  weights of the eleven groups and IB01 from the P/E of the group, its own history, returns, the P/E of the market, the spread
Costs: 0.1 % of every change of weights, and once a year (June) 0.2 % for the exchange of firms inside the groups.
python ep.py <talk folder> -> data-ep.js; python ep.py check"""
import io
import json
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

os.environ["OMP_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = "1"
import numpy as np
import pandas as pd
import torch
from torch import nn

import articles
from nets import RAW, load

COST, JUNE = 0.001, 0.002
G = ["<= 0", "Lo 10", "2-Dec", "3-Dec", "4-Dec", "5-Dec", "6-Dec", "7-Dec", "8-Dec", "9-Dec", "Hi 10"]      # Lo 10 = lowest E/P = most expensive
FOLDS, SEEDS, EPOCHS = [1969, 1979, 1989], 10, 60


def table(title):
    z = zipfile.ZipFile(os.path.join(RAW, "Portfolios_Formed_on_E-P.zip"))
    t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    i = next(k for k, x in enumerate(t) if " ".join(x.split()) == title) + 1
    j = next(k for k in range(i + 1, len(t)) if not t[k][:6].strip().isdigit())
    d = pd.read_csv(io.StringIO("\n".join(t[i:j])), index_col=0)
    d.columns = d.columns.str.strip()
    d = d[G].where(d[G] > -99)
    d.index = pd.PeriodIndex([str(x).strip() for x in d.index], freq="Y") if len(str(d.index[0]).strip()) == 4 else pd.PeriodIndex([f"{str(x).strip()[:4]}-{str(x).strip()[4:]}" for x in d.index], freq="M")
    return d


def data():
    R = table("Value Weight Returns -- Monthly") / 100
    ep = table("Sum of E / Sum of ME")                                          # value of formation year y, used from July y to June y+1
    df = load()
    m = df.index.to_period("M")
    mon = lambda s: np.expm1(np.log1p(s).groupby(m).sum())
    M = pd.DataFrame({"mkt": mon(df["Mkt"]), "cash": mon(df["CASH"]), "rf": mon(df["CASH"])})
    idx = R.index.intersection(M.index)
    return R.loc[idx], ep, M.loc[idx]


def simulate(W, R, cash, inner=True):
    """W[t]: weights of the groups and IB01 at the start of month t (decided with data up to the end of month t-1)"""
    A = np.c_[np.nan_to_num(R), cash]
    h, v, vs, turn = None, 1.0, [], 0.0
    for t in range(len(A)):
        w = W[t]
        tv = 1.0 if h is None else np.abs(w - h / h.sum()).sum()
        c = COST * tv + (JUNE * w[:-1].sum() if inner and MONTH[t] == 7 and t else 0)
        if t:
            turn += tv
        v *= 1 - c
        h = v * w * (1 + A[t])
        v = h.sum()
        vs.append(v)
    return np.array(vs), turn


MONTH = None


def rule_weights(x, y, b, n):
    """x, y in tens of percent; b = weight of the cheap firms against 1 for the middle; b = None: only the cheap firms"""
    w = np.ones(10)
    w[:y] = 0                                                                   # the most expensive y deciles
    w[10 - x:] = b if b else 1
    if b is None:
        w[:10 - x] = 0
    return np.repeat(np.r_[0, w / w.sum(), 0][None], n, 0)


def stats(vs, rf, turn):
    r = vs[1:] / vs[:-1] - 1
    e = r - rf[1:]
    y = len(r) / 12
    return {"end": float(vs[-1] / vs[0]), "cagr": float((vs[-1] / vs[0]) ** (1 / y) - 1), "vol": float(r.std(ddof=1) * 12 ** 0.5), "mdd": float((vs / np.maximum.accumulate(vs) - 1).min()),
            "sharpe": float(e.mean() / e.std(ddof=1) * 12 ** 0.5), "turn": float(turn / y)}


def features(R, ep, M):
    """decision before month t: everything up to month t-1; shape (months, 11 groups, channels)"""
    r = R.shift(1)
    L = np.log1p(r)
    f = [L, L.rolling(6).sum(), L.rolling(12).sum(), L.rolling(36).sum(), r.rolling(12).std() * 12 ** 0.5]
    y = pd.PeriodIndex([k.year if k.month >= 7 else k.year - 1 for k in R.index], freq="Y")
    e = pd.DataFrame(ep.reindex(y).to_numpy(), index=R.index, columns=G)        # E/P known since June
    f.append(e)
    own = ep.expanding(5).apply(lambda h: (h[-20:] < h[-1]).mean(), raw=True)   # percentile in the own last 20 formation years
    f.append(pd.DataFrame(own.reindex(y).to_numpy(), index=R.index, columns=G))
    f.append(e.sub(e.iloc[:, 1:].mean(axis=1), axis=0))
    sig, c = articles.signals()
    mac = []
    for k in R.index:
        p, g = sig["pct"].get(k, np.nan), sig["growth"].get(k, np.nan)
        s = c.loc[k - 1] if k - 1 in c.index else None
        mac.append([p - 0.5, np.clip(g, -1, 1), (s["long"] - s["bill"]) / 2 if s is not None else 0, s["bill"] / 5 - 1 if s is not None else 0])
    X = np.stack([x.to_numpy() for x in f], -1)
    X = np.concatenate([X, np.repeat(np.array(mac)[:, None], 11, 1)], -1)
    return np.nan_to_num(X).astype(np.float32)


class Net(nn.Module):
    """one score per group (its number is an input), one for IB01; the softmax starts near equal weights"""

    def __init__(self, k, hidden):
        super().__init__()
        self.s = nn.Sequential(nn.Linear(k + 11, hidden), nn.Tanh(), nn.Linear(hidden, 1)) if hidden else nn.Linear(k + 11, 1)
        self.b = nn.Linear(4, 1)

    def forward(self, x):
        n = len(x)
        g = torch.eye(11).expand(n, 11, 11)
        z = torch.cat([self.s(torch.cat([x, g], 2)).squeeze(-1), self.b(x[:, 0, -4:]) - 1], 1)
        return torch.softmax(z, 1)


def growth(w, y):
    return (torch.log1p((w * y).sum(1)).mean() - COST * (w[1:] - w[:-1]).abs().sum(1).mean()) * 12


def train(job):
    hidden, year, seed, epochs = job
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    R, ep, M = data()
    X = features(R, ep, M)
    yr = R.index.year
    Y = torch.tensor(np.c_[np.nan_to_num(R.to_numpy()), M["cash"].to_numpy()].astype(np.float32))
    tr = (yr <= year) & (yr >= 1957)
    mean, sd = X[tr].mean((0, 1)), X[tr].std((0, 1)) + 1e-6
    Z = torch.tensor(np.clip((X - mean) / sd, -4, 4))
    a, b = np.flatnonzero(tr)[[0, -1]]
    va = np.flatnonzero((yr > year) & (yr <= year + 10))
    net = Net(X.shape[2], hidden)
    opt = torch.optim.Adam(net.parameters(), lr=0.01, weight_decay=1e-3)
    val = []
    for _ in range(epochs or EPOCHS):
        loss = -growth(net(Z[a:b + 1]), Y[a:b + 1])
        opt.zero_grad()
        loss.backward()
        opt.step()
        if epochs is None:
            with torch.no_grad():
                val.append(growth(net(Z[va]), Y[va]).item())
    with torch.no_grad():
        if epochs is None:
            ten = torch.cat([torch.zeros(len(va), 1), torch.full((len(va), 10), 0.1), torch.zeros(len(va), 1)], 1)
            return hidden, year, val, growth(ten, Y[va]).item()
        return hidden, seed, net(Z).numpy()


def main(talk):
    global MONTH
    R, ep, M = data()
    yr, mo = R.index.year.to_numpy(), R.index.month.to_numpy()
    Rn, cash, rf = R.to_numpy(), M["cash"].to_numpy(), M["rf"].to_numpy()
    k0 = int(np.flatnonzero(yr == 2000)[0])
    XS, YS, BS = [1, 2, 3, 4, 5], [0, 1, 2, 3, 4, 5], [1, 2, 3, None]
    blocks = [(1951, 1960), (1961, 1970), (1971, 1980), (1981, 1990), (1991, 1999)]

    def ann(w, s):
        global MONTH
        MONTH = mo[s]
        vs, _ = simulate(w[s], Rn[s], cash[s])
        return float(np.log(vs[-1]) / len(s) * 12)
    S_tr, S_te = np.arange(k0), np.arange(k0, len(R))
    bl = [np.flatnonzero((yr >= a) & (yr <= b)) for a, b in blocks]
    res, n = {}, len(R)
    for b in BS:
        for x in XS:
            for y in YS:
                if x + y <= 10:
                    w = rule_weights(x, y, b, n)
                    res[(b, x, y)] = {"train": ann(w, S_tr), "blocks": [ann(w, s) for s in bl], "test": ann(w, S_te)}
    MONTH = mo
    base = {"train": float(np.log1p(M["mkt"].iloc[:k0]).mean() * 12), "test": float(np.log1p(M["mkt"].iloc[k0:]).mean() * 12),
            "blocks": [float(np.log1p(M["mkt"].iloc[s]).mean() * 12) for s in bl]}
    score = {}
    for (b, x, y), v in res.items():                                            # plateau: mean of the pair and its neighbours, over five blocks
        nb = [res[(b, x + i, y + j)]["blocks"] for i in (-1, 0, 1) for j in (-1, 0, 1) if (b, x + i, y + j) in res]
        score[(b, x, y)] = float(np.mean(nb)) - 0.0
    best = {}
    for kind, bs in (("kúp, drž, predaj", [1, 2, 3]), ("len najlacnejšie", [None])):
        k = max((q for q in score if q[0] in bs and not (q[0] == 1 and False)), key=score.get)
        best[kind] = k
        v = res[k]
        print(kind, "cheapest", k[1] * 10, "% weight", k[0], "sell the most expensive", k[2] * 10, "% | train", round(v["train"], 4), "market", round(base["train"], 4), "blocks over the market",
              np.round(np.array(v["blocks"]) - base["blocks"], 3), "| test", round(v["test"], 4), "market", round(base["test"], 4))
    # network: hidden size and epochs on three folds before 2000
    with ProcessPoolExecutor(16) as ex:
        sel = list(ex.map(train, [(h, y, s, None) for h in (0, 16) for y in FOLDS for s in range(4)]))
        pick, curves = {}, {}
        for h in (0, 16):
            v = np.mean([q[2] for q in sel if q[0] == h], 0)
            e = int(np.convolve(np.r_[v[0], v, v[-1]], np.ones(3) / 3, "valid").argmax()) + 1
            fold = [float(np.mean([q[2][e - 1] - q[3] for q in sel if q[0] == h and q[1] == y])) for y in FOLDS]
            pick[h] = e
            curves[h] = {"epochs": e, "folds": fold}
            print("network hidden", h, "epochs", e, "growth over 1/10 on the folds", np.round(fold, 4))
        fin = list(ex.map(train, [(h, 1999, s, pick[h]) for h in (0, 16) for s in range(SEEDS)]))
    nets = {h: [q[2] for q in fin if q[0] == h] for h in (0, 16)}
    names = {"Trh (všetky firmy)": None, "Kúp 20 % najlacnejších, predaj 20 % najdrahších": rule_weights(2, 2, 2, n), "Rovnako v každej z 10 skupín": rule_weights(1, 0, 1, n), "Len 20 % najlacnejších": rule_weights(2, 0, None, n),
             "Natrénované hranice": rule_weights(best["kúp, drž, predaj"][1], best["kúp, drž, predaj"][2], best["kúp, drž, predaj"][0], n),
             "Natrénované: len najlacnejšie": rule_weights(best["len najlacnejšie"][1], 0, None, n),
             "Natrénovaná sieť (lineárna)": np.mean(nets[0], 0), "Natrénovaná sieť (MLP)": np.mean(nets[16], 0), "20 % najdrahších": rule_weights(5, 0, None, n) * 0 + np.r_[0, [0.5, 0.5], np.zeros(8), 0]}
    out = {"maps": {}, "periods": {}, "best": {k: [v[0], v[1] * 10, v[2] * 10] for k, v in best.items()}, "nets": {str(h): c for h, c in curves.items()}, "base": base}
    for b in BS:
        out["maps"][str(b)] = {"x": [q * 10 for q in XS], "y": [q * 10 for q in YS], **{p: [[round(res[(b, x, y)][p] - base[p], 4) if (b, x, y) in res else None for y in YS] for x in XS] for p in ("train", "test")}}
    corr = [(v["train"] - base["train"], v["test"] - base["test"]) for v in res.values()]
    out["corr"] = float(np.corrcoef(np.array(corr).T)[0, 1])
    for p, (a, b) in {"1952–1999 (učenie)": (1952, 1999), "2000–2026 (po vývoji)": (2000, 2026), "2000–2009": (2000, 2009), "2010–2019": (2010, 2019), "2020–2026": (2020, 2026)}.items():
        s = np.flatnonzero((yr >= a) & (yr <= b))
        MONTH = mo[s]
        L, T = {}, {}
        for k, w in names.items():
            if w is None:
                vs, turn = 0.999 * np.cumprod(1 + M["mkt"].to_numpy()[s]), 0.0
            else:
                vs, turn = simulate(w[s], Rn[s], cash[s])
            vs = np.r_[1.0, vs]
            L[k] = np.round(vs, 4).tolist()
            T[k] = {q: round(v, 5) for q, v in stats(vs, np.r_[0, rf[s]], turn).items()}
            if w is not None:
                T[k]["pe"] = None
        out["periods"][p] = {"m": [str(R.index[s[0]] - 1)] + [str(R.index[q]) for q in s], "lines": L, "stats": T}
        if a in (2000,) and b == 2026:
            MONTH = mo[s]
            out["seeds"] = {str(h): [round(float(simulate(w[s], Rn[s], cash[s])[0][-1]), 3) for w in nets[h]] for h in nets}
        print(p, "\n", pd.DataFrame(T).T.round(3).to_string())
    print("seeds", out["seeds"], "corr(train, test) of the limits", round(out["corr"], 3))
    w = names["Natrénovaná sieť (MLP)"]
    out["w"] = {"m": [str(q) for q in R.index[k0:]], "v": np.round(w[k0:], 3).tolist()}
    dec = {p: [round(float(np.log1p(np.nan_to_num(Rn[s, j])).mean() * 12), 4) for j in range(11)] for p, s in (("1951–1999", S_tr), ("2000–2026", S_te))}
    out["dec"] = dec
    yy = ep.index.year
    out["ep"] = {"y": [int(q) for q in yy], "pe": [[None if not v > 0 else round(float(1 / v), 1) for v in q] for q in ep.to_numpy()]}
    print("growth of the groups", dec)
    open(os.path.join(talk, "data-ep.js"), "w", encoding="utf-8", newline="").write("window.EPD = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        R, ep, M = data()
        X = features(R, ep, M)
        k = 700
        R2 = R.copy()
        R2.iloc[k:] *= -3
        print("later returns do not matter:", np.array_equal(features(R2, ep, M)[k], X[k]), "| the month before does:", end=" ")
        R2 = R.copy()
        R2.iloc[k - 1] *= -3
        print(not np.array_equal(features(R2, ep, M)[k], X[k]))
        e2 = ep.copy()
        e2.iloc[ep.index.year >= R.index[k].year + 1] *= 5
        print("E/P of later formations does not matter:", np.array_equal(features(R, e2, M)[k], X[k]), R.index[k])
        MONTH = R.index.month.to_numpy()
        w = np.zeros((len(R), 12))
        w[:, 11] = 1
        COST = JUNE = 0
        print("only IB01:", np.isclose(simulate(w, R.to_numpy(), M["cash"].to_numpy())[0][-1], np.prod(1 + M["cash"])))
        mk = np.corrcoef(R.iloc[:, 1:].mean(axis=1), M["mkt"])[0, 1]
        print("groups against the market, correlation:", round(mk, 3), "| months", len(R), R.index[0], R.index[-1])
    else:
        main(sys.argv[1])
