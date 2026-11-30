"""Mood of the agents from the yield curve. python agents_curve.py <talk>  -> agents_curve.json
u = 1 when 10 years minus 3 months (bond-equivalent, previous month) was below 0 in the last 18 months. d moves agents to chartists, e makes chartists sell.
d and e: maximum likelihood on the US market 1954-1998 and SPY 1999-2015, the other parameters fixed (agents_2015.json). Then forecasts of a crash
(fall of 20 % from a running maximum within 252 days) every 21 days with and without the curve."""
import csv
import io
import json
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

import agents_fit as A
import numpy as np

RAW = os.path.join(A.HERE, "nn2000", "raw")
WIN = 18


def fred(n):
    with open(os.path.join(RAW, f"fred_{n}.csv"), encoding="utf-8") as f:
        return {x[0][:7]: float(x[1]) for x in list(csv.reader(f))[1:] if x[1] not in (".", "")}


def market():
    z = zipfile.ZipFile(os.path.join(RAW, "ff_factors_daily.zip"))
    L = [x.split(",") for x in io.TextIOWrapper(z.open(z.namelist()[0]), "latin-1") if len(x.split(",")[0].strip()) == 8 and x[:8].strip().isdigit()]
    return np.array([f"{x[0].strip()[:4]}-{x[0].strip()[4:6]}-{x[0].strip()[6:]}" for x in L]), 100 * np.log1p(np.array([float(x[1]) + float(x[4]) for x in L]) / 100)


def signal(dates):
    a, b = fred("GS10"), fred("TB3MS")
    M = sorted(set(a) & set(b))
    s = {m: a[m] - 100 * 365 * b[m] / 100 / (360 - 91 * b[m] / 100) for m in M}
    out = {}
    for d in set(x[:7] for x in dates):
        k = [m for m in M if m < d][-WIN:]
        out[d] = float(min(s[m] for m in k) < 0)
    return np.array([out[x[:7]] for x in dates]), s


def data(talk):
    d, r = A.load(talk)
    D, R = market()
    k = (D >= "1954-11") & (D < d[0])
    dd, rr = np.r_[D[k], d], np.r_[R[k], r]
    return dd, rr, signal(dd)[0]


def vec(d=0.0, e=0.0):
    P = json.load(open(os.path.join(A.HERE, "agents_2015.json")))
    v = np.array([P["v"][k] for k in A.NAMES])
    v[11:13] = d, e
    return v, P["mu"]


def ll(a):
    d, e, seed, talk = a
    dd, r, u = data(talk)
    v, mu = vec(d, e)
    x = A.filt(v, r, mu, 1500, np.random.default_rng(seed), u=u)[0]
    return x[dd < "2016"].sum(), x[dd >= "2016"].sum()


def crash(a):
    d, e, talk, use = a
    dd, r, u = data(talk)
    v, mu = vec(d, e)
    org = list(range(252, len(r), 21))
    st = A.filt(v, r, mu, 2000, np.random.default_rng(5), set(org), u)[1]
    g, out = np.random.default_rng(6), []
    for t in org:
        i = g.integers(0, 2000, 1000)
        c = np.vstack([np.zeros(1000), np.cumsum(A.simulate(v, 252, [s[i] for s in st[t]], g, mu, u[t]), 0)])
        p = float((np.min(c - np.maximum.accumulate(c, 0), 0) < 100 * np.log(0.8)).mean())
        y = np.nan
        if t + 252 <= len(r):
            b = np.r_[0, np.cumsum(r[t:t + 252])]
            y = float(np.min(b - np.maximum.accumulate(b)) < 100 * np.log(0.8))
        out.append((str(dd[t]), p, y, float(u[t]), float(np.mean(c[-1]))))
    return out


def auc(y, p):
    a, b = p[y == 1], p[y == 0]
    return float(((a[:, None] > b[None]) + 0.5 * (a[:, None] == b[None])).mean()) if len(a) and len(b) else float("nan")


if __name__ == "__main__":
    talk = sys.argv[1]
    grid = [(d, e) for d in (0, 0.02, 0.04, 0.07, 0.1, 0.15, 0.2) for e in (0, 0.1, 0.2, 0.4, 0.7)]
    with ProcessPoolExecutor(24) as ex:
        r = list(ex.map(ll, [(d, e, s, talk) for d, e in grid for s in (1, 2, 3, 4)]))
        L = np.array(r).reshape(len(grid), 4, 2).mean(1)
        for (d, e), x in zip(grid, L):
            print(d, e, "learn", round(x[0] - L[0, 0], 1), "2016+", round(x[1] - L[0, 1], 1))
        d, e = grid[int(L[:, 0].argmax())]
        print("chosen on the learning years:", d, e, flush=True)
        res = list(ex.map(crash, [(0, 0, talk, 0), (d, e, talk, 1)]))
    out = {"d": d, "e": e, "ll_gain": float(L[:, 0].max() - L[0, 0]), "eval": {}}
    for name, (a, b) in {"1955–1998": ("1955", "1999"), "1999–2015": ("1999", "2016"), "2016–2026": ("2016", "2027"), "1955–2026": ("1955", "2027")}.items():
        z = [(p, q) for p, q in zip(*res) if a <= p[0] < b and p[2] == p[2]]
        y = np.array([p[2] for p, _ in z])
        P = np.array([[p[1], q[1], p[3]] for p, q in z])
        o = {"n": len(y), "udalosti": float(y.mean()), "auc": [auc(y, P[:, j]) for j in range(3)], "brier": [float(((P[:, j] - y) ** 2).mean()) for j in range(2)] + [float(y.mean() * (1 - y.mean()))],
             "po inverzii": float(y[P[:, 2] == 1].mean()) if P[:, 2].any() else None, "inak": float(y[P[:, 2] == 0].mean()) if (P[:, 2] == 0).any() else None, "p model": [float(P[:, j].mean()) for j in range(2)]}
        out["eval"][name] = o
        print(name, json.dumps(o, ensure_ascii=False))
    out["path"] = [[q[0], q[1], None if q[2] != q[2] else q[2], q[3], p[1]] for p, q in zip(*res)]
    print("last", out["path"][-1])
    json.dump(out, open(os.path.join(A.HERE, "agents_curve.json"), "w", encoding="utf-8"), ensure_ascii=False)
